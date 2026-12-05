"""Show direct inference and, separately, a label from the saved offline history."""
import argparse
import json
from pathlib import Path

from app.datasets.archive import load_dataset
from app.ml.predict import Predictor
from app.ml.preprocessing import stabilization_labels


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, default=Path("experiments/neural_networks/runs/seed42/model.pt"))
    parser.add_argument("--source", type=Path, default=Path("experiments/neural_networks/output/final/brain_q0.1"))
    parser.add_argument("--automaton", choices=("life", "brain"), default="brain")
    parser.add_argument("--trajectory", type=int, help="default: first test trajectory, without selecting for correctness")
    parser.add_argument("--export-input", type=Path, help="optional standalone inference JSON")
    args = parser.parse_args()
    dataset = load_dataset(args.source)
    tid = int(dataset.splits["test"][0]) if args.trajectory is None else args.trajectory
    if tid < 0 or tid >= len(dataset.frames):
        parser.error("trajectory ID outside source")
    source = dict(grid=dataset.frames[tid, 0].tolist(), automaton=args.automaton,
                  definition=dataset.metadata.automaton.model_dump(by_alias=True))
    prediction = Predictor(args.checkpoint).predict(**source)
    # Ground truth uses a saved trajectory separately; predict() receives only G0/identity/rules.
    truth = int(stabilization_labels(dataset.frames[tid:tid + 1], 20)[0])
    if args.export_input:
        if args.export_input.exists():
            raise FileExistsError(args.export_input)
        args.export_input.parent.mkdir(parents=True, exist_ok=True)
        args.export_input.write_text(json.dumps(source, indent=2) + "\n", encoding="utf-8")
    print("Initial grid (IDs in checkpoint state mapping):")
    for row in source["grid"]:
        print(" ".join(map(str, row)))
    print(json.dumps(dict(trajectory_id=tid, prediction=prediction, saved_trajectory_ground_truth=truth,
                          correct=prediction["label"] == truth), indent=2))


if __name__ == "__main__":
    main()
