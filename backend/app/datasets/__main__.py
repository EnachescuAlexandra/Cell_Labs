import argparse
from pathlib import Path

from .archive import export_dataset
from .config import read_definition


def main() -> None:
    """Generate an export from an L6 automaton definition."""
    parser = argparse.ArgumentParser(description="Generate dense CellLab trajectories and split IDs.")
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--trajectories", type=int, default=20)
    parser.add_argument("--steps", type=int, default=8)
    parser.add_argument("--seed", type=int, default=1101)
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument("--densities", type=float, nargs="+")
    parser.add_argument("--probabilities", type=float, nargs="+")
    parser.add_argument("--ratios", type=float, nargs=3, default=(0.7, 0.15, 0.15))
    args = parser.parse_args()
    definition = read_definition(args.config)
    values = definition.model_dump()
    for key in ("width", "height"):
        if getattr(args, key) is not None:
            values[key] = getattr(args, key)
    definition = type(definition).model_validate(values)
    export_dataset(args.output, definition, args.trajectories, args.steps,
                   args.seed, probabilities=args.probabilities, ratios=args.ratios, densities=args.densities)


if __name__ == "__main__":
    main()
