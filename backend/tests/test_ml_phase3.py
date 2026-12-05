"""Phase 3 controls, compatibility, leakage checks and inference isolation."""
import copy
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest
import torch

from app.datasets.archive import export_dataset, load_dataset
from app.datasets.config import read_definition
from app.ml.architectures import build_model
from app.ml.data import Examples, load_examples
from app.ml.metrics import binary_metrics
from app.ml.predict import Predictor
from app.ml.selection import choose_architecture, choose_threshold
from app.ml.service import PredictionService
from app.ml.train import model_metadata, train_experiment
from experiments.neural_networks.phase3_data import symmetry_hash, run_paths

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def definitions():
    result = {}
    for name, config in (("life", "game_of_life"), ("brain", "brians_brain")):
        original = read_definition(ROOT / "automata" / f"{config}.json")
        result[name] = type(original).model_validate({**original.model_dump(), "height": 20, "width": 20}).model_dump(by_alias=True)
    return result


def metadata_for(definitions, architecture="hybrid", threshold=.4):
    metadata = model_metadata(definitions, ["fixture"])
    metadata.update(version="celllab.p2.nn.v3", architecture=architecture, threshold=threshold,
                    normalization={"mean": [.9, .06, .04], "scale": [.02, .02, .02]},
                    parameter_count=sum(p.numel() for p in build_model(architecture).parameters()))
    return metadata


@pytest.mark.parametrize("name,count", [("original", 56545), ("compact", 10401), ("hybrid", 10497), ("mlp", 39041)])
def test_architecture_shapes_and_backward(name, count):
    model = build_model(name)
    logits = model(torch.zeros((2, 3, 20, 20)), torch.eye(2))
    assert logits.shape == (2,)
    assert sum(p.numel() for p in model.parameters()) == count
    logits.sum().backward()
    assert all(p.grad is not None for p in model.parameters())
    with pytest.raises(ValueError):
        model(torch.zeros((2, 3, 19, 20)), torch.eye(2))


def test_macro_metrics_and_threshold():
    row = binary_metrics([0, 0, 1, 1], [.1, .9, .8, .2])
    assert row["macro_f1"] == row["balanced_accuracy"] == row["positive_prediction_rate"] == .5
    positive = binary_metrics([0, 0, 1, 1], [.6] * 4)
    assert positive["macro_f1"] == pytest.approx(1/3)
    assert positive["balanced_accuracy"] == .5
    assert binary_metrics([1], [.45], .4)["accuracy"] == 1
    with pytest.raises(ValueError):
        binary_metrics([1], [float("nan")])


def test_threshold_and_architecture_tie_policy():
    result = choose_threshold(np.array([0, 1]), [np.array([.1, .9])] * 3, [.4, .5, .6])
    assert result["threshold"] == .5
    assert choose_architecture({"large": {"mean_macro_f1": .7, "parameter_count": 20},
                                "small": {"mean_macro_f1": .7, "parameter_count": 10}}) == "small"


def test_square_symmetry_leakage_key():
    grid = np.zeros((20, 20), dtype=np.uint8)
    grid[1, 4], grid[2, 5], grid[5, 6] = 1, 1, 2
    assert symmetry_hash(grid) == symmetry_hash(np.rot90(grid)) == symmetry_hash(np.fliplr(grid))
    changed = grid.copy()
    changed[9, 9] = 1
    assert symmetry_hash(changed) != symmetry_hash(grid)


def test_reproduction_paths_preserve_existing_experiment():
    report, data, runs = run_paths("phase3-reproduction")
    assert report.name == data.name == runs.name == "phase3-reproduction"
    assert report != run_paths("phase3")[0]
    with pytest.raises(ValueError):
        run_paths("../phase3")


def test_expanded_archive_adapter_and_original_splits(tmp_path, definitions):
    from app.models.automaton import AutomatonDefinition
    sources = []
    for i, (name, definition) in enumerate(definitions.items()):
        path = tmp_path / name
        export_dataset(path, AutomatonDefinition.model_validate(definition), 6, 21, 100+i)
        dataset = load_dataset(path)
        sources.append(dict(directory=name, automaton=name, density=.1, definition=definition,
                            archive_sha256=dataset.metadata.sha256))
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(dict(target="fixed_point_exists_t_0_through_N_inclusive_v1", horizon=20,
                                        shape=[20, 20], sources=sources)))
    examples, _, _ = load_examples(tmp_path, manifest)
    seen = set()
    for split, rows in examples.items():
        assert seen.isdisjoint(rows.keys)
        seen.update(rows.keys)
        for key, label in zip(rows.keys, rows.labels):
            name, tid = key.split(":")
            dataset = load_dataset(tmp_path / name)
            assert int(tid) in dataset.splits[split]
            h = dataset.frames[int(tid)]
            assert label == int(np.any(np.all(h[:-1] == h[1:], axis=(1, 2))))
    assert len(seen) == 12
    source = json.loads(manifest.read_text())
    source["role"] = "confirmatory_only"
    manifest.write_text(json.dumps(source))
    with pytest.raises(ValueError, match="confirmatory-only"):
        load_examples(tmp_path, manifest)
    confirmed, _, _ = load_examples(tmp_path, manifest, allow_confirmatory=True)
    assert sum(len(v.labels) for v in confirmed.values()) == 12
    source.pop("role")
    source["sources"][0]["archive_sha256"] = "0" * 64
    manifest.write_text(json.dumps(source))
    with pytest.raises(ValueError, match="changed"):
        load_examples(tmp_path, manifest)


def test_regularized_training_reproducibility(tmp_path, definitions):
    grids = np.zeros((8, 20, 20), dtype=np.uint8)
    grids[1::2, 4:8, 4:8] = 1
    examples = Examples(grids, np.array([0, 1] * 4, dtype=np.uint8), np.array([0]*4+[1]*4),
                        np.array([.05, .1]*4), [str(i) for i in range(8)])
    metadata = metadata_for(definitions, "compact", .5)
    results = [train_experiment(examples, examples, metadata, tmp_path / name, epochs=2, seed=123,
        threads=1, batch_size=4, optimizer_name="AdamW", weight_decay=.001) for name in ("a", "b")]
    assert results[0]["history"] == results[1]["history"]
    assert Predictor(tmp_path / "a/model.pt").metadata["version"] == "celllab.p2.nn.v3"


def test_service_checkpoint_thresholds_and_rejections(tmp_path, definitions):
    metadata = metadata_for(definitions)
    model = build_model("hybrid", metadata["normalization"])
    for p in model.parameters():
        p.data.zero_()
    path = tmp_path / "model.pt"
    torch.save(dict(metadata=metadata, state_dict=model.state_dict()), path)
    service = PredictionService(path)
    grid = np.zeros((20, 20), dtype=np.uint8)
    result = service.predict(grid, "life", definitions["life"])
    assert result["label"] == 1 and result["probability"] == .5 and result["threshold"] == .4
    assert service.capabilities()["horizon"] == 20
    assert service.compatibility(grid, "life", definitions["life"], 10)["compatible"] is False
    assert service.compatibility(grid[:19], "life", definitions["life"])["compatible"] is False
    changed = copy.deepcopy(definitions["life"])
    changed["states"].reverse()
    assert service.compatibility(grid, "life", changed)["compatible"] is False
    with pytest.raises(ValueError, match="horizon"):
        service.predict(grid, "life", definitions["life"], 21)


def test_all_models_load_without_offline_imports(tmp_path, definitions):
    for name in ("original", "compact", "hybrid", "mlp"):
        metadata = metadata_for(definitions, name)
        torch.save(dict(metadata=metadata, state_dict=build_model(name, metadata["normalization"]).state_dict()), tmp_path / f"{name}.pt")
    script = """
import importlib.abc, sys
from pathlib import Path
class Block(importlib.abc.MetaPathFinder):
 def find_spec(self, fullname, path=None, target=None):
  if fullname.startswith(('app.engine','app.datasets','app.ml.data','app.ml.preprocessing','app.ml.train')):
   raise AssertionError('offline import: '+fullname)
sys.meta_path.insert(0,Block())
from app.ml.service import PredictionService
for path in Path(sys.argv[1]).glob('*.pt'):
 service=PredictionService(path)
 result=service.predict([[0]*20 for _ in range(20)], 'life',service.predictor.metadata['definitions']['life'])
 assert result['horizon']==20
print('all four inference paths independent')
"""
    result = subprocess.run([sys.executable, "-B", "-c", script, str(tmp_path)], cwd=ROOT,
                            text=True, capture_output=True, check=True)
    assert "all four" in result.stdout
