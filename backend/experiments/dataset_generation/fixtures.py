"""Regenerate the shared P2/P4 fixture bundle with python -m experiments.dataset_generation.fixtures OUTPUT."""
import argparse
import json
from collections.abc import Iterator

import numpy as np
from pathlib import Path

from app.datasets.config import read_definition
from app.datasets.archive import export_dataset, load_dataset
from app.datasets.generation import initial_grid, trajectory
from app.models.automaton import AutomatonDefinition

ROOT = Path(__file__).resolve().parents[2]
# Width, height, probability of ID 0. Other states are equiprobable.
CASES = {
    "life_sparse": ("game_of_life", 48, 32, 0.98),
    "life_balanced": ("game_of_life", 48, 32, 0.50),
    "brain": ("brians_brain", 48, 32, 0.50),
    "fire": ("forest_fire", 48, 32, 0.15),
    "cyclic": ("cyclic_automaton", 48, 32, 0.25),
}


def reference_histories() -> Iterator[tuple[str, AutomatonDefinition, np.ndarray]]:
    """Named consecutive histories for P4, constructed from explicit patterns or seed 1101."""
    path = ROOT / "automata/game_of_life.json"
    life = read_definition(path)
    dead, alive = life.states
    blinker = json.loads(path.read_text(encoding="utf-8"))["initial_state"]
    block = [[alive if r in (1, 2) and c in (1, 2) else dead
              for c in range(life.width)] for r in range(life.height)]
    for name, grid in (("blinker", blinker), ("block", block)):
        yield name, life, trajectory(life, grid, 4)
    wide = life.model_copy(update={"height": 7, "width": 13})
    for name, density in (("uniform_zero", 0.0), ("uniform_full", 1.0), ("life_high", 0.95)):
        grid = initial_grid(wide, 1101, [1 - density, density])
        yield name, wide, trajectory(wide, grid, 4)


def benchmark_cases(directory: Path) -> Iterator[tuple[str, AutomatonDefinition, np.ndarray]]:
    """Yield the shared P4 corpus in stable order, with time-major frame stacks."""
    for name in CASES:
        ds = load_dataset(directory / name)
        yield name, ds.metadata.automaton, ds.frames.reshape(-1, *ds.frames.shape[-2:])
    yield from reference_histories()


def build_fixtures(output: Path) -> None:
    """Export the five seeded datasets; named small patterns are available in memory."""
    for name, (config, width, height, background) in CASES.items():
        definition = read_definition(ROOT / "automata" / f"{config}.json")
        definition = definition.model_copy(update={"width": width, "height": height})
        other = (1 - background) / (len(definition.states) - 1)
        export_dataset(Path(output) / name, definition, 6, 4, 1101,
                       probabilities=[background] + [other] * (len(definition.states) - 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build_fixtures(parser.parse_args().output)
