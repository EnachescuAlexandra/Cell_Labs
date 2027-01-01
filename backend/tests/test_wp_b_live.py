"""Real loopback HTTP smoke for the isolated B harness, with C validation mocked."""
import json
import socket
import threading
import time
from urllib.request import Request, urlopen

import uvicorn

from app.api.simulation_harness import app


def test_live_harness_engine_and_init_resume():
    listener = socket.socket()
    listener.bind(('127.0.0.1', 0))
    port = listener.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level='error', lifespan='off'))
    thread = threading.Thread(target=server.run, kwargs={'sockets': [listener]}, daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 10
        while not server.started and time.monotonic() < deadline:
            time.sleep(.02)
        assert server.started
        def call(path, body=None):
            data = json.dumps(body).encode() if body is not None else None
            request = Request(f'http://127.0.0.1:{port}/api/{path}', data=data,
                              headers={'Content-Type': 'application/json'})
            with urlopen(request, timeout=10) as response:
                return json.load(response)
        assert call('wp-b/harness')['semantic_validation'] == 'mock'
        assert len(call('v2/automata')) == 12
        for identifier in ('rule_30', 'sandpile', 'diffusion', 'langtons_ant', 'forest_fire_stochastic'):
            config = call('v2/automata/' + identifier)
            state = call('v2/simulations/init', config)
            request = {'automaton': config['automaton'], 'state': state, 'generations': 2, 'retain_history': True}
            batch = call('v2/simulations/run', request)
            first = call('v2/simulations/next', request)['final_state']
            second = call('v2/simulations/next', {**request, 'state': first})['final_state']
            assert second == batch['final_state']
            assert batch['history'][0] == state
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        listener.close()
        assert not thread.is_alive()
