"""Final artifact/data verification and real selected-model import isolation."""
import csv
import hashlib
import json
import subprocess
import sys

import numpy as np

from app.datasets.archive import load_dataset
from app.datasets.generation import trajectory
from app.ml.preprocessing import preprocess_dataset
from app.representation.mapping import StateMap
from experiments.neural_networks.phase3_data import ROOT, REPORT, DATA_ROOT, RUN_ROOT, digest, historical_initials, symmetry_hash
from experiments.paths import recorded_path


def run():
    output = REPORT / "verification.json"
    if output.exists():
        raise FileExistsError(output)
    reference = json.loads((REPORT / "reference_artifacts.json").read_text())
    for path, expected in reference.items():
        if digest(recorded_path(path)) != expected:
            raise ValueError(f"historical artifact changed: {path}")
    records = json.loads((REPORT / "trajectories.json").read_text())
    old_exact, old_sym = historical_initials()
    exact, symmetric, seeds, replayed = set(), set(), set(), []
    checked = 0
    for cohort in ("development", "confirmatory"):
        manifest = json.loads((REPORT / f"{cohort}.json").read_text())
        for source in manifest["sources"]:
            dataset = load_dataset(DATA_ROOT / cohort / source["directory"])
            if (dataset.metadata.sha256 != source["archive_sha256"]
                    or dataset.metadata.automaton.model_dump(by_alias=True) != source["definition"]):
                raise ValueError("source changed")
            subsets = preprocess_dataset(dataset, [20])
            rows = [r for r in records if r["cohort"] == cohort and r["source"] == source["directory"]]
            if len(rows) != len(dataset.frames) or len({r["trajectory_id"] for r in rows}) != len(rows):
                raise ValueError("missing/duplicated trajectory records")
            for row in rows:
                tid = row["trajectory_id"]
                raw = hashlib.sha256(dataset.frames[tid, 0].tobytes()).hexdigest()
                sym = symmetry_hash(dataset.frames[tid, 0])
                seed = int(dataset.seeds[tid])
                subset = subsets[row["native_split"]]
                labels = subset.labels[subset.trajectory_ids == tid]
                if (labels.shape != (1,) or int(labels[0]) != row["label"] or seed != row["seed"]
                        or row["initial_sha256"] != raw or row["symmetry_sha256"] != sym
                        or raw in exact or raw in old_exact or sym in symmetric or sym in old_sym or seed in seeds):
                    raise ValueError(f"incorrect record or leakage: {row}")
                exact.add(raw)
                symmetric.add(sym)
                seeds.add(seed)
                checked += 1
            mapping = StateMap(dataset.metadata.automaton.states)
            for tid in (0, len(dataset.frames)-1):
                np.testing.assert_array_equal(dataset.frames[tid], trajectory(
                    dataset.metadata.automaton, mapping.decode(dataset.frames[tid, 0]), 21))
                replayed.append(f"{cohort}:{source['directory']}:{tid}")
    with (REPORT / "counts.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            selected = [r for r in records if r["cohort"] == row["cohort"] and r["automaton"] == row["automaton"]
                and r["density"] == float(row["density"]) and r["native_split"] == row["native_split"]]
            if (len(selected) != int(row["count"]) or sum(r["label"] for r in selected) != int(row["positive"])
                    or int(row["negative"]) != len(selected) - int(row["positive"])):
                raise ValueError("incorrect class counts")
    script = """
import importlib.abc,json,sys
class Block(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.startswith(('app.engine','app.datasets','app.ml.data','app.ml.preprocessing','app.ml.train')):
   raise AssertionError('offline import in inference: '+fullname)
sys.meta_path.insert(0,Block())
from app.ml.service import PredictionService
with open(sys.argv[2],encoding='utf-8') as file: source=json.load(file)
service=PredictionService(sys.argv[1])
result=service.predict(**source)
assert result['horizon']==20 and result['model_version']=='celllab.p2.nn.v3'
print(json.dumps(result))
"""
    process = subprocess.run([sys.executable, "-B", "-c", script,
        str(RUN_ROOT / "selected/model.pt"), str(ROOT / "experiments/neural_networks/results/nn_seed42/demo_input.json")],
        cwd=ROOT, capture_output=True, text=True, check=True)
    result = dict(verified_trajectory_labels_seeds_splits=checked, unique_numeric_initials=len(exact),
                  unique_d4_initials=len(symmetric), historical_artifacts_preserved=len(reference),
                  historical_grids_checked=len(old_exact), replayed_histories=replayed,
                  selected_checkpoint_inference_offline_imports_blocked=True,
                  selected_service_result=json.loads(process.stdout))
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    run()
