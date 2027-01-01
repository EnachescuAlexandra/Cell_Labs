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
    fixture = json.loads((AUTOMATA / "rule_30.json").read_text())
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
