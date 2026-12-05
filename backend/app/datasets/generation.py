from collections.abc import Sequence

import numpy as np

from app.models.automaton import AutomatonDefinition

from app.engine.simulator import next_generation
from app.representation.mapping import StateMap, state_dtype
from app.validators.automaton_validator import validate_automaton, validate_initial_state


def natural(value: int, minimum: int = 0) -> int:
    """Validate a nonnegative integer parameter."""
    if type(value) is not int or value < minimum:
        raise ValueError(f"expected integer >= {minimum}")
    return value


def trajectory_seed(master_seed: int, trajectory_id: int) -> int:
    """Independent deterministic stream key; adding trajectories preserves earlier seeds."""
    sequence = np.random.SeedSequence(natural(master_seed), spawn_key=(0, natural(trajectory_id)))
    return int(sequence.generate_state(1, dtype=np.uint64)[0])


def probability_vector(probabilities: Sequence[float] | None, count: int) -> np.ndarray | None:
    """Validate probabilities in state-ID order."""
    if probabilities is None:
        return None
    weights = np.asarray(probabilities, dtype=np.float64)
    if (weights.shape != (count,) or not np.isfinite(weights).all()
            or np.any(weights < 0) or not np.isclose(weights.sum(), 1, atol=1e-8, rtol=0)):
        raise ValueError("expected one nonnegative probability per state, summing to one")
    return weights


def initial_grid(definition: AutomatonDefinition, seed: int,
                 probabilities: Sequence[float] | None = None) -> list[list[str]]:
    """Sample independent cells with a local PCG64 generator."""
    rng = np.random.Generator(np.random.PCG64(natural(seed)))
    mapping = StateMap(definition.states)
    ids = rng.choice(len(mapping.states), size=(definition.height, definition.width),
                     p=probability_vector(probabilities, len(mapping.states)))
    return mapping.decode(ids)


def trajectory(definition: AutomatonDefinition, grid: list[list[str]], steps: int) -> np.ndarray:
    """Return [t, row, column], including t=0. Only the L6 engine advances time."""
    natural(steps)
    errors = validate_initial_state(definition, grid)
    if errors:
        raise ValueError(errors)
    mapping = StateMap(definition.states)
    frames = np.empty((steps + 1, definition.height, definition.width),
                      dtype=state_dtype(len(mapping.states)))
    frames[0] = mapping.encode(grid)
    for t in range(1, steps + 1):
        grid = next_generation(grid, definition)
        frames[t] = mapping.encode(grid)
    return frames


def generate(definition: AutomatonDefinition, count: int, steps: int, master_seed: int,
             probabilities: Sequence[float] | None = None, *,
             densities: Sequence[float | None] | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Generate independent histories; optional densities specify P(ID=1) per trajectory."""
    if densities is not None and (len(densities) != count or len(definition.states) != 2
                                  or probabilities is not None):
        raise ValueError("densities require a binary automaton and one value per trajectory")
    natural(count, 1)
    natural(steps)
    errors = validate_automaton(definition)
    if errors:
        raise ValueError(errors)
    seeds = np.array([trajectory_seed(master_seed, i) for i in range(count)], dtype="<u8")
    frames = np.empty((count, steps + 1, definition.height, definition.width),
                      dtype=state_dtype(len(definition.states)))
    for i, seed in enumerate(seeds):
        p = densities[i] if densities is not None else None
        distribution = probabilities if p is None else [1 - p, p]
        grid = initial_grid(definition, int(seed), distribution)
        frames[i] = trajectory(definition, grid, steps)
    return frames, seeds
