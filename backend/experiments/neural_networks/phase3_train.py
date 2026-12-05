"""Fit the frozen four-model/three-seed protocol using train and validation only."""
import json
from pathlib import Path
import shutil

import numpy as np
import torch

from app.ml.architectures import ARCHITECTURES, build_model
from app.ml.baselines import baseline_probabilities, fit_baselines
from app.ml.data import load_examples
from app.ml.encoding import encode_initials
from app.ml.predict import Predictor
from app.ml.selection import choose_architecture, choose_threshold
from app.ml.train import model_metadata, train_experiment
from experiments.neural_networks.phase3_data import ROOT, REPORT, DATA_ROOT, RUN_ROOT, digest


def run():
    destination = REPORT / "selection.json"
    if destination.exists():
        raise FileExistsError(destination)
    protocol = json.loads((REPORT / "protocol.json").read_text())
    if digest(ROOT / "experiments/neural_networks/phase3_protocol.json") != digest(REPORT / "protocol.json"):
        raise ValueError("frozen protocol changed")
    data, definitions, manifest = load_examples(DATA_ROOT / "development",
        REPORT / "development.json", splits=("train", "validation"))
    train, validation = data["train"], data["validation"]
    x_val, id_val = encode_initials(validation.grids, validation.identities)
    diagnostics = ROOT / "experiments/neural_networks/phase3_diagnostics_protocol.json"
    if not (REPORT / "diagnostics_protocol.json").exists():
        shutil.copyfile(diagnostics, REPORT / "diagnostics_protocol.json")
    if digest(diagnostics) != digest(REPORT / "diagnostics_protocol.json"):
        raise ValueError("frozen diagnostics changed")
    reference = ROOT / "experiments/neural_networks/phase3_reference_protocol.json"
    if not (REPORT / "reference_protocol.json").exists():
        shutil.copyfile(reference, REPORT / "reference_protocol.json")
    if digest(reference) != digest(REPORT / "reference_protocol.json"):
        raise ValueError("frozen reference evaluation changed")
    shuffled = validation.grids.copy()
    rng = np.random.default_rng(31415)
    for grid in shuffled:
        rng.shuffle(grid.reshape(-1))
    x_shuffled, _ = encode_initials(shuffled, validation.identities)
    # G0-only normalization, fitted exclusively on training grids.
    proportions = np.stack([(train.grids == i).mean(axis=(1, 2)) for i in range(3)], axis=1)
    normalization = dict(mean=proportions.mean(axis=0).tolist(),
                         scale=np.maximum(proportions.std(axis=0), 1e-6).tolist())
    results = {}
    for architecture in ARCHITECTURES:
        probabilities, shuffled_probabilities, runs = [], [], []
        for seed in protocol["training_seeds"]:
            path = RUN_ROOT / architecture / str(seed)
            metadata = model_metadata(definitions, [s["archive_sha256"] for s in manifest["sources"]])
            metadata.update(version="celllab.p2.nn.v3", architecture=architecture,
                            normalization=normalization if architecture == "hybrid" else None,
                            protocol_sha256=digest(REPORT / "protocol.json"),
                            encoding="three-channel state-order one-hot; Life third channel zero",
                            parameter_count=sum(p.numel() for p in build_model(architecture).parameters()))
            if (path / "training.json").exists():
                result = json.loads((path / "training.json").read_text())
                if result["metadata"] != metadata or result["checkpoint_sha256"] != digest(path / "model.pt"):
                    raise ValueError("completed run changed; refusing to reuse")
            else:
                result = train_experiment(train, validation, metadata, path, seed=seed,
                    epochs=protocol["epochs"], patience=protocol["patience"],
                    learning_rate=protocol["learning_rate"], batch_size=protocol["batch_size"],
                    threads=protocol["threads"], device=protocol["device"],
                    optimizer_name="Adam" if architecture == "original" else "AdamW",
                    weight_decay=0. if architecture == "original" else .001)
            predictor = Predictor(path / "model.pt")
            with torch.inference_mode():
                probability = torch.sigmoid(predictor.model(x_val, id_val)).numpy()
                shuffled_probability = torch.sigmoid(predictor.model(x_shuffled, id_val)).numpy()
            probabilities.append(probability)
            shuffled_probabilities.append(shuffled_probability)
            report_path = REPORT / "training" / architecture / str(seed)
            report_path.mkdir(parents=True, exist_ok=True)
            for name in ("training.json", "learning_curves.csv"):
                target = report_path / name
                if not target.exists():
                    shutil.copyfile(path / name, target)
            runs.append(dict(seed=seed, checkpoint=str((path / "model.pt").relative_to(ROOT)).replace("\\", "/"),
                             sha256=digest(path / "model.pt"), best_epoch=result["best_epoch"],
                             training_seconds=result["training_seconds"]))
        selected = choose_threshold(validation.labels, probabilities, protocol["threshold_grid"])
        results[architecture] = {**selected, "parameter_count": metadata["parameter_count"], "runs": runs}
        from app.ml.metrics import binary_metrics
        results[architecture]["validation_spatial_ablation"] = [dict(seed=seed,
            original_macro_f1=binary_metrics(validation.labels, p, selected["threshold"])["macro_f1"],
            shuffled_original_label_macro_f1=binary_metrics(validation.labels, s, selected["threshold"])["macro_f1"],
            mean_absolute_probability_change=float(np.mean(np.abs(p-s))))
            for seed, p, s in zip(protocol["training_seeds"], probabilities, shuffled_probabilities)]
        print("VALIDATION " + json.dumps({"architecture": architecture, **selected}), flush=True)
    baseline = fit_baselines(train)
    baseline_validation = baseline_probabilities(baseline, validation)
    thresholds = {name: choose_threshold(validation.labels, [p], protocol["threshold_grid"])
                  for name, p in baseline_validation.items()}
    selection = dict(protocol_sha256=digest(REPORT / "protocol.json"),
                     reference_protocol_sha256=digest(REPORT / "reference_protocol.json"),
                     diagnostics_sha256=digest(REPORT / "diagnostics_protocol.json"),
                     development_manifest_sha256=digest(REPORT / "development.json"),
                     confirmatory_manifest_sha256=digest(REPORT / "confirmatory.json"),
                     architectures=results, baseline_thresholds=thresholds, baselines=baseline,
                     selected_architecture=choose_architecture(results), deployment_seed=42,
                     baseline_comparator=min(thresholds, key=lambda name: (-thresholds[name]["mean_macro_f1"], name)),
                     confirmation_predictions_inspected=False,
                     seed_policy="fixed seed 42, never best individual seed",
                     selection="mean validation macro F1 across 42/123/2026; ties fewer parameters then name")
    destination.write_text(json.dumps(selection, indent=2) + "\n", encoding="utf-8")
    print("FROZEN SELECTION " + selection["selected_architecture"], flush=True)


if __name__ == "__main__":
    run()
