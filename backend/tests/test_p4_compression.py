"""P4 isolated tests: no changes or assumptions about other team modules."""
import json
import struct

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.compression import (CODECS, CompressionError, compress_history,
                             compress_symbolic_history, decompress_history)
from app.compression.benchmark import benchmark_history, p1_footprints
from app.compression.examples import examples
from app.compression.web import app


@pytest.mark.parametrize("name", [
    "life_sparse", "life_balanced", "brain", "fire", "cyclic",
    "blinker", "block", "uniform_zero", "uniform_full", "life_high"
])
@pytest.mark.parametrize("codec", CODECS)
def test_all_p1_shared_scenarios(codec, name):
    definition, history = examples()[name]
    packet = compress_history(history, definition.states, codec=codec, automaton=definition.name)
    restored = decompress_history(packet)
    assert np.array_equal(restored.frames, history)
    assert restored.frames.dtype == history.dtype
    assert restored.states == tuple(definition.states)
    assert restored.automaton == definition.name
    assert restored.frames is not history


@pytest.mark.parametrize("codec", CODECS)
def test_multi_state_and_dtype(codec):
    rng = np.random.default_rng(42)
    frames = rng.integers(0, 257, size=(5, 6, 8), dtype=np.uint16)
    symbols = [f"STATE_{i}" for i in range(257)]
    packet = compress_history(frames, symbols, codec=codec, automaton="257 state example")
    recovered = decompress_history(packet)
    assert np.array_equal(recovered.frames, frames)
    assert recovered.frames.dtype == np.uint16


@pytest.mark.parametrize("codec", CODECS)
def test_minimal_uniform_and_repeated_frames(codec):
    frames = np.ones((8, 1, 1), dtype=np.uint8)
    assert np.array_equal(decompress_history(compress_history(frames, ["E", "T"], codec=codec)).frames, frames)


def test_symbolic_adapter_does_not_change_input():
    original = [[["DEAD", "ALIVE"], ["DEAD", "DEAD"]],
                [["ALIVE", "ALIVE"], ["DEAD", "ALIVE"]]]
    clone = json.loads(json.dumps(original))
    result = decompress_history(compress_symbolic_history(original, ["DEAD", "ALIVE"], codec="delta_ref"))
    assert result.symbolic_frames() == original
    assert original == clone


def test_historical_references_and_delta_efficiency():
    frames = np.zeros((12, 15, 15), dtype=np.uint8)
    frames[1::2, 5, 6] = 1  # A, B, A, B, ...; pointer uses the steps-back count.
    raw = compress_history(frames, ["DEAD", "ALIVE"], codec="raw")
    delta = compress_history(frames, ["DEAD", "ALIVE"], codec="delta")
    ref = compress_history(frames, ["DEAD", "ALIVE"], codec="delta_ref")
    assert len(delta) < len(raw)
    assert len(ref) < len(delta)
    assert np.array_equal(decompress_history(ref).frames, frames)


def test_repeat_sequence_is_compressed():
    frames = np.zeros((30, 8, 15), dtype=np.uint8)
    packets = {codec: compress_history(frames, ["E", "T"], codec=codec) for codec in CODECS}
    for c in ("rle", "huffman", "lz77", "deflate", "delta_ref"):
        assert len(packets[c]) < len(packets["raw"])


@pytest.mark.parametrize("bad", [
    np.array([[2]], dtype=np.uint8),
    np.array([[-1]], dtype=np.int16),
    np.array([[True]], dtype=bool),
])
def test_bad_numeric_states_rejected(bad):
    with pytest.raises((ValueError, CompressionError)):
        compress_history(bad, ["ZERO", "ONE"])


def test_invalid_parameters_and_corruption():
    original = compress_history(np.array([[[0, 1], [1, 0]]], dtype=np.uint8), ["E", "T"], codec="huffman")
    assert decompress_history(original).codec == "huffman"
    with pytest.raises(CompressionError):
        compress_history(np.zeros((1, 2, 2), dtype=np.uint8), ["E", "T"], codec="invalid")
    with pytest.raises(CompressionError):
        compress_history(np.zeros((1, 2, 2), dtype=np.uint8), ["E", "T"], keyframe_interval=0)
    for corrupted in (b"", b"CLP4\x00\x00\x00\x00\x00", original[:-1], original + b"\x00"):
        with pytest.raises(CompressionError):
            decompress_history(corrupted)
    patched = bytearray(original)
    patched[4] = 12  # unsupported version
    with pytest.raises(CompressionError):
        decompress_history(bytes(patched))
    h_size = struct.unpack(">I", original[5:9])[0]
    head = json.loads(original[9:9+h_size])
    head["sha256"] = "0" * 64
    corrupt_head = json.dumps(head, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    modified = struct.pack(">4sBI", b"CLP4", 1, len(corrupt_head)) + corrupt_head + original[9+h_size:]
    with pytest.raises(CompressionError):
        decompress_history(modified)


def test_benchmark_and_p1_representations():
    definition, frames = examples()["blinker"]
    rows = benchmark_history(frames, definition.states, repeats=1)
    assert len(rows) == len(CODECS)
    assert all(row["round_trip"] for row in rows)
    assert all(row["bytes"] > 0 for row in rows)
    sizes = p1_footprints(frames, definition.states, name=definition.name)
    assert {v["representation"] for v in sizes} == {"P1 dense", "P1 sparse", "P1 packed"}


def test_standalone_http_api_endpoints():
    client = TestClient(app)
    assert client.get("/").status_code == 200
    assert client.get("/api/health").json()["status"] == "ok"
    assert len(client.get("/api/examples").json()) == 10
    ex = client.get("/api/example/blinker?generation=2")
    assert ex.status_code == 200 and ex.json()["generation"] == 2
    compared = client.post("/api/compare", json={"case": "blinker", "repeats": 1})
    assert compared.status_code == 200 and len(compared.json()["results"]) == 7
    payload = client.get("/api/download/blinker/delta_ref").content
    restored = client.post("/api/import", content=payload)
    assert restored.status_code == 200 and restored.json()["verified"] is True
    assert client.get("/api/example/unknown").status_code == 404


def test_json_import_validated_by_original_engine():
    client = TestClient(app)
    data = {"automaton": {
        "name": "Tiny forest", "width": 2, "height": 2,
        "states": ["EMPTY", "TREE"], "neighborhood": "moore", "boundary": "fixed",
        "default": "keep", "rules": [{"from": "EMPTY", "to": "TREE", "conditions": []}]},
        "initial_state": [["EMPTY", "EMPTY"], ["EMPTY", "TREE"]]}
    request = {"record": data, "generations": 3, "codec": "delta_ref"}
    result = client.post("/api/compare-record", json=request)
    assert result.status_code == 200
    assert result.json()["example"]["frames"] == 4
    archive = client.post("/api/download-record", json=request)
    assert archive.status_code == 200
    assert decompress_history(archive.content).frames.shape == (4, 2, 2)
    invalid = json.loads(json.dumps(data))
    invalid["initial_state"][0][0] = "MISSING"
    assert client.post("/api/compare-record", json={"record": invalid}).status_code == 422


def _with_modified_p4_header(archive: bytes, update: dict) -> bytes:
    """Simulate a modified JSON header without changing the original compressed payload."""
    header_length = struct.unpack(">I", archive[5:9])[0]
    header = json.loads(archive[9:9 + header_length])
    header.update(update)
    changed = json.dumps(header, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return struct.pack(">4sBI", b"CLP4", archive[4], len(changed)) + changed + archive[9 + header_length:]


@pytest.mark.parametrize("codec", CODECS)
def test_checksum_rejects_reordered_states_metadata(codec):
    """Regression: same numeric grid must NOT validate with a swapped state-to-ID mapping."""
    frames = np.array([[[0, 1, 0], [1, 0, 1]], [[1, 0, 1], [0, 1, 0]]], dtype=np.uint8)
    archive = compress_history(frames, ["DEAD", "ALIVE"], codec=codec)
    assert decompress_history(archive).states == ("DEAD", "ALIVE")

    # The payload is unmodified and the two state IDs remain within range.
    # The original data-only digest incorrectly accepted this archive.
    tampered = _with_modified_p4_header(archive, {"states": ["ALIVE", "DEAD"]})
    with pytest.raises(CompressionError, match="metadata|integrity"):
        decompress_history(tampered)


@pytest.mark.parametrize("codec", CODECS)
def test_checksum_rejects_reshaped_metadata_with_same_cell_count(codec):
    """Changing HxW from 2x3 to 3x2 must not silently reinterpret valid bytes."""
    frames = np.array([[[0, 1, 0], [1, 0, 1]]], dtype=np.uint8)
    archive = compress_history(frames, ["DEAD", "ALIVE"], codec=codec)
    tampered = _with_modified_p4_header(archive, {"shape": [3, 2]})
    with pytest.raises(CompressionError, match="metadata|integrity"):
        decompress_history(tampered)


def test_checksum_rejects_modified_automaton_name():
    archive = compress_history(np.zeros((2, 2, 3), dtype=np.uint8), ["DEAD", "ALIVE"], codec="raw",
                               automaton="Original automaton")
    tampered = _with_modified_p4_header(archive, {"automaton": "Different automaton"})
    with pytest.raises(CompressionError, match="metadata|integrity"):
        decompress_history(tampered)


def test_checksum_accepts_reordered_json_object_keys_not_changed_semantics():
    """JSON object key order/whitespace is cosmetic; array element order is semantic."""
    frames = np.zeros((2, 2, 3), dtype=np.uint8)
    archive = compress_history(frames, ["DEAD", "ALIVE"], codec="raw")
    n = struct.unpack(">I", archive[5:9])[0]
    header = json.loads(archive[9:9 + n])
    reformatted_header = json.dumps(header, indent=2, ensure_ascii=False).encode("utf-8")
    reformatted = struct.pack(">4sBI", b"CLP4", archive[4], len(reformatted_header)) + reformatted_header + archive[9 + n:]
    assert np.array_equal(decompress_history(reformatted).frames, frames)


def test_v1_archive_is_not_silently_reported_as_metadata_verified():
    """Old v1 checksum did not cover state ordering, so v2 import rejects it."""
    v2 = compress_history(np.zeros((1, 2, 2), dtype=np.uint8), ["DEAD", "ALIVE"], codec="raw")
    legacy = bytearray(v2)
    legacy[4] = 1
    with pytest.raises(CompressionError, match="v1 archives"):
        decompress_history(bytes(legacy))


def test_http_import_rejects_modified_state_mapping():
    """The UI/API must not report a metadata-tampered CLP4 file as verified."""
    archive = compress_history(np.array([[[0, 1], [1, 0]]], dtype=np.uint8),
                               ["DEAD", "ALIVE"], codec="delta_ref")
    tampered = _with_modified_p4_header(archive, {"states": ["ALIVE", "DEAD"]})
    response = TestClient(app).post("/api/import", content=tampered)
    assert response.status_code == 422
    assert "integrity" in response.json()["detail"]
