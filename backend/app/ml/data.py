"""Offline P1 archive adapter. This module is never imported by inference."""
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np

from app.datasets.archive import load_dataset
from app.ml.contract import AUTOMATA, TARGET
from app.ml.preprocessing import preprocess_dataset


@dataclass
class Examples:
    grids: np.ndarray
    labels: np.ndarray
    identities: np.ndarray
    densities: np.ndarray
    keys: list[str]


def load_examples(root: Path, manifest_path: Path, splits=("train", "validation", "test"), *, allow_confirmatory=False):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("role") == "confirmatory_only" and not allow_confirmatory:
        raise ValueError("confirmatory-only data cannot enter fitting/model selection; explicit evaluation opt-in required")
    if (manifest["target"] != TARGET or manifest["horizon"] != 20
            or manifest["shape"] != [20, 20] or not set(splits) <= {"train", "validation", "test"}):
        raise ValueError("unsupported dataset contract")
    pieces = {split: [] for split in splits}
    definitions = {}
    for source in manifest["sources"]:
        dataset = load_dataset(root / source["directory"])
        actual = dataset.metadata.automaton.model_dump(by_alias=True)
        if actual != source["definition"] or dataset.metadata.sha256 != source["archive_sha256"]:
            raise ValueError("source definition or archive changed")
        name = source["automaton"]
        if name in definitions and definitions[name] != actual:
            raise ValueError("different rules for the same identity")
        definitions[name] = actual
        subsets = preprocess_dataset(dataset, [20])
        for split in splits:
            rows = subsets[split]
            n = len(rows.labels)
            pieces[split].append(Examples(rows.initial_grids, rows.labels,
                np.full(n, AUTOMATA.index(name), dtype=np.int64), np.full(n, source["density"]),
                [f"{source['directory']}:{int(t)}" for t in rows.trajectory_ids]))
    result = {}
    for split, groups in pieces.items():
        result[split] = Examples(*[np.concatenate([getattr(g, field) for g in groups])
                                  for field in ("grids", "labels", "identities", "densities")],
                                 [key for g in groups for key in g.keys])
    return result, definitions, manifest
