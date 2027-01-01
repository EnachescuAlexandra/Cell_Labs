import json
from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.engine.dispatch import ExecutionState, run_state, step_state
from app.engine.simulator import next_generation
from app.models.automaton import AutomatonDefinition
from app.models.ir import IRDefinition, normalize_legacy

AUTOMATA = Path(__file__).resolve().parents[1] / "automata"


def rule30():
    fixture = json.loads((AUTOMATA / "ir" / "rule_30.json").read_text())
    return IRDefinition.model_validate(fixture["automaton"]), ExecutionState(grid=fixture["initial_state"])


@pytest.mark.parametrize("name", ["game_of_life", "brians_brain", "forest_fire", "cyclic_automaton", "crystal_growth"])
def test_legacy_oracle_and_round_trip(name):
    data = json.loads((AUTOMATA / f"{name}.json").read_text())
    legacy = AutomatonDefinition.model_validate(data["automaton"])
    original = legacy.model_dump(by_alias=True)
    definition = normalize_legacy(legacy)
    state = ExecutionState(grid=data["initial_state"])
    expected = deepcopy(state.grid)
    for _ in range(5):
        expected = next_generation(expected, legacy)
        state = step_state(state, definition)
        assert state.grid == expected
    assert legacy.model_dump(by_alias=True) == original
    assert AutomatonDefinition.model_validate(original) == legacy


@pytest.mark.parametrize("n", range(8))
def test_rule30_all_triplets(n):
    definition, _ = rule30()
    definition = definition.model_copy(update={"width": 3})
    state = ExecutionState(grid=[list(f"{n:03b}")])
    assert step_state(state, definition).grid[0][1] == str((30 >> n) & 1)


def test_rule30_trace_history_and_immutability():
    definition, state = rule30()
    original = state.model_dump()
    result = run_state(state, definition, 2, True)
    assert result["history"][1].grid[0][9:12] == list("111")
    assert result["final_state"].grid[0][8:13] == list("11001")
    assert state.model_dump() == original
    assert result["history"][0] == state
    assert result["history"][-1] == result["final_state"]
    result["history"][-1].grid[0][0] = "1"
    assert result["final_state"].grid[0][0] == "0"


def test_seed_zero_resume_and_batch():
    definition, state = rule30()
    data = definition.model_dump(by_alias=True)
    data.update(rng={"seed": 0}, update_policy="async_random")
    data["rules"][0]["probability"] = .5
    definition = IRDefinition.model_validate(data)
    batch = run_state(state, definition, 5)["final_state"]
    for _ in range(5):
        state = ExecutionState.model_validate_json(step_state(state, definition).model_dump_json())
    assert state == batch


@pytest.mark.parametrize("update", [{"height": 2}, {"rng": None, "update_policy": "async_random"}, {"ir_version": 2}])
def test_invalid_definition(update):
    definition, _ = rule30()
    with pytest.raises(ValidationError):
        IRDefinition.model_validate({**definition.model_dump(by_alias=True), **update})


def test_invalid_state_and_step_limit():
    definition, state = rule30()
    with pytest.raises(ValueError):
        step_state(ExecutionState(grid=[["bad"]]), definition)
    with pytest.raises(ValueError):
        run_state(state, definition, True)


@pytest.mark.parametrize("name", ["sir_deterministic", "forest_fire_stochastic", "voter"])
def test_declarative_fixtures(name):
    fixture = json.loads((AUTOMATA / 'ir' / f'{name}.json').read_text())
    definition = IRDefinition.model_validate(fixture['automaton'])
    state = ExecutionState(grid=fixture['initial_state'])
    first = run_state(state, definition, 4, True)
    assert first == run_state(state, definition, 4, True)
    resumed = run_state(first['history'][2], definition, 2)['final_state']
    assert resumed == first['final_state']


def test_sir_independent_expected():
    fixture = json.loads((AUTOMATA / 'ir' / 'sir_deterministic.json').read_text())
    definition = IRDefinition.model_validate(fixture['automaton'])
    state = ExecutionState(grid=fixture['initial_state'])
    assert step_state(state, definition).grid == [['I', 'R', 'I'], ['I', 'I', 'R']]


def test_voter_tie_and_strict_majority():
    fixture = json.loads((AUTOMATA / 'ir' / 'voter.json').read_text())
    definition = IRDefinition.model_validate(fixture['automaton'])
    state = ExecutionState(grid=fixture['initial_state'])
    # Top-middle has three A neighbors and two B neighbors.
    assert step_state(state, definition).grid == [['A', 'A', 'B'], ['A', 'B', 'B']]


@pytest.mark.parametrize('boundary', ['fixed', 'toroidal'])
@pytest.mark.parametrize('width', [1, 2, 7])
def test_rule30_edges_against_independent_boolean_oracle(boundary, width):
    definition, _ = rule30()
    definition = definition.model_copy(update={'width': width, 'boundary': boundary})
    row = ['1'] + ['0'] * (width - 1)
    state = ExecutionState(grid=[row])
    for _ in range(5):
        def bit(index):
            if boundary == 'toroidal':
                return int(row[index % width])
            return int(row[index]) if 0 <= index < width else 0
        expected = [str(bit(c - 1) ^ (bit(c) | bit(c + 1))) for c in range(width)]
        state = step_state(state, definition)
        assert state.grid == [expected]
        row = expected


def test_conflicting_priorities_and_empty_neighborhood_quantifier():
    definition = IRDefinition.model_validate({'name': 'Conflict', 'width': 1, 'height': 1,
        'states': ['0', '1'], 'rules': [
            {'when': {'kind': 'quantifier', 'mode': 'all', 'state': '1'},
             'do': [{'kind': 'set_state', 'to': '1'}]},
            {'do': [{'kind': 'set_state', 'to': '0'}]}]})
    state = ExecutionState(grid=[['0']])
    with pytest.raises(ValueError, match='Conflicting'):
        step_state(state, definition)
    definition.rules[0].priority = 1
    assert step_state(state, definition).grid == [['1']]
