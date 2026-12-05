"""Evaluate frozen checkpoints/baselines; never select a model from test results."""
import argparse
import json
from pathlib import Path

import torch

from app.ml.baselines import baseline_probabilities
from app.ml.contract import definition_hash
from app.ml.data import load_examples
from app.ml.encoding import encode_initials
from app.ml.metrics import grouped_metrics
from app.ml.predict import Predictor


def evaluate(run: Path, data: Path, manifest: Path, output: Path):
    if output.exists():
        raise FileExistsError(output)
    predictor = Predictor(run / "model.pt")
    examples, definitions, sources = load_examples(data, manifest, splits=("test",))
    if ([s["archive_sha256"] for s in sources["sources"]] != predictor.metadata["source_archive_hashes"]
            or any(definition_hash(d) != predictor.metadata["definition_hashes"][name] for name, d in definitions.items())):
        raise ValueError("evaluation sources differ from the frozen checkpoint")
    test = examples["test"]
    x, identities = encode_initials(test.grids, test.identities)
    with torch.inference_mode():
        cnn = torch.sigmoid(predictor.model(x, identities)).numpy()
    baselines = json.loads((run / "baselines.json").read_text(encoding="utf-8"))
    probabilities = {"cnn": cnn, **baseline_probabilities(baselines, test)}
    results = {name: grouped_metrics(test, values) for name, values in probabilities.items()}
    predictions = [dict(key=key, automaton=predictor.metadata["automata"][int(identity)],
                        density=float(density), label=int(label),
                        probabilities={name: float(values[i]) for name, values in probabilities.items()},
                        correct=bool((cnn[i] >= .5) == label))
                   for i, (key, identity, density, label) in enumerate(zip(
                       test.keys, test.identities, test.densities, test.labels))]
    report = dict(split="test", threshold=.5, confusion_matrix_order="rows=true [0,1], columns=predicted [0,1]",
                  zero_division=0, metrics=results, predictions=predictions)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({name: values["overall"] for name, values in results.items()}, indent=2))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=Path("experiments/neural_networks/runs/seed42"))
    parser.add_argument("--data", type=Path, default=Path("experiments/neural_networks/output/final"))
    parser.add_argument("--manifest", type=Path, default=Path("experiments/neural_networks/results/final/manifest.json"))
    parser.add_argument("--output", type=Path, default=Path("experiments/neural_networks/results/nn_seed42/evaluation.json"))
    args = parser.parse_args()
    torch.set_num_threads(2)
    evaluate(args.run, args.data, args.manifest, args.output)


if __name__ == "__main__":
    main()
