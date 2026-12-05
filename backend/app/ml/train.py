"""Reproducible training; checkpoint selection reads validation loss only."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import random
from time import perf_counter

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from app.ml.baselines import fit_baselines
from app.ml.contract import AUTOMATA, TARGET, definition_hash, validate_metadata
from app.ml.data import load_examples
from app.ml.encoding import encode_initials
from app.ml.model import SmallCNN


def model_metadata(definitions, source_hashes):
    metadata = dict(version="celllab.p2.cnn.v1", architecture="small_cnn_v1", target=TARGET,
                    horizon=20, shape=[20, 20], channels=3, automata=list(AUTOMATA),
                    definitions=definitions, definition_hashes={k: definition_hash(v) for k, v in definitions.items()},
                    state_maps={k: {s: i for i, s in enumerate(v["states"])} for k, v in definitions.items()},
                    threshold=.5, source_archive_hashes=source_hashes)
    validate_metadata(metadata)
    return metadata


def seed_training(seed, threads):
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.set_num_threads(threads)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False


def train_experiment(train, validation, metadata, output: Path, *, seed=42, learning_rate=.001,
                     batch_size=64, epochs=60, patience=12, threads=2, device="cpu",
                     optimizer_name="Adam", weight_decay=0.):
    if (type(seed) is not int or seed < 0 or learning_rate <= 0 or not np.isfinite(learning_rate)
            or min(batch_size, epochs, patience, threads) < 1):
        raise ValueError("invalid training configuration")
    validate_metadata(metadata)
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    seed_training(seed, threads)
    selected_device = torch.device("cuda" if device == "auto" and torch.cuda.is_available()
                                   else "cpu" if device == "auto" else device)
    train_x, train_id = encode_initials(train.grids, train.identities)
    val_x, val_id = encode_initials(validation.grids, validation.identities)
    train_y = torch.from_numpy(train.labels.astype(np.float32))
    val_y = torch.from_numpy(validation.labels.astype(np.float32)).to(selected_device)
    loader = DataLoader(TensorDataset(train_x, train_id, train_y), batch_size=batch_size,
                        shuffle=True, generator=torch.Generator().manual_seed(seed), num_workers=0)
    val_x, val_id = val_x.to(selected_device), val_id.to(selected_device)
    if metadata["version"] == "celllab.p2.nn.v3":
        from app.ml.architectures import build_model
        model = build_model(metadata["architecture"], metadata.get("normalization")).to(selected_device)
    else:
        model = SmallCNN().to(selected_device)
    if optimizer_name not in ("Adam", "AdamW") or weight_decay < 0:
        raise ValueError("unsupported optimizer or weight decay")
    optimizer_class = torch.optim.Adam if optimizer_name == "Adam" else torch.optim.AdamW
    optimizer = optimizer_class(model.parameters(), lr=learning_rate, weight_decay=weight_decay)
    loss_function = nn.BCEWithLogitsLoss()
    config = dict(seed=seed, learning_rate=learning_rate, batch_size=batch_size, epochs=epochs,
                  patience=patience, threads=threads, device=str(selected_device),
                  python=platform.python_version(), numpy=np.__version__, torch=str(torch.__version__),
                  train_count=len(train.labels), validation_count=len(validation.labels),
                  parameter_count=sum(p.numel() for p in model.parameters()),
                  optimizer=optimizer_name, weight_decay=weight_decay,
                  selection="minimum validation BCE; validation accuracy logged at 0.5; no test selection")
    baselines = fit_baselines(train)
    (output / "baselines.json").write_text(json.dumps(baselines, indent=2) + "\n", encoding="utf-8")
    best_loss, best_epoch, stale, history = float("inf"), 0, 0, []
    start = perf_counter()
    for epoch in range(1, epochs + 1):
        model.train()
        loss_sum = 0.
        for grids, identities, labels in loader:
            grids, identities, labels = grids.to(selected_device), identities.to(selected_device), labels.to(selected_device)
            optimizer.zero_grad()
            loss = loss_function(model(grids, identities), labels)
            loss.backward()
            optimizer.step()
            loss_sum += float(loss.detach()) * len(labels)
        model.eval()
        with torch.no_grad():
            logits = model(val_x, val_id)
            val_loss = float(loss_function(logits, val_y))
            val_accuracy = float(((logits >= 0) == (val_y >= .5)).float().mean())
        if not np.isfinite(val_loss) or not np.isfinite(loss_sum):
            raise ValueError("nonfinite training loss")
        row = dict(epoch=epoch, train_loss=loss_sum / len(train_y), validation_loss=val_loss,
                   validation_accuracy=val_accuracy)
        history.append(row)
        if val_loss < best_loss:
            best_loss, best_epoch, stale = val_loss, epoch, 0
            torch.save(dict(state_dict={k: v.detach().cpu() for k, v in model.state_dict().items()},
                            metadata=metadata, config=config, best_epoch=epoch, validation_loss=val_loss),
                       output / "model.pt")
        else:
            stale += 1
        if epoch == 1 or epoch % 5 == 0:
            print(json.dumps(row), flush=True)
        if stale >= patience:
            break
    result = dict(config=config, metadata=metadata, best_epoch=best_epoch, best_validation_loss=best_loss,
                  epochs_completed=len(history), training_seconds=perf_counter() - start,
                  checkpoint_sha256=hashlib.sha256((output / "model.pt").read_bytes()).hexdigest(),
                  history=history)
    (output / "training.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    with (output / "learning_curves.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(history[0]))
        writer.writeheader()
        writer.writerows(history)
    print(json.dumps({k: v for k, v in result.items() if k not in ("history", "metadata")}), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("experiments/neural_networks/output/final"))
    parser.add_argument("--manifest", type=Path, default=Path("experiments/neural_networks/results/final/manifest.json"))
    parser.add_argument("--output", type=Path, default=Path("experiments/neural_networks/runs/seed42"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--learning-rate", type=float, default=.001)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--epochs", type=int, default=60)
    parser.add_argument("--patience", type=int, default=12)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--device", choices=("cpu", "cuda", "auto"), default="cpu")
    args = parser.parse_args()
    examples, definitions, manifest = load_examples(args.data, args.manifest, splits=("train", "validation"))
    metadata = model_metadata(definitions, [s["archive_sha256"] for s in manifest["sources"]])
    train_experiment(examples["train"], examples["validation"], metadata, args.output, seed=args.seed,
                     learning_rate=args.learning_rate, batch_size=args.batch_size, epochs=args.epochs,
                     patience=args.patience, threads=args.threads, device=args.device)


if __name__ == "__main__":
    main()
