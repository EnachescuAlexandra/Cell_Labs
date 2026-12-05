"""Aligned transition arrays and integrity checks for the P2 interchange."""
from dataclasses import dataclass
from itertools import combinations

import numpy as np


@dataclass(frozen=True)
class Subset:
    X: np.ndarray
    y: np.ndarray
    trajectory_ids: np.ndarray
    generation_indices: np.ndarray


def transition_arrays(frames: np.ndarray, ids: np.ndarray) -> Subset:
    """Materialize adjacent frame pairs only after selecting complete trajectories."""
    histories = frames[ids]
    steps = frames.shape[1] - 1
    shape = (len(ids) * steps, *frames.shape[-2:])
    return Subset(histories[:, :-1].reshape(shape), histories[:, 1:].reshape(shape),
                  np.repeat(ids, steps), np.tile(np.arange(steps, dtype="<i8"), len(ids)))


def check_partition(frames: np.ndarray, seeds: np.ndarray, splits: dict) -> None:
    """Reject reuse of trajectory IDs, seeds or exact initial grids across splits."""
    if len(set(seeds)) != len(seeds):
        raise ValueError("duplicate trajectory seed")
    ids = {k: set(v.tolist()) for k, v in splits.items()}
    if set.union(*ids.values()) != set(range(len(frames))):
        raise ValueError("incomplete trajectory partition")
    initials = {k: {frames[i, 0].tobytes() for i in v} for k, v in splits.items()}
    for a, b in combinations(splits, 2):
        if ids[a] & ids[b]:
            raise ValueError(f"shared trajectory IDs in {a} and {b}")
        if initials[a] & initials[b]:
            raise ValueError(f"identical initial grids in {a} and {b}; "
                             "increase grid size, change distribution or seed")


def density_schedule(count: int, densities: list[float] | None, splits: dict) -> list:
    """Cycle requested binary densities within each split in seeded permutation order."""
    schedule = [None] * count
    if densities is None:
        return schedule
    if not densities or any(not 0 <= p <= 1 for p in densities):
        raise ValueError("expected binary densities in [0, 1]")
    offset = 0
    for ids in splits.values():
        for j, i in enumerate(ids):
            schedule[i] = densities[(offset + j) % len(densities)]
        offset += len(ids)
    return schedule
