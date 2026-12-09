"""Read P1's existing immutable benchmark histories without copying their generator."""
from functools import lru_cache
from pathlib import Path

import numpy as np

from experiments.dataset_generation.fixtures import benchmark_cases
from app.representation.mapping import StateMap

FIXTURE_DIR = Path(__file__).resolve().parents[2] / "experiments/dataset_generation/fixtures"


@lru_cache(maxsize=1)
def examples() -> dict[str, tuple[object, np.ndarray]]:
    """P1 fixture history arrays (time, height, width), names mapped to their definitions."""
    return {name: (definition, np.ascontiguousarray(frames))
            for name, definition, frames in benchmark_cases(FIXTURE_DIR)}


def named_example(name: str) -> tuple[object, np.ndarray]:
    if name not in examples():
        raise ValueError(f"unknown example {name!r}")
    return examples()[name]


def example_info(name: str) -> dict:
    definition, frames = named_example(name)
    counts = np.bincount(frames[-1].ravel(), minlength=len(definition.states))
    return {"name": name, "automaton": definition.name, "frames": len(frames),
            "shape": list(frames.shape[1:]), "states": list(definition.states),
            "state_to_id": StateMap(definition.states).state_to_id,
            "first": frames[0].tolist(), "last": frames[-1].tolist(),
            "last_counts": {state: int(counts[i]) for i, state in enumerate(definition.states)}}
