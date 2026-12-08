"""Regression tests: the P4 laboratory is embedded in the existing FastAPI server.

The original simulation/ML/questions routes are not replaced or rewritten.
"""

from fastapi.testclient import TestClient

from app.api.main import create_app


def test_original_routes_are_unchanged_after_mount(tmp_path):
    with TestClient(create_app(tmp_path)) as client:
        assert client.get('/api/health').json() == {'status': 'ok'}
        assert client.get('/api/automata/game_of_life').status_code == 200
        assert client.get('/api/questions/q1').status_code == 405  # POST route unchanged


def test_compression_subapp_works_on_the_existing_port(tmp_path):
    with TestClient(create_app(tmp_path)) as client:
        health = client.get('/api/compression/api/health')
        assert health.status_code == 200
        assert {'rle', 'delta', 'delta_ref', 'huffman', 'lz77'}.issubset(health.json()['codecs'])
        result = client.post('/api/compression/api/compare', json={
            'case': 'blinker', 'repeats': 1, 'keyframe_interval': 2,
        })
        assert result.status_code == 200
        data = result.json()
        assert data['example']['frames'] == 5
        assert len(data['results']) == 7
        assert all(item['round_trip'] for item in data['results'])
        assert len(data['p1_representations']) == 3


def test_compression_download_and_import_round_trip(tmp_path):
    with TestClient(create_app(tmp_path)) as client:
        export = client.get('/api/compression/api/download/blinker/delta_ref')
        assert export.status_code == 200
        assert export.content
        imported = client.post('/api/compression/api/import', content=export.content,
                               headers={'Content-Type': 'application/octet-stream'})
        assert imported.status_code == 200
        data = imported.json()
        assert data['verified'] is True
        assert data['frames'] == 5
        assert data['codec'] == 'delta_ref'
        assert data['first'] == data['last']


def test_active_simulation_compression_uses_original_runner(tmp_path):
    with TestClient(create_app(tmp_path)) as client:
        config = client.get('/api/automata/game_of_life').json()
        response = client.post('/api/compression/api/compare-record', json={
            'record': config, 'generations': 2, 'codec': 'rle', 'keyframe_interval': 2,
        })
        assert response.status_code == 200, response.text
        data = response.json()
        assert data['verified'] is True
        assert data['example']['frames'] == 3
        assert all(row['round_trip'] for row in data['results'])
