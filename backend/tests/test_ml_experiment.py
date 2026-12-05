"""Meaningful P2 encoding, reproducibility, compatibility and isolation checks."""
import copy
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest
import torch

from app.datasets.config import read_definition
from app.ml.baselines import baseline_probabilities, fit_baselines
from app.ml.data import Examples
from app.ml.encoding import encode_initials
from app.ml.metrics import binary_metrics
from app.ml.model import SmallCNN
from app.ml.predict import Predictor
from app.ml.train import model_metadata, train_experiment

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def definitions():
    result = {}
    for name, config in (("life", "game_of_life"), ("brain", "brians_brain")):
        original = read_definition(ROOT / "automata" / f"{config}.json")
        definition = type(original).model_validate({**original.model_dump(), "height": 20, "width": 20})
        result[name] = definition.model_dump(by_alias=True)
    return result


@pytest.fixture
def examples():
    grids = np.zeros((8, 20, 20), dtype=np.uint8)
    grids[1::2, 8:12, 8:12] = 1
    return Examples(grids, np.array([0, 1] * 4, dtype=np.uint8),
                    np.array([0] * 4 + [1] * 4), np.array([.05, .1] * 4),
                    [f"synthetic:{i}" for i in range(8)])


@pytest.fixture
def checkpoint(tmp_path, definitions):
    path = tmp_path / "model.pt"
    torch.manual_seed(7)
    torch.save(dict(metadata=model_metadata(definitions, ["fixture"]), state_dict=SmallCNN().state_dict()), path)
    return path


def test_encoding_uses_three_channels_and_declared_state_ids():
    grids = np.zeros((2, 20, 20), dtype=np.uint8)
    grids[0, 3, 4], grids[1, 3, 4] = 1, 2
    x, identities = encode_initials(grids, np.array([0, 1]))
    assert x.shape == (2, 3, 20, 20)
    assert x.dtype == torch.float32
    assert torch.all(x.sum(dim=1) == 1)
    assert x[0, 1, 3, 4] == 1 and x[1, 2, 3, 4] == 1
    assert not x[0, 2].any()
    assert identities.tolist() == [[1, 0], [0, 1]]


@pytest.mark.parametrize("grid,identity", [(np.full((1, 20, 20), 2), 0),
                                          (np.zeros((1, 19, 20), dtype=int), 0),
                                          (np.zeros((1, 20, 20)), 0),
                                          (np.zeros((1, 20, 20), dtype=int), 2)])
def test_invalid_encoding(grid, identity):
    with pytest.raises(ValueError):
        encode_initials(grid, np.array([identity]))


def test_model_dimensions_parameter_count_and_backward():
    model = SmallCNN()
    logits = model(torch.zeros((4, 3, 20, 20)), torch.eye(2).repeat(2, 1))
    assert logits.shape == (4,)
    assert sum(p.numel() for p in model.parameters()) == 56545
    torch.nn.functional.binary_cross_entropy_with_logits(logits, torch.ones(4)).backward()
    assert model.features[0].weight.grad is not None


def test_training_reproducibility_and_validation_selection(tmp_path, definitions, examples):
    metadata = model_metadata(definitions, ["synthetic"])
    results = []
    for name in ("a", "b"):
        results.append(train_experiment(examples, examples, metadata, tmp_path / name,
                                       epochs=3, patience=2, seed=7, threads=1, batch_size=4))
    assert results[0]["history"] == results[1]["history"]
    losses = [r["validation_loss"] for r in results[0]["history"]]
    assert results[0]["best_validation_loss"] == min(losses)
    payload = torch.load(tmp_path / "a/model.pt", weights_only=True)
    assert payload["best_epoch"] == results[0]["best_epoch"]
    assert payload["metadata"]["horizon"] == 20
    prediction = Predictor(tmp_path / "a/model.pt").predict(examples.grids[0], "life", definitions["life"])
    assert 0 <= prediction["probability"] <= 1


def test_checkpoint_roundtrip_and_rule_compatibility(checkpoint, definitions):
    first, second = Predictor(checkpoint), Predictor(checkpoint)
    grid = np.zeros((20, 20), dtype=np.uint8)
    assert first.predict(grid, "life", definitions["life"]) == second.predict(grid, "life", definitions["life"])
    changed = copy.deepcopy(definitions["life"])
    changed["rules"][0]["conditions"][0]["value"] = 2
    with pytest.raises(ValueError, match="differ"):
        first.predict(grid, "life", changed)
    with pytest.raises(ValueError):
        first.predict(grid, "unknown", definitions["life"])
    with pytest.raises(ValueError, match="boolean"):
        first.predict([[False] * 20 for _ in range(20)], "life", definitions["life"])


def test_reject_incompatible_checkpoint_metadata(checkpoint):
    payload = torch.load(checkpoint, weights_only=True)
    payload["metadata"]["state_maps"]["life"] = {"ALIVE": 0, "DEAD": 1}
    torch.save(payload, checkpoint)
    with pytest.raises(ValueError, match="mapping"):
        Predictor(checkpoint)


def test_inference_cannot_import_engine_or_offline_modules(checkpoint, definitions, tmp_path):
    source = tmp_path / "input.json"
    source.write_text(json.dumps(dict(grid=[[0] * 20 for _ in range(20)], automaton="life",
                                     definition=definitions["life"])), encoding="utf-8")
    script = """
import importlib.abc, json, sys
class BlockOffline(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.startswith(('app.engine', 'app.datasets', 'app.ml.data', 'app.ml.preprocessing')):
            raise AssertionError('offline import during inference: ' + fullname)
sys.meta_path.insert(0, BlockOffline())
from app.ml.predict import Predictor
with open(sys.argv[2], encoding='utf-8') as file:
    source = json.load(file)
print(json.dumps(Predictor(sys.argv[1]).predict(**source)))
"""
    result = subprocess.run([sys.executable, "-B", "-c", script, str(checkpoint), str(source)],
                            cwd=ROOT, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)["horizon"] == 20


def test_metrics_include_zero_division_and_confusion_order():
    metrics = binary_metrics([0, 0, 1, 1], [.1, .9, .8, .2])
    assert metrics["confusion_matrix"] == [[1, 1], [1, 1]]
    assert metrics["accuracy"] == metrics["precision"] == metrics["recall"] == metrics["f1"] == .5
    assert binary_metrics([0, 1], [.1, .2])["precision"] == 0


def test_baselines_fit_training_labels_only(examples):
    fitted = fit_baselines(examples)
    before = json.dumps(fitted, sort_keys=True)
    # Prediction must not read evaluation labels or requested generation densities.
    changed = copy.deepcopy(examples)
    changed.labels[:] = 1 - changed.labels
    changed.densities[:] = .99
    first = baseline_probabilities(fitted, examples)
    second = baseline_probabilities(fitted, changed)
    for name in first:
        np.testing.assert_array_equal(first[name], second[name])
    assert json.dumps(fitted, sort_keys=True) == before
