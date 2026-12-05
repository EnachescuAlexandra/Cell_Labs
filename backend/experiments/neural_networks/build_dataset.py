"""Generate and audit the fixed Phase 2 cohort through P1, before any training."""
import argparse
import csv
import hashlib
import json
import platform
import subprocess
from pathlib import Path
from time import perf_counter

import numpy as np

from app.datasets.archive import export_dataset, load_dataset
from app.datasets.config import read_definition
from app.ml.preprocessing import TARGET, preprocess_dataset

ROOT = Path(__file__).resolve().parents[2]
SOURCES = [("life", "game_of_life", .05, 20300101),
           ("life", "game_of_life", .10, 20300102),
           ("brain", "brians_brain", .05, 20300201),
           ("brain", "brians_brain", .10, 20300202)]


def pilot_initials():
    # Explicit Phase 1 sources: final reports must not become their own "pilot".
    result = {}
    for name in ("primary", "brain", "brain_sparse"):
        path = ROOT / "experiments/neural_networks/results" / name / "trajectories.json"
        for row in json.loads(path.read_text(encoding="utf-8")):
            result[row["initial_sha256"]] = str(path)
    return result


def build(output: Path, report: Path) -> None:
    if report.exists():
        raise FileExistsError(report)
    pilot = pilot_initials()
    seen, seeds, records, counts, sources = {}, set(), [], [], []
    for name, config, q, seed in SOURCES:
        original = read_definition(ROOT / "automata" / f"{config}.json")
        definition = type(original).model_validate({**original.model_dump(), "height": 20, "width": 20})
        probabilities = [1 - q] + [q / (len(definition.states) - 1)] * (len(definition.states) - 1)
        directory = output / f"{name}_q{q:g}"
        start = perf_counter()
        export_dataset(directory, definition, 300, 21, seed, probabilities=probabilities)
        elapsed = perf_counter() - start
        dataset = load_dataset(directory)
        subsets = preprocess_dataset(dataset, [20])
        for split, subset in subsets.items():
            positive = int(subset.labels.sum())
            counts.append(dict(automaton=name, density=q, split=split, trajectories=len(subset.labels),
                               positive=positive, negative=len(subset.labels) - positive))
            # Training must not start with a single-class validation/test subgroup.
            if not 0 < positive < len(subset.labels):
                raise ValueError(f"single-class subgroup: {counts[-1]}; review before training")
            for tid, label in zip(subset.trajectory_ids, subset.labels):
                digest = hashlib.sha256(dataset.frames[tid, 0].tobytes()).hexdigest()
                key = digest
                if key in seen or key in pilot:
                    raise ValueError(f"duplicate initial grid: {key}")
                seen[key] = (directory.name, int(tid))
                trajectory_seed = int(dataset.seeds[tid])
                if trajectory_seed in seeds:
                    raise ValueError("repeated seed across final sources")
                seeds.add(trajectory_seed)
                records.append(dict(source=directory.name, automaton=name, density=q, split=split,
                                    trajectory_id=int(tid), seed=trajectory_seed, label=int(label),
                                    initial_sha256=digest))
        source = dict(directory=directory.name, automaton=name, density=q, master_seed=seed,
                      archive_sha256=dataset.metadata.sha256, definition=definition.model_dump(by_alias=True),
                      generation_export_seconds=elapsed,
                      storage_bytes=sum(p.stat().st_size for p in directory.iterdir()))
        sources.append(source)
        print(json.dumps({**source, "definition": definition.name}), flush=True)
    report.mkdir(parents=True)
    with (report / "counts.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(counts[0]))
        writer.writeheader()
        writer.writerows(counts)
    (report / "trajectories.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    manifest = dict(version="celllab.p2.final.v1", target=TARGET, horizon=20, shape=[20, 20],
                    sources=sources, count=len(records), duplicates_within_final=0,
                    duplicates_against_pilot=0, pilot_unique_initials_checked=len(pilot),
                    python=platform.python_version(), numpy=np.__version__,
                    simulator_revision=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip())
    (report / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(counts, indent=2), flush=True)


def audit(output: Path, report: Path) -> None:
    """Verify all report rows, numeric duplicates across identities and sample replays."""
    from app.datasets.generation import trajectory
    from app.representation.mapping import StateMap

    manifest = json.loads((report / "manifest.json").read_text(encoding="utf-8"))
    records = json.loads((report / "trajectories.json").read_text(encoding="utf-8"))
    with (report / "counts.csv").open(newline="", encoding="utf-8") as file:
        counts = list(csv.DictReader(file))
    pilot = pilot_initials()
    seen, seen_seeds, replayed = set(), set(), []
    verified = 0
    for source in manifest["sources"]:
        dataset = load_dataset(output / source["directory"])
        if (dataset.metadata.sha256 != source["archive_sha256"]
                or dataset.metadata.automaton.model_dump(by_alias=True) != source["definition"]):
            raise ValueError("source changed")
        subsets = preprocess_dataset(dataset, [20])
        selected = [r for r in records if r["source"] == source["directory"]]
        if len(selected) != len(dataset.frames) or len({r["trajectory_id"] for r in selected}) != len(selected):
            raise ValueError("missing or duplicated report trajectories")
        for row in selected:
            tid = row["trajectory_id"]
            digest = hashlib.sha256(dataset.frames[tid, 0].tobytes()).hexdigest()
            seed = int(dataset.seeds[tid])
            if digest in seen or digest in pilot or seed in seen_seeds:
                raise ValueError("duplicate numeric initial configuration or final seed")
            seen.add(digest)
            seen_seeds.add(seed)
            subset = subsets[row["split"]]
            label = subset.labels[subset.trajectory_ids == tid]
            if (label.shape != (1,) or int(label[0]) != row["label"]
                    or digest != row["initial_sha256"] or seed != row["seed"]):
                raise ValueError("report mismatch")
            verified += 1
        mapping = StateMap(dataset.metadata.automaton.states)
        for tid in (0, len(dataset.frames) - 1):
            np.testing.assert_array_equal(dataset.frames[tid], trajectory(
                dataset.metadata.automaton, mapping.decode(dataset.frames[tid, 0]), 21))
            replayed.append(f"{source['directory']}:{tid}")
    for row in counts:
        selected = [r for r in records if r["automaton"] == row["automaton"]
                    and r["density"] == float(row["density"]) and r["split"] == row["split"]]
        if (len(selected) != int(row["trajectories"])
                or sum(r["label"] for r in selected) != int(row["positive"])
                or len(selected) - sum(r["label"] for r in selected) != int(row["negative"])):
            raise ValueError("incorrect class counts")
    result = dict(verified_trajectory_labels_seeds_splits=verified,
                  unique_numeric_initial_grids=len(seen), duplicates_against_pilot=0,
                  pilot_numeric_grids_checked=len(pilot), replay_verified=replayed,
                  note="Exact numeric duplicate check ignores identity; symmetries/near-duplicates not checked.")
    (report / "audit.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("experiments/neural_networks/output/final"))
    parser.add_argument("--report", type=Path, default=Path("experiments/neural_networks/results/final"))
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    if not args.audit_only:
        build(args.output, args.report)
    audit(args.output, args.report)


if __name__ == "__main__":
    main()
