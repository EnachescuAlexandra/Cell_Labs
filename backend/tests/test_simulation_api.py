from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.simulation import create_router
from test_engine_strategies import rule30


def client(validator=None):
    app = FastAPI()
    app.include_router(create_router(validator))
    return TestClient(app)


def test_legacy_router_contract():
    api = client()
    assert len(api.get('/api/automata').json()) == 5
    assert api.get('/api/automata/unknown').status_code == 404
    config = api.get('/api/automata/game_of_life').json()
    config['experiment'] = {'generations': 2, 'retain_history': True}
    response = api.post('/api/simulations/run', json=config)
    assert response.status_code == 200
    assert len(response.json()['history']) == 3
    assert response.json()['history'][0] == config['initial_state']
    assert len(api.post('/api/simulations/run-all').json()) == 4
    assert api.post('/api/configurations/validate', json={}).status_code == 422


def test_full_state_dependency_and_mock_replay():
    definition, state = rule30()
    request = {'automaton': definition.model_dump(by_alias=True), 'state': state.model_dump(),
               'generations': 2, 'retain_history': True}
    assert client().post('/api/v2/simulations/run', json=request).status_code == 503
    calls = []
    def mock_validator(definition, state):
        calls.append((definition.name, state.grid))
    response = client(mock_validator).post('/api/v2/simulations/run', json=request)
    assert response.status_code == 200
    assert len(calls) == 1
    assert response.json()['final_state']['grid'][0][8:13] == list('11001')
