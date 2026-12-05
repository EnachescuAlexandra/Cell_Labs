"""Derive fixed-point targets from P1 histories without running a simulation."""
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from app.datasets.archive import Dataset

TARGET = "fixed_point_exists_t_0_through_N_inclusive_v1"


def stabilization_labels(frames: np.ndarray, horizon: int) -> np.ndarray:
    """Return uint8 [trajectory]; require G0 through G(N+1), even for positives.

    A fixed point is adjacent-frame equality, never merely a repeated older frame.
    Input is a complete numeric P1 history [trajectory,time,row,column].
    """
    if type(horizon) is not int or horizon < 0:
        raise ValueError("horizon must be a nonnegative integer")
    if (not isinstance(frames, np.ndarray) or frames.ndim != 4
            or frames.dtype.kind not in "ui" or any(n == 0 for n in frames.shape)):
        raise ValueError("expected nonempty integer [trajectory,time,row,column] histories")
    if frames.shape[1] < horizon + 2:
        raise ValueError(f"insufficient history: require G({horizon + 1})")
    equal = np.all(frames[:, :horizon + 1] == frames[:, 1:horizon + 2], axis=(2, 3))
    return np.any(equal, axis=1).astype(np.uint8)


@dataclass(frozen=True)
class PhenomenonSubset:
    """Trajectory-major rows; every horizon of a trajectory stays in its P1 split."""
    initial_grids: np.ndarray
    labels: np.ndarray
    horizons: np.ndarray
    trajectory_ids: np.ndarray
    seeds: np.ndarray


def preprocess_dataset(dataset: Dataset, horizons: Sequence[int]) -> dict[str, PhenomenonSubset]:
    """Adapt a P1 Dataset without modifying its histories, splits or metadata.

    Automaton identity/rules and state mapping remain in dataset.metadata; consumers
    must retain that metadata and its archive SHA-256 when combining source datasets.
    IDs and seeds alone are not globally unique across different exports.
    """
    horizons = tuple(horizons)
    if not horizons or len(set(horizons)) != len(horizons):
        raise ValueError("provide nonempty, distinct horizons")
    labels = np.stack([stabilization_labels(dataset.frames, n) for n in horizons], axis=1)
    result = {}
    for split, ids in dataset.splits.items():
        result[split] = PhenomenonSubset(
            initial_grids=np.repeat(dataset.frames[ids, 0], len(horizons), axis=0),
            labels=labels[ids].reshape(-1),
            horizons=np.tile(np.array(horizons, dtype=np.int64), len(ids)),
            trajectory_ids=np.repeat(ids, len(horizons)),
            seeds=np.repeat(dataset.seeds[ids], len(horizons)),
        )
    return result
