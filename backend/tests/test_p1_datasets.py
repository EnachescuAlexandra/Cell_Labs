import hashlib
import json
import subprocess
import sys

import numpy as np
import pytest

from app.datasets.config import read_definition
from app.datasets.archive import export_dataset, load_dataset
from app.datasets.generation import generate, initial_grid, trajectory, trajectory_seed
from app.datasets.split import split_trajectories
from app.engine.simulator import next_generation
from app.representation.mapping import StateMap
from experiments.dataset_generation.benchmark import measure
from experiments.dataset_generation.fixtures import CASES, ROOT


@pytest.fixture
def definition():
    return read_definition(ROOT / "automata/game_of_life.json")


@pytest.mark.parametrize("config", sorted((ROOT / "automata").glob("*.json")), ids=lambda p: p.stem)
def test_generation_reproducibility_and_engine(config):
    definition = read_definition(config)
    mapping = StateMap(definition.states)
    frames, seeds = generate(definition, 4, 3, 42)
    again, other = generate(definition, 5, 3, 42)
    np.testing.assert_array_equal(again[:4], frames)
    np.testing.assert_array_equal(other[:4], seeds)
    assert len(set(seeds)) == 4
    for i, seed in enumerate(seeds):
        assert int(seed) == trajectory_seed(42, i)
        symbolic = initial_grid(definition, int(seed))
        for frame in frames[i]:
            assert mapping.decode(frame) == symbolic
            symbolic = next_generation(symbolic, definition)
    assert trajectory_seed(42, 0) != trajectory_seed(43, 0)


def test_initial_distribution_and_zero_steps(definition):
    grid = initial_grid(definition, 0, [0, 1])
    assert np.all(trajectory(definition, grid, 0) == 1)
    with pytest.raises(ValueError):
        initial_grid(definition, 0, [-1, 2])
    with pytest.raises(ValueError):
        trajectory(definition, [[]], 1)
    with pytest.raises(ValueError):
        generate(definition, 1, -1, 0)


@pytest.mark.parametrize("count", [3, 4, 10, 100])
def test_split_partitions(count):
    splits = split_trajectories(count, 7)
    assert all(len(group) for group in splits.values())
    assert sorted(np.concatenate(list(splits.values()))) == list(range(count))
    for name in splits:
        np.testing.assert_array_equal(splits[name], split_trajectories(count, 7)[name])


@pytest.mark.parametrize("n,ratios", [(2, [.8, .1, .1]), (3, [0, .5, .5]), (3, [1, 1, 1])])
def test_invalid_split(n, ratios):
    with pytest.raises(ValueError):
        split_trajectories(n, 0, ratios)


def test_export_and_pairs(tmp_path, definition):
    path = export_dataset(tmp_path / "ds", definition, 10, 2, 8)
    ds = load_dataset(path)
    assert ds.metadata.state_to_id == {"DEAD": 0, "ALIVE": 1}
    for split, ids in ds.splits.items():
        pairs = list(ds.pairs(split))
        assert len(pairs) == 2 * len(ids)
        assert set(i for i, *_ in pairs) == set(ids)
        for i, t, x, y in pairs:
            np.testing.assert_array_equal(x, ds.frames[i, t])
            np.testing.assert_array_equal(y, ds.frames[i, t + 1])
    with pytest.raises(FileExistsError):
        export_dataset(path, definition, 10, 2, 8)


@pytest.mark.parametrize("key,value", [("version", "v2"), ("order", "F"), ("state_to_id", {}),
                                        ("dtype", "<u2"), ("steps", 7), ("sha256", "0" * 64)])
def test_incompatible_metadata(tmp_path, definition, key, value):
    path = export_dataset(tmp_path / "ds", definition, 3, 1, 42)
    meta = path / "metadata.json"
    values = json.loads(meta.read_bytes())
    values[key] = value
    meta.write_text(json.dumps(values), encoding="utf-8")
    with pytest.raises(ValueError):
        load_dataset(path)


@pytest.mark.parametrize("field", ["train", "seeds", "frames"])
def test_corrupt_content_with_valid_digest(tmp_path, definition, field):
    path = export_dataset(tmp_path / "ds", definition, 3, 1, 42)
    archive = path / "dataset.npz"
    with np.load(archive, allow_pickle=False) as data:
        arrays = dict(data)
    arrays[field].flat[0] = 200
    np.savez(archive, **arrays)
    meta = path / "metadata.json"
    values = json.loads(meta.read_bytes())
    values["sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
    meta.write_text(json.dumps(values), encoding="utf-8")
    with pytest.raises(ValueError):
        load_dataset(path)


@pytest.mark.parametrize("name", CASES)
def test_shared_fixtures(name):
    ds = load_dataset(ROOT / "experiments/dataset_generation/fixtures" / name)
    assert ds.frames.shape == (6, 5, 32, 48)
    grid = StateMap(ds.metadata.automaton.states).decode(ds.frames[0, 0])
    np.testing.assert_array_equal(trajectory(ds.metadata.automaton, grid, 4), ds.frames[0])


def test_benchmark_payload_sizes():
    results = list(measure(np.zeros((2, 3, 5), dtype=np.uint8), 3, 3))
    assert [(name, size) for name, size, *_ in results] == [
        ("dense", 30), ("sparse", 0), ("packed", 8)]


def test_cli_and_fixture_regeneration(tmp_path):
    dest = tmp_path / "custom"
    subprocess.run([sys.executable, "-B", "-m", "app.datasets", "automata/forest_fire.json",
                    str(dest), "--trajectories", "3", "--steps", "2", "--seed", "12"],
                   cwd=ROOT, check=True)
    assert load_dataset(dest).frames.shape == (3, 3, 3, 3)
    shared = tmp_path / "shared"
    subprocess.run([sys.executable, "-B", "-m", "experiments.dataset_generation.fixtures", str(shared)], cwd=ROOT, check=True)
    for name in CASES:
        original = load_dataset(ROOT / "experiments/dataset_generation/fixtures" / name)
        regenerated = load_dataset(shared / name)
        np.testing.assert_array_equal(original.frames, regenerated.frames)
        np.testing.assert_array_equal(original.seeds, regenerated.seeds)
        for split in original.splits:
            np.testing.assert_array_equal(original.splits[split], regenerated.splits[split])
