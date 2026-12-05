import csv
import hashlib
import json
from itertools import combinations

import numpy as np
import pytest

from app.datasets.archive import SUBSET_FILES, export_dataset, load_dataset
from app.datasets.generation import trajectory
from app.representation.codecs import (
    decode_packed, decode_sparse, encode_dense, encode_packed, encode_sparse,
)
from app.representation.format import frame_header, header_bytes
from app.representation.mapping import StateMap
from experiments.dataset_generation.benchmark import benchmark_rows, write_results
from experiments.dataset_generation.fixtures import ROOT, reference_histories


def test_demo_contract_and_reproducibility(tmp_path):
    ds = load_dataset(ROOT / "experiments/dataset_generation/demo")
    m = ds.metadata
    assert m.examples == {"train": 84, "validation": 18, "test": 18}
    assert [len(ds.splits[k]) for k in SUBSET_FILES] == [14, 3, 3]
    assert len(set(m.seeds_by_id)) == 20
    copies = export_dataset(tmp_path / "copy", m.automaton, 20, 6, 1101, densities=m.densities)
    other = load_dataset(copies)
    assert m.numpy_version.strip()
    assert other.metadata.numpy_version == np.__version__
    exclude = {"sha256", "subset_sha256", "numpy_version"}
    assert m.model_dump(exclude=exclude) == other.metadata.model_dump(exclude=exclude)
    np.testing.assert_array_equal(ds.frames, other.frames)
    initials = {}
    for split, ids in ds.splits.items():
        initials[split] = {ds.frames[i, 0].tobytes() for i in ids}
        assert set(m.density_by_id[i] for i in ids) == {0.15, 0.35, 0.65}
        batch = ds.subset(split)
        assert batch.X.shape == batch.y.shape == (m.examples[split], 10, 12)
        assert batch.X.dtype == batch.y.dtype == np.uint8
        assert batch.generation_indices.dtype == batch.trajectory_ids.dtype == np.int64
        with np.load(copies / SUBSET_FILES[split], allow_pickle=False) as copy:
            for field, expected in vars(batch).items():
                np.testing.assert_array_equal(copy[field], expected)
        for i, t, x, y in zip(batch.trajectory_ids, batch.generation_indices, batch.X, batch.y):
            np.testing.assert_array_equal(x, ds.frames[i, t])
            np.testing.assert_array_equal(y, ds.frames[i, t + 1])
    for a, b in combinations(ds.splits, 2):
        assert set(ds.splits[a]).isdisjoint(ds.splits[b])
        assert initials[a].isdisjoint(initials[b])


@pytest.mark.parametrize("p", [0.0, 1.0, -0.5, 1.5])
def test_degenerate_or_invalid_density(tmp_path, p):
    spec = load_dataset(ROOT / "experiments/dataset_generation/demo").metadata.automaton
    with pytest.raises(ValueError, match="identical initial grids|binary densities"):
        export_dataset(tmp_path / "bad", spec, 3, 1, 0, densities=[p])
    assert not (tmp_path / "bad").exists()


@pytest.mark.parametrize("missing", ["metadata.json", "train.npz", "val.npz", "test.npz"])
def test_missing_export_member(tmp_path, missing):
    spec = load_dataset(ROOT / "experiments/dataset_generation/demo").metadata.automaton
    path = export_dataset(tmp_path / "ds", spec, 3, 0, 0)
    assert load_dataset(path).subset("test").X.shape == (0, 10, 12)
    (path / missing).unlink()
    with pytest.raises(FileNotFoundError):
        load_dataset(path)


def test_wrong_indices_even_with_valid_checksum(tmp_path):
    spec = load_dataset(ROOT / "experiments/dataset_generation/demo").metadata.automaton
    path = export_dataset(tmp_path / "bad", spec, 3, 2, 0)
    file = path / "val.npz"
    with np.load(file, allow_pickle=False) as archive:
        arrays = dict(archive)
    arrays["generation_indices"] = arrays["generation_indices"][::-1]
    np.savez(file, **arrays)
    meta = path / "metadata.json"
    values = json.loads(meta.read_bytes())
    values["subset_sha256"]["validation"] = hashlib.sha256(file.read_bytes()).hexdigest()
    meta.write_text(json.dumps(values), encoding="utf-8")
    with pytest.raises(ValueError, match="misaligned generation_indices"):
        load_dataset(path)


def test_named_patterns_and_input_immutability():
    patterns = {name: (definition, frames) for name, definition, frames in reference_histories()}
    definition, blinker = patterns["blinker"]
    assert np.array_equal(blinker[0], blinker[2])
    assert not np.array_equal(blinker[0], blinker[1])
    for name in ("block", "uniform_zero"):
        history = patterns[name][1]
        assert np.all(history == history[0])
    assert np.all(patterns["uniform_full"][1][0] == 1)
    assert np.mean(patterns["life_high"][1][0]) > 0.85
    grid = StateMap(definition.states).decode(blinker[0])
    before = [row.copy() for row in grid]
    np.testing.assert_array_equal(trajectory(definition, grid, 4), blinker)
    assert grid == before


def test_five_states_across_byte_boundary():
    grid = [[4, 3, 4, 2, 1]]
    encoded = encode_packed(grid, 5)
    value = sum(n << (3 * i) for i, n in enumerate(grid[0]))
    assert encoded.data.tobytes() == value.to_bytes(2, "little")
    assert decode_packed(encoded).tolist() == grid


@pytest.mark.parametrize("grid", [[[2, 2, 2]], [[0, 2, 0]]])
def test_sparse_occupied_and_single(grid):
    sparse = encode_sparse(grid, 3)
    assert sparse.indices.size == np.count_nonzero(grid)
    assert decode_sparse(sparse).tolist() == grid


def test_dense_type_boundaries():
    assert encode_dense([[255]], 256).dtype == np.uint8
    assert encode_dense([[256]], 257).dtype == np.uint16
    with pytest.raises(ValueError):
        encode_dense([[256]], 256)
    with pytest.raises(ValueError):
        encode_dense([[True, 1]], 2)


def test_benchmark_reports_and_header(tmp_path):
    case = next(reference_histories())
    rows = list(benchmark_rows([case], 3))
    write_results(rows, 3, tmp_path)
    with (tmp_path / "benchmark.csv").open(encoding="utf-8") as file:
        csv_rows = list(csv.DictReader(file))
    assert len(csv_rows) == 3
    for row, stored in zip(rows, csv_rows):
        assert row["exact"] and row["cells"] == 125
        assert row["metadata_B"] + row["payload_B"] == row["total_B"]
        assert stored["format"] == row["format"]
        assert stored["total_B"] == str(row["total_B"])
        assert stored["format"] in (tmp_path / "BENCHMARK.md").read_text(encoding="utf-8")
    name, definition, frames = case
    header = frame_header("packed", definition.name, definition.states, frames.shape[1:], 5)
    assert header["state_to_id"] == {"DEAD": 0, "ALIVE": 1}
    assert header["bits_per_cell"] == 1 and header["cells"] == 25
    assert rows[-1]["metadata_B"] == len(header_bytes(header))
