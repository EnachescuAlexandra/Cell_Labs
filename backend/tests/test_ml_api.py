"""Optional GUI adapter, exact semantics, cache, artifact integrity and isolation."""
import copy
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.api.ml import MLRuntime
from app.ml.presentation import BACKEND, model_description
from app.ml.verification import verify_initial_grid
from app.models.automaton import AutomatonDefinition


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path))


def body(name='life'):
    return dict(automaton=name, grid=np.zeros((20, 20), dtype=int).tolist())


def test_capabilities_and_real_saved_results(client):
    caps = client.get('/api/ml/capabilities').json()
    assert caps['model_available']
    assert caps['architecture'] == 'hybrid'
    assert caps['parameter_count'] == 10497
    assert caps['threshold'] == .6 and caps['calibrated'] is False
    assert caps['horizon'] == 20 and caps['grid_dimensions'] == [20, 20]
    results = client.get('/api/ml/results').json()
    assert results['phase3']['data']['count'] == 5400
    metrics = results['phase3']['cohorts']['confirmatory']['models']['hybrid']['individual'][0]['metrics']['overall']
    assert metrics['accuracy'] == .695
    assert metrics['confusion_matrix'] == [[170, 58], [125, 247]]
    assert results['phase2']['test_count'] == 180
    assert client.get('/api/ml/results/curves').headers['content-type'] == 'image/png'


@pytest.mark.parametrize('name', ['life', 'brain'])
def test_predict_uses_cached_service_and_never_verifies(client, monkeypatch, name):
    def forbidden(*args, **kwargs):
        raise AssertionError('Prediction must not simulate')
    monkeypatch.setattr('app.ml.verification.run_simulation', forbidden)
    model = client.app.state.ml_runtime
    original = model._load_service
    calls = []
    def counted():
        calls.append(1)
        return original()
    monkeypatch.setattr(model, '_load_service', counted)
    for _ in range(2):
        response = client.post('/api/ml/predict', json=body(name))
        assert response.status_code == 200
        result = response.json()
        assert 0 <= result['probability'] <= 1
        assert result['threshold'] == .6 and result['compatible']
        assert result['automaton'] == name and result['horizon'] == 20
    assert len(calls) == 1


@pytest.mark.parametrize('patch', [dict(automaton='crystal'), dict(horizon=19), dict(grid=[[0]]),
    dict(grid=[[3]*20]*20), dict(grid=[[-1]*20]*20), dict(grid=[[True]*20]*20),
    dict(grid=[[0.0]*20]*20), dict(grid=[[2]*20]*20)])
def test_invalid_input_rejected(client, patch):
    for route in ('predict', 'verify', 'compatibility'):
        assert client.post('/api/ml/'+route, json={**body(), **patch}).status_code == 422


def test_rule_definition_cannot_be_substituted(client):
    request = body()
    request['definition'] = copy.deepcopy(model_description()['definitions']['life'])
    request['definition']['rules'] = []
    response = client.post('/api/ml/predict', json=request)
    assert response.status_code == 422 and 'Incompatible' in response.text


@pytest.mark.parametrize('failure', ['missing', 'dependency', 'checksum'])
def test_optional_model_failure_preserves_simulator_and_verification(client, monkeypatch, tmp_path, failure):
    model = client.app.state.ml_runtime
    if failure == 'missing':
        model.checkpoint = tmp_path / 'absent.pt'
    elif failure == 'checksum':
        model.checkpoint = tmp_path / 'wrong.pt'
        model.checkpoint.write_bytes(b'wrong checkpoint')
    else:
        def absent():
            raise ImportError('torch')
        monkeypatch.setattr(model, '_load_service', absent)
    assert not client.get('/api/ml/capabilities').json()['model_available']
    assert client.post('/api/ml/predict', json=body()).status_code == 503
    verified = client.post('/api/ml/verify', json=body()).json()
    assert verified['label'] == 1 and verified['first_fixed_generation'] == 0
    assert client.get('/api/health').status_code == 200
    config = client.get('/api/automata/game_of_life').json()
    assert client.post('/api/simulations/next', json=config).status_code == 200


def test_exact_verification_distinguishes_block_blinker_and_empty(client):
    request = body()
    request['grid'][8][8:10] = [1, 1]
    request['grid'][9][8:10] = [1, 1]
    result = client.post('/api/ml/verify', json=request).json()
    assert result['first_fixed_generation'] == 0 and result['stable_grid'] == request['grid']
    request = body()
    request['grid'][9][8:11] = [1, 1, 1]
    result = client.post('/api/ml/verify', json=request).json()
    assert result['label'] == 0 and result['simulated_through'] == 21
    assert result['stable_grid'] is None and 'Later stabilization' in result['message']


@pytest.mark.parametrize('fixed_at,expected', [(20, 1), (21, 0)])
def test_verification_inclusive_horizon_requires_G21(monkeypatch, fixed_at, expected):
    definition = AutomatonDefinition.model_validate(model_description()['definitions']['life'])
    frames = []
    for t in range(22):
        grid = np.zeros((20, 20), dtype=np.uint8)
        grid.flat[:min(t, fixed_at)] = 1
        frames.append(grid)
    def runner(initial, definition, config):
        assert config.generations == 21 and config.retain_history
        return dict(history=[np.where(g, 'ALIVE', 'DEAD').tolist() for g in frames])
    monkeypatch.setattr('app.ml.verification.run_simulation', runner)
    result = verify_initial_grid(frames[0], definition)
    assert result['label'] == expected
    assert result['first_fixed_generation'] == (20 if expected else None)


def test_seeded_generation_and_curated_examples(client):
    source = dict(automaton='brain', seed=2026, activity=.1)
    a = client.post('/api/ml/initial', json=source)
    assert a.status_code == 200 and a.json() == client.post('/api/ml/initial', json=source).json()
    assert set(np.asarray(a.json()['grid']).flat) <= {0, 1, 2}
    examples = client.get('/api/ml/examples').json()['examples']
    assert len(examples) == 6 and {x['automaton'] for x in examples} == {'life', 'brain'}
    for example in examples:
        assert 'probability' not in example


def test_router_prediction_in_fresh_process_imports_no_simulator():
    script = '''
import sys
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.ml import router, MLRuntime
app=FastAPI();app.include_router(router);app.state.ml_runtime=MLRuntime()
result=TestClient(app).post('/api/ml/predict',json={'automaton':'brain','grid':[[0]*20]*20})
assert result.status_code==200,result.text
assert not any(k.startswith('app.engine') for k in sys.modules)
'''
    subprocess.run([sys.executable, '-c', script], cwd=BACKEND, check=True, capture_output=True, text=True)


def test_base_app_import_and_simulator_without_torch():
    script = '''
import sys
from importlib.abc import MetaPathFinder
class Block(MetaPathFinder):
 def find_spec(self,fullname,path,target=None):
  if fullname=='torch' or fullname.startswith('torch.'): raise ImportError('blocked optional dependency')
sys.meta_path.insert(0,Block())
from app.api.main import create_app
from fastapi.testclient import TestClient
c=TestClient(create_app())
assert c.get('/api/health').status_code==200
assert not c.get('/api/ml/capabilities').json()['model_available']
assert c.post('/api/ml/verify',json={'automaton':'life','grid':[[0]*20]*20}).status_code==200
'''
    subprocess.run([sys.executable, '-c', script], cwd=BACKEND, check=True, capture_output=True, text=True)
