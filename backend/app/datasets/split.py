from collections.abc import Sequence

import numpy as np

from .generation import natural

SPLITS = ("train", "validation", "test")
DEFAULT_RATIOS = (0.7, 0.15, 0.15)


def split_trajectories(count: int, seed: int,
                       ratios: Sequence[float] = DEFAULT_RATIOS) -> dict[str, np.ndarray]:
    """Round target sizes by residual, keeping at least one ID per split."""
    natural(count, 3)
    weights = np.asarray(ratios, dtype=float)
    if (weights.shape != (3,) or not np.isfinite(weights).all() or np.any(weights <= 0)
            or not np.isclose(weights.sum(), 1, rtol=0, atol=1e-10)):
        raise ValueError("three positive split ratios must sum to one")
    # Start near the target sizes. Correct rounding while preserving non-empty splits.
    targets = weights / weights.sum() * count
    sizes = np.maximum(1, np.floor(targets).astype(int))
    while sizes.sum() > count:
        sizes[np.argmax(np.where(sizes > 1, sizes - targets, -np.inf))] -= 1
    while sizes.sum() < count:
        sizes[np.argmax(targets - sizes)] += 1
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(natural(seed), spawn_key=(1,))))
    groups = np.split(rng.permutation(count).astype("<i8"), np.cumsum(sizes)[:-1])
    return dict(zip(SPLITS, groups))
