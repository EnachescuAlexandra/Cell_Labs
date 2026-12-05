"""Export measured training/validation learning curves using optional Matplotlib."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--training", type=Path, default=Path("experiments/neural_networks/runs/seed42/training.json"))
    parser.add_argument("--output", type=Path, default=Path("experiments/neural_networks/results/nn_seed42/learning_curves.png"))
    args = parser.parse_args()
    report = json.loads(args.training.read_text(encoding="utf-8"))
    rows = report["history"]
    fig, axis = plt.subplots(figsize=(7, 4), layout="constrained")
    for field, label in (("train_loss", "Training"), ("validation_loss", "Validation")):
        axis.plot([r["epoch"] for r in rows], [r[field] for r in rows], label=label)
    axis.axvline(report["best_epoch"], linestyle="--", color="gray", label="Selected checkpoint")
    axis.set(xlabel="Epoch", ylabel="Binary cross-entropy", title="Fixed-point prediction: seed 42, N=20")
    axis.legend()
    axis.grid(alpha=.2)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=160)
    plt.close(fig)
    print(args.output)


if __name__ == "__main__":
    main()
