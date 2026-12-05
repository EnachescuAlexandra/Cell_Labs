"""P2 label semantics and P1 interchange integration."""
import numpy as np
import pytest

from app.datasets.archive import load_dataset
from app.datasets.config import read_definition
from app.datasets.generation import trajectory
from app.ml.preprocessing import preprocess_dataset, stabilization_labels
from experiments.dataset_generation.fixtures import ROOT, reference_histories


def test_game_of_life_block_is_fixed_at_zero():
    patterns = {name: frames for name, _, frames in reference_histories()}
    block = patterns["block"][None]
    assert stabilization_labels(block, 0).tolist() == [1]
    assert stabilization_labels(block, 3).tolist() == [1]


def test_blinker_is_periodic_but_not_fixed():
    patterns = {name: frames for name, _, frames in reference_histories()}
    blinker = patterns["blinker"][None]
    assert np.array_equal(blinker[0, 0], blinker[0, 2])
    assert stabilization_labels(blinker, 3).tolist() == [0]


def test_empty_life_stabilizes_at_generation_zero():
    definition = read_definition(ROOT / "automata/game_of_life.json")
    history = trajectory(definition, [["DEAD"] * 5 for _ in range(5)], 1)
    assert stabilization_labels(history[None], 0).tolist() == [1]


def test_stabilization_exactly_at_horizon():
    definition = read_definition(ROOT / "automata/crystal_growth.json")
    grid = [["EMPTY"] * 5 for _ in range(5)]
    grid[2][2] = "CRYSTAL"
    history = trajectory(definition, grid, 3)[None]
    assert stabilization_labels(history, 1).tolist() == [0]
    assert stabilization_labels(history, 2).tolist() == [1]


def test_insufficient_history_rejected_even_if_already_fixed():
    with pytest.raises(ValueError, match="insufficient history"):
        stabilization_labels(np.zeros((1, 3, 5, 5), dtype=np.uint8), 2)


@pytest.mark.parametrize("horizon", [-1, True, 1.5])
def test_invalid_horizon(horizon):
    with pytest.raises(ValueError, match="horizon"):
        stabilization_labels(np.zeros((1, 3, 5, 5), dtype=np.uint8), horizon)


def test_original_splits_and_alignment_preserved():
    dataset = load_dataset(ROOT / "experiments/dataset_generation/demo")
    before = dataset.frames.copy()
    splits = {name: ids.copy() for name, ids in dataset.splits.items()}
    processed = preprocess_dataset(dataset, [0, 2, 5])
    for name, rows in processed.items():
        np.testing.assert_array_equal(rows.trajectory_ids, np.repeat(splits[name], 3))
        np.testing.assert_array_equal(rows.horizons, np.tile([0, 2, 5], len(splits[name])))
        assert rows.labels.dtype == np.uint8
        for i, (tid, n) in enumerate(zip(rows.trajectory_ids, rows.horizons)):
            np.testing.assert_array_equal(rows.initial_grids[i], dataset.frames[tid, 0])
            assert rows.seeds[i] == dataset.seeds[tid]
            assert rows.labels[i] == stabilization_labels(dataset.frames[tid:tid + 1], int(n))[0]
    np.testing.assert_array_equal(dataset.frames, before)
    for name in splits:
        np.testing.assert_array_equal(dataset.splits[name], splits[name])
    groups = [set(rows.trajectory_ids.tolist()) for rows in processed.values()]
    assert all(groups[i].isdisjoint(groups[j]) for i in range(3) for j in range(i))


@pytest.mark.parametrize("horizons", [[], [1, 1], [6]])
def test_invalid_horizon_selection(horizons):
    with pytest.raises(ValueError):
        preprocess_dataset(load_dataset(ROOT / "experiments/dataset_generation/demo"), horizons)
