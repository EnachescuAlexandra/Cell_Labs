"""Fresh P1-compatible Phase 3 development/confirmatory cohorts and leakage audit."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
from time import perf_counter

import numpy as np

from app.datasets.archive import export_dataset, load_dataset
from app.ml.contract import definition_hash
from app.ml.preprocessing import preprocess_dataset

ROOT = Path(__file__).resolve().parents[2]


def run_paths(name: str):
    if not re.fullmatch(r"phase3(?:-[A-Za-z0-9_-]+)?", name):
        raise ValueError("CELLLAB_P2_RUN must be phase3 or phase3-<safe run name>")
    return tuple(ROOT / "experiments/neural_networks" / folder / name for folder in ("results", "output", "runs"))


RUN_NAME = os.environ.get("CELLLAB_P2_RUN", "phase3")
REPORT, DATA_ROOT, RUN_ROOT = run_paths(RUN_NAME)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def symmetry_hash(grid: np.ndarray) -> str:
    """D4 canonical key for a square fixed-boundary isotropic automaton grid."""
    return min(hashlib.sha256(np.ascontiguousarray(view).tobytes()).hexdigest()
               for k in range(4) for view in (np.rot90(grid, k), np.fliplr(np.rot90(grid, k))))


def preserve_reference() -> None:
    paths = [p for parent in (ROOT / "experiments/neural_networks/results", ROOT / "experiments/neural_networks/runs")
             for p in parent.rglob("*") if p.is_file()
             and not any(part.startswith("phase3") for part in p.relative_to(ROOT).parts)]
    record = {str(p.relative_to(ROOT)).replace("\\", "/"): digest(p) for p in paths}
    (REPORT / "reference_artifacts.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def historical_initials():
    exact, symmetric = set(), set()
    metadata_paths = [p for name in ("primary", "brain", "brain_sparse", "final")
                      for p in (ROOT / "experiments/neural_networks/output" / name).rglob("metadata.json")]
    for metadata in metadata_paths:
        dataset = load_dataset(metadata.parent)
        for grid in dataset.frames[:, 0]:
            exact.add(hashlib.sha256(grid.tobytes()).hexdigest())
            symmetric.add(symmetry_hash(grid))
    if len(exact) != 1488:
        raise ValueError(f"expected 1488 preserved pilot/Phase 2 initials, found {len(exact)}")
    return exact, symmetric


def build(protocol: Path) -> None:
    if REPORT.exists():
        raise FileExistsError(REPORT)
    REPORT.mkdir(parents=True)
    config = json.loads(protocol.read_text(encoding="utf-8"))
    (REPORT / "protocol.json").write_bytes(protocol.read_bytes())
    preserve_reference()
    old_exact, old_sym = historical_initials()
    seen, seen_sym, all_records, counts = set(), set(), [], []
    old = json.loads((ROOT / "experiments/neural_networks/results/final/manifest.json").read_text())
    costs = []
    for cohort in ("development", "confirmatory"):
        sources = []
        for index, template in enumerate(old["sources"]):
            count = config[f"{cohort}_per_source"]
            seed = config[f"{cohort}_seeds"][index]
            name, q, definition = template["automaton"], template["density"], template["definition"]
            from app.models.automaton import AutomatonDefinition
            automaton = AutomatonDefinition.model_validate(definition)
            path = DATA_ROOT / cohort / template["directory"]
            start = perf_counter()
            export_dataset(path, automaton, count, 21, seed,
                           probabilities=[1 - q] + [q / (len(automaton.states) - 1)] * (len(automaton.states) - 1))
            seconds = perf_counter() - start
            dataset = load_dataset(path)
            subsets = preprocess_dataset(dataset, [20])
            for split, rows in subsets.items():
                positives = int(rows.labels.sum())
                counts.append(dict(cohort=cohort, automaton=name, density=q, native_split=split,
                                   count=len(rows.labels), positive=positives, negative=len(rows.labels)-positives))
                for tid, label in zip(rows.trajectory_ids, rows.labels):
                    grid = dataset.frames[tid, 0]
                    key = hashlib.sha256(grid.tobytes()).hexdigest()
                    sym = symmetry_hash(grid)
                    if key in seen or key in old_exact:
                        raise ValueError("exact duplicate initial configuration")
                    if sym in seen_sym or sym in old_sym:
                        raise ValueError("D4-equivalent initial configuration; review before training")
                    seen.add(key)
                    seen_sym.add(sym)
                    all_records.append(dict(cohort=cohort, source=path.name, native_split=split,
                        automaton=name, density=q, trajectory_id=int(tid), label=int(label),
                        seed=int(dataset.seeds[tid]), initial_sha256=key, symmetry_sha256=sym))
            source = dict(directory=path.name, automaton=name, density=q, master_seed=seed,
                          archive_sha256=dataset.metadata.sha256, definition=definition,
                          definition_hash=definition_hash(definition), generation_seconds=seconds,
                          bytes=sum(p.stat().st_size for p in path.iterdir()))
            sources.append(source)
            costs.append(dict(cohort=cohort, **source))
            print(json.dumps({k: v for k, v in costs[-1].items() if k != "definition"}), flush=True)
        manifest = dict(version="celllab.p2.phase3.data.v1", cohort=cohort, target=config["target"],
                        horizon=20, shape=[20, 20], sources=sources,
                        protocol_sha256=digest(protocol), role="model_selection" if cohort == "development" else "confirmatory_only")
        (REPORT / f"{cohort}.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    with (REPORT / "counts.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(counts[0]))
        writer.writeheader()
        writer.writerows(counts)
    (REPORT / "trajectories.json").write_text(json.dumps(all_records, indent=2) + "\n", encoding="utf-8")
    audit = dict(count=len(all_records), historical_initials=len(old_exact), exact_duplicates=0,
                 d4_duplicates=0, generation_seconds=sum(s["generation_seconds"] for s in costs),
                 storage_bytes=sum(s["bytes"] for s in costs),
                 protocol_sha256=digest(protocol), confirmation_not_for_selection=True)
    (REPORT / "data_audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit), flush=True)
    print(json.dumps(counts, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=ROOT / "experiments/neural_networks/phase3_protocol.json")
    build(parser.parse_args().protocol)
