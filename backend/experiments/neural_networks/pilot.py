"""Small offline pilot, reusing P1 export/load/generation and the L6 simulator."""
import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

from app.datasets.archive import export_dataset, load_dataset
from app.datasets.config import read_definition
from app.datasets.generation import generate, trajectory
from app.ml.preprocessing import TARGET, preprocess_dataset
from app.representation.mapping import StateMap

ROOT = Path(__file__).resolve().parents[2]
HORIZONS = [5, 10, 20]
DENSITIES = [0.02, 0.05, 0.1, 0.2, 0.35, 0.5]
CONFIGS = {"life": "game_of_life", "crystal": "crystal_growth",
           "brain": "brians_brain", "cyclic": "cyclic_automaton"}


def definition_for(name):
    original = read_definition(ROOT / "automata" / f"{CONFIGS[name]}.json")
    return type(original).model_validate({**original.model_dump(), "height": 20, "width": 20})


def benchmark(names):
    results = []
    for name in names:
        definition = definition_for(name)
        start = perf_counter()
        frames, _ = generate(definition, 3, 21, 20261205)
        seconds = perf_counter() - start
        row = dict(automaton=name, trajectories=3, steps=21, seconds=seconds,
                   seconds_per_trajectory=seconds / 3, frame_bytes=frames.nbytes,
                   estimated_72_trajectory_seconds=seconds * 24)
        results.append(row)
        print(json.dumps(row), flush=True)
    return results


def run(output, report, names, count, activities, seed_offset):
    if report.exists():
        raise FileExistsError(report)
    report.mkdir(parents=True)
    summary, details, exports, seen = [], [], [], {}
    duplicate_rows = []
    for name in names:
        definition = definition_for(name)
        # Multistate q denotes total nonzero-state probability, shared equally.
        scenarios = [("mixed", None)] if len(definition.states) == 2 else [
            (f"q{q:g}", q) for q in activities]
        for scenario, q in scenarios:
            path = output / f"{name}_{scenario}"
            seed = 20261205 + seed_offset + list(CONFIGS).index(name) * 1000 + (0 if q is None else int(q * 100))
            probabilities = None if q is None else [1 - q] + [q / (len(definition.states) - 1)] * (len(definition.states) - 1)
            trajectories = count if q is None else count // len(scenarios)
            start = perf_counter()
            export_dataset(path, definition, trajectories, 21, seed,
                           densities=DENSITIES if q is None else None, probabilities=probabilities)
            elapsed = perf_counter() - start
            start = perf_counter()
            dataset = load_dataset(path)
            load_seconds = perf_counter() - start
            rows = preprocess_dataset(dataset, HORIZONS)
            # Independently replay the first and last histories through P1's engine.
            mapping = StateMap(definition.states)
            for tid in (0, trajectories - 1):
                replay = trajectory(definition, mapping.decode(dataset.frames[tid, 0]), 21)
                np.testing.assert_array_equal(replay, dataset.frames[tid])
            split_of = {int(i): split for split, ids in dataset.splits.items() for i in ids}
            for tid, history in enumerate(dataset.frames):
                raw_hash = hashlib.sha256(history[0].tobytes()).hexdigest()
                key = (name, raw_hash)
                source = f"{name}_{scenario}:{tid}"
                if key in seen:
                    duplicate_rows.append(dict(first=seen[key], second=source, same_automaton=True))
                else:
                    seen[key] = source
                equal = np.all(history[:-1] == history[1:], axis=(1, 2))
                fixed = np.flatnonzero(equal)
                density = dataset.metadata.density_by_id[tid] if q is None else q
                details.append(dict(source=f"{name}_{scenario}", automaton=name, trajectory_id=tid,
                                    seed=int(dataset.seeds[tid]), split=split_of[tid], density=density,
                                    initial_nonzero_fraction=float(np.mean(history[0] != 0)),
                                    initially_empty=bool(not np.any(history[0])),
                                    initial_sha256=raw_hash,
                                    first_fixed_t=int(fixed[0]) if fixed.size else None,
                                    labels={str(n): int(np.any(equal[:n + 1])) for n in HORIZONS}))
            for split, subset in [("all", None), *rows.items()]:
                for density in DENSITIES if q is None else [q]:
                    ids = [tid for tid in range(trajectories)
                           if (split == "all" or split_of[tid] == split)
                           and (q is not None or dataset.metadata.density_by_id[tid] == density)]
                    for n in HORIZONS:
                        if subset is None:
                            selected = [d for d in details if d["source"] == f"{name}_{scenario}"
                                        and d["trajectory_id"] in ids]
                            positive = sum(d["labels"][str(n)] for d in selected)
                        else:
                            mask = np.isin(subset.trajectory_ids, ids) & (subset.horizons == n)
                            positive = int(subset.labels[mask].sum())
                        summary.append(dict(automaton=name, scenario=scenario, split=split,
                                            density=density, horizon=n, trajectories=len(ids),
                                            positive=positive, negative=len(ids) - positive))
            storage = {f.name: f.stat().st_size for f in path.iterdir() if f.is_file()}
            item = dict(source=f"{name}_{scenario}", seed=seed, trajectories=trajectories,
                        generation_and_export_seconds=elapsed, load_verify_seconds=load_seconds,
                        storage_bytes=storage, total_storage_bytes=sum(storage.values()),
                        frame_bytes=dataset.frames.nbytes, archive_sha256=dataset.metadata.sha256,
                        split_counts={k: len(v) for k, v in dataset.splits.items()},
                        replay_verified_trajectory_ids=[0, trajectories - 1])
            exports.append(item)
            print(json.dumps(item), flush=True)
    with (report / "counts.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    (report / "trajectories.json").write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8")
    provenance = dict(target=TARGET, horizons=HORIZONS, shape=[20, 20], steps=21,
                      command=sys.argv, python=platform.python_version(), numpy=np.__version__,
                      platform=platform.platform(), simulator_revision=subprocess.check_output(
                          ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                      note="Working tree may contain uncommitted P2 changes; P1/engine unchanged.",
                      exports=exports, duplicate_initials_within_automaton=duplicate_rows,
                      independent_trajectory_count=len(details))
    (report / "run.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(f"Report: {report}; independent trajectories: {len(details)}; duplicates: {len(duplicate_rows)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--automata", nargs="+", choices=CONFIGS, default=["life", "crystal"])
    parser.add_argument("--benchmark-only", action="store_true")
    parser.add_argument("--count", type=int, default=72, help="per automaton; divisible by 18")
    parser.add_argument("--activities", type=float, nargs="+", default=[0.1, 0.3, 0.6],
                        help="multistate total nonzero probability; others equiprobable")
    parser.add_argument("--seed-offset", type=int, default=0)
    parser.add_argument("--output", type=Path, default=Path("experiments/neural_networks/output/primary"))
    parser.add_argument("--report", type=Path, default=Path("experiments/neural_networks/results/primary"))
    args = parser.parse_args()
    if args.count < 18 or args.count % 18:
        parser.error("count must be a positive multiple of 18")
    if (not args.activities or len(set(args.activities)) != len(args.activities)
            or any(not 0 < q < 1 for q in args.activities)
            or args.count % len(args.activities) or args.count // len(args.activities) < 3
            or args.seed_offset < 0):
        parser.error("distinct activities in (0,1), >=3 trajectories per activity, nonnegative seed offset")
    if args.benchmark_only:
        benchmark(args.automata)
    else:
        run(args.output, args.report, args.automata, args.count, args.activities, args.seed_offset)


if __name__ == "__main__":
    main()
