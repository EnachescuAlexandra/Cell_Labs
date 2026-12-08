"""Fair P4 within-codec benchmark; additionally report P1 representation footprints separately."""
from __future__ import annotations

import csv
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import numpy as np

from app.representation.codecs import encode_dense, encode_packed, encode_sparse
from app.representation.format import frame_header, header_bytes
from .core import CODECS, compress_history, decompress_history, CompressionError
from .examples import examples


def benchmark_history(frames: np.ndarray, states: list[str] | tuple[str, ...], *,
                      name: str = "Benchmark", repeats: int = 2, keyframe_interval: int = 20) -> list[dict]:
    """Measure complete, self-contained CLP4 archives including full metadata."""
    if type(repeats) is not int or not 1 <= repeats <= 50:
        raise ValueError("repeats must be between 1 and 50")
    results = []
    for codec in CODECS:
        encode_ns = []
        decode_ns = []
        packed = b""
        for _ in range(repeats):
            start = perf_counter_ns()
            packed = compress_history(frames, states, codec=codec, automaton=name,
                                      keyframe_interval=keyframe_interval)
            middle = perf_counter_ns()
            result = decompress_history(packed)
            end = perf_counter_ns()
            if not np.array_equal(result.frames, frames):
                raise CompressionError(f"round-trip mismatch for {codec}")
            encode_ns.append(middle - start)
            decode_ns.append(end - middle)
        results.append({"codec": codec, "bytes": len(packed),
                        "encode_ms": round(median(encode_ns) / 1e6, 3),
                        "decode_ms": round(median(decode_ns) / 1e6, 3),
                        "round_trip": True})
    raw = results[0]["bytes"]
    for row in results:
        row["ratio_vs_raw"] = round(raw / row["bytes"], 3)
        row["saved_percent"] = round(100 * (1 - row["bytes"] / raw), 2)
    return results


def p1_footprints(frames: np.ndarray, states: list[str] | tuple[str, ...], *, name: str) -> list[dict]:
    """P1's representation protocol: header + numeric buffers, not portable P4 .clp4 files."""
    K, shape = len(states), tuple(map(int, frames.shape[1:]))
    output = []
    dense = [encode_dense(grid, K) for grid in frames]
    output.append({"representation": "P1 dense", "bytes": len(header_bytes(frame_header("dense", name, list(states), shape, len(frames)))) + sum(g.nbytes for g in dense)})
    sparse = [encode_sparse(grid, K) for grid in frames]
    header = frame_header("sparse", name, list(states), shape, len(frames), [len(g.indices) for g in sparse])
    output.append({"representation": "P1 sparse", "bytes": len(header_bytes(header)) + sum(g.indices.nbytes + g.values.nbytes for g in sparse)})
    packed = [encode_packed(grid, K) for grid in frames]
    output.append({"representation": "P1 packed", "bytes": len(header_bytes(frame_header("packed", name, list(states), shape, len(frames)))) + sum(g.data.nbytes for g in packed)})
    return output


def benchmark_all(output: Path, *, repeats: int = 2) -> list[dict]:
    """Run on all 10 shared P1 scenarios and export results in CSV."""
    rows = []
    for name, (definition, frames) in examples().items():
        for result in benchmark_history(frames, definition.states, name=definition.name, repeats=repeats):
            rows.append({"case": name, "frames": len(frames), "height": frames.shape[1],
                         "width": frames.shape[2], "states": len(definition.states), **result})
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows
