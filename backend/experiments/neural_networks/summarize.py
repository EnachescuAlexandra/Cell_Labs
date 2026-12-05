"""Combine recorded pilot reports; this never runs a simulator or trains an NN."""
import argparse
import csv
import json
from pathlib import Path


def verify_sources(root):
    """Check every recorded label/count against P1 archives and P2 preprocessing."""
    from app.datasets.archive import load_dataset
    from app.ml.preprocessing import preprocess_dataset

    verified = 0
    for group in ("primary", "brain", "brain_sparse"):
        report = json.loads((root / group / "run.json").read_text())
        details = json.loads((root / group / "trajectories.json").read_text())
        with (root / group / "counts.csv").open(newline="", encoding="utf-8") as file:
            counts = list(csv.DictReader(file))
        for export in report["exports"]:
            dataset = load_dataset(root.parent / "output" / group / export["source"])
            subsets = preprocess_dataset(dataset, [5, 10, 20])
            records = [d for d in details if d["source"] == export["source"]]
            for record in records:
                rows = subsets[record["split"]]
                mask = rows.trajectory_ids == record["trajectory_id"]
                if (rows.labels[mask].tolist() != [record["labels"][str(n)] for n in (5, 10, 20)]
                        or int(dataset.seeds[record["trajectory_id"]]) != record["seed"]):
                    raise ValueError(f"misaligned label/seed: {record}")
            for row in counts:
                if (row["automaton"] != records[0]["automaton"]
                        or row["scenario"] != export["source"].split("_", 1)[1]):
                    continue
                selected = [d for d in records if d["density"] == float(row["density"])
                            and (row["split"] == "all" or d["split"] == row["split"])]
                if (len(selected) != int(row["trajectories"])
                        or sum(d["labels"][row["horizon"]] for d in selected) != int(row["positive"])
                        or int(row["negative"]) + int(row["positive"]) != len(selected)):
                    raise ValueError(f"incorrect count: {row}")
            verified += len(records)
    print(f"Verified {verified} source trajectory labels/seeds and all recorded counts.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-sources", action="store_true", help="requires local pilot NPZ exports")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent / "results"
    if args.verify_sources:
        verify_sources(root)
    details, runs = [], []
    for group in ("primary", "brain", "brain_sparse"):
        runs.append(json.loads((root / group / "run.json").read_text()))
        details.extend({**d, "report": group} for d in json.loads(
            (root / group / "trajectories.json").read_text()))
    seen, grids, duplicates, cross_auto = {}, {}, [], []
    for row in details:
        source = (row["report"], row["source"], row["trajectory_id"])
        key = (row["automaton"], row["initial_sha256"])
        if key in seen:
            duplicates.append([seen[key], source])
        seen[key] = source
        digest = row["initial_sha256"]
        if digest in grids and grids[digest][0] != row["automaton"]:
            cross_auto.append([grids[digest], source])
        grids[digest] = (row["automaton"], source)
    checks = []
    for group, automaton in (("primary", "life"), ("primary", "crystal"),
                             ("brain", "brain"), ("brain_sparse", "brain")):
        rows = [d for d in details if d["report"] == group and d["automaton"] == automaton]
        train = [d for d in rows if d["split"] == "train"]
        test = [d for d in rows if d["split"] == "test"]
        for n in ("5", "10", "20"):
            majority = int(sum(d["labels"][n] for d in train) * 2 >= len(train))
            lookup = {}
            for q in {d["density"] for d in train}:
                subset = [d for d in train if d["density"] == q]
                lookup[q] = int(sum(d["labels"][n] for d in subset) * 2 >= len(subset))
            checks.append(dict(report=group, automaton=automaton, horizon=int(n),
                               test_count=len(test),
                               majority_test_correct=sum(d["labels"][n] == majority for d in test),
                               density_lookup_test_correct=sum(
                                   d["labels"][n] == lookup[d["density"]] for d in test)))
    summary = dict(
        independent_trajectories=len(details), trajectory_horizon_rows=len(details) * 3,
        unique_initials_with_automaton=len(seen), duplicates=duplicates,
        identical_numeric_initials_across_automata=cross_auto,
        initially_empty=sum(d["initially_empty"] for d in details),
        initially_fixed=sum(d["first_fixed_t"] == 0 for d in details),
        generation_export_seconds=sum(e["generation_and_export_seconds"] for r in runs for e in r["exports"]),
        archive_storage_bytes=sum(e["total_storage_bytes"] for r in runs for e in r["exports"]),
        replay_verified_histories=sum(len(e["replay_verified_trajectory_ids"]) for r in runs for e in r["exports"]),
        exploratory_baselines=checks,
        note="Baselines fitted on pilot train split only; pilot test results guide experiment design "
             "and are not final held-out estimates. Density lookup uses requested generation "
             "probability; final baseline must use observed initial state proportions.",
    )
    (root / "overview.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
