"""P3 tests: blinker, still life, Crystal Growth, multistate grids."""
import copy
import json
from pathlib import Path

import pytest

from app.analysis import (
    AnalysisError, Status, analyze, q1_state_after, q2_stable, q3_occurs, q4_count, q5_cycle,
)
from app.engine.runner import ExperimentConfig, run_simulation
from app.models.automaton import AutomatonDefinition

AUTOMATA = Path(__file__).resolve().parents[1] / "automata"
BUILTINS = ("game_of_life", "brians_brain", "forest_fire", "cyclic_automaton", "crystal_growth")


def builtin(name):
    data = json.loads((AUTOMATA / f"{name}.json").read_text(encoding="utf-8"))
    return AutomatonDefinition.model_validate(data["automaton"]), data["initial_state"]


def life(width, height):
    definition, _ = builtin("game_of_life")
    return definition.model_copy(update={"width": width, "height": height})


def grid_from(text, on="ALIVE", off="DEAD"):
    return [[on if c == "#" else off for c in line] for line in text.split()]


def history(definition, grid, steps):
    return run_simulation(grid, definition, ExperimentConfig(generations=steps, retain_history=True))["history"]


def oracle_cycle(definition, grid, steps=60):
    """Separate check: find the repeat by comparing the lists directly."""
    states = history(definition, grid, steps)
    for j in range(1, len(states)):
        for i in range(j):
            if states[i] == states[j]:
                return i, j - i
    return None


BLINKER_V = grid_from("..... ..#.. ..#.. ..#.. .....")
BLINKER_H = grid_from("..... ..... .###. ..... .....")
BLOCK = grid_from(".... .##. .##. ....")
BLOCK_5 = grid_from("..... .##.. .##.. ..... .....")


def rotation(*rules, states=("A", "B", "C"), size=(3, 2)):
    """Multistate automaton with unconditional transitions."""
    return AutomatonDefinition.model_validate({
        "name": "Multistate", "width": size[0], "height": size[1], "states": list(states),
        "rules": [{"from": a, "to": b, "conditions": []} for a, b in rules]})


# Blinker (period 2)

def test_blinker_cycle_and_never_stable():
    definition = life(5, 5)
    a = analyze(definition, BLINKER_V, 50)
    assert (a.status, a.generation, a.cycle_start, a.cycle_length) == (Status.FOUND, 0, 0, 2)
    assert a.stable_status is Status.PROVEN_NO and a.stable_generation is None
    assert a.steps_computed == 2 and not a.limit_reached
    q5 = q5_cycle(definition, BLINKER_V, 50)
    assert q5.status is Status.FOUND and q5.details == {"fixed_point": False}
    assert q2_stable(definition, BLINKER_V, 50).status is Status.PROVEN_NO


def test_blinker_state_after_n_uses_cycle_for_huge_n():
    definition = life(5, 5)
    assert q1_state_after(definition, BLINKER_V, 1).details["grid"] == BLINKER_H
    assert q1_state_after(definition, BLINKER_V, 2).details["grid"] == BLINKER_V
    huge = q1_state_after(definition, BLINKER_V, 10**9 + 1)
    assert huge.status is Status.FOUND and huge.details["via_cycle"]
    assert huge.details["grid"] == BLINKER_H and huge.steps_computed == 2


def test_blinker_target_found_and_proven_no():
    definition = life(5, 5)
    found = q3_occurs(definition, BLINKER_V, BLINKER_H, 50)
    assert (found.status, found.generation) == (Status.FOUND, 1)
    never = q3_occurs(definition, BLINKER_V, grid_from("..... .##.. .##.. ..... ....."), 50)
    assert never.status is Status.PROVEN_NO and never.generation is None


def test_blinker_count():
    definition = life(5, 5)
    q4 = q4_count(definition, BLINKER_V, 7, "ALIVE")
    assert q4.status is Status.FOUND and q4.details["count"] == 3
    assert q4.details["counts"] == {"DEAD": 22, "ALIVE": 3}


# Still life (block)

def test_still_life_is_stable_from_generation_zero():
    definition = life(4, 4)
    q2 = q2_stable(definition, BLOCK, 10)
    assert (q2.status, q2.generation, q2.steps_computed) == (Status.FOUND, 0, 1)
    q5 = q5_cycle(definition, BLOCK, 10)
    assert (q5.status, q5.cycle_start, q5.cycle_length) == (Status.FOUND, 0, 1)
    assert q5.details == {"fixed_point": True}
    assert q1_state_after(definition, BLOCK, 1000).details["grid"] == BLOCK
    assert q3_occurs(definition, BLOCK, BLOCK, 0).generation == 0


# Crystal Growth

def test_crystal_growth_stabilizes_at_generation_two():
    definition, grid = builtin("crystal_growth")
    q2 = q2_stable(definition, grid, 100)
    assert (q2.status, q2.generation) == (Status.FOUND, 2)
    q5 = q5_cycle(definition, grid, 100)
    assert (q5.cycle_start, q5.cycle_length) == (2, 1)
    assert q4_count(definition, grid, 0, "CRYSTAL").details["count"] == 1
    assert q4_count(definition, grid, 1, "CRYSTAL").details["count"] == 9
    late = q4_count(definition, grid, 500, "CRYSTAL")
    assert late.details["count"] == 25 and late.details["via_cycle"]
    full = [["CRYSTAL"] * 5 for _ in range(5)]
    assert q3_occurs(definition, grid, full, 100).generation == 2
    empty = [["EMPTY"] * 5 for _ in range(5)]
    assert q3_occurs(definition, grid, empty, 100).status is Status.PROVEN_NO


# Multistate

def test_multistate_rotation_period_three():
    definition = rotation(("A", "B"), ("B", "C"), ("C", "A"))
    grid = [["A", "B", "C"], ["C", "A", "B"]]
    q5 = q5_cycle(definition, grid, 10)
    assert (q5.status, q5.cycle_start, q5.cycle_length) == (Status.FOUND, 0, 3)
    assert q2_stable(definition, grid, 10).status is Status.PROVEN_NO
    assert q1_state_after(definition, grid, 4).details["grid"] == [["B", "C", "A"], ["A", "B", "C"]]
    assert q4_count(definition, [["A"] * 3] * 2, 3002, "C").details["count"] == 6


def test_multistate_transient_then_cycle():
    definition = rotation(("A", "B"), ("B", "C"), ("C", "B"))
    a = analyze(definition, [["A"] * 3] * 2, 10, target=[["C"] * 3] * 2)
    assert (a.cycle_start, a.cycle_length) == (1, 2)
    assert (a.subject, a.status, a.generation) == ("target", Status.FOUND, 2)
    assert q3_occurs(definition, [["A"] * 3] * 2, [["A"] * 3] * 2, 10).generation == 0
    unreachable = q3_occurs(definition, [["B"] * 3] * 2, [["A"] * 3] * 2, 10)
    assert unreachable.status is Status.PROVEN_NO


@pytest.mark.parametrize("name", ["brians_brain", "cyclic_automaton", "forest_fire"])
def test_multistate_builtins_match_brute_force(name):
    definition, grid = builtin(name)
    start, length = oracle_cycle(definition, grid)
    a = analyze(definition, grid, 60)
    assert (a.cycle_start, a.cycle_length) == (start, length)
    assert a.stable_status is (Status.FOUND if length == 1 else Status.PROVEN_NO)


# UNKNOWN at the search limit

def test_limit_gives_unknown_not_never():
    definition = life(5, 5)
    q5 = q5_cycle(definition, BLINKER_V, 1)
    assert q5.status is Status.UNKNOWN and q5.limit_reached and q5.steps_computed == 1
    assert q2_stable(definition, BLINKER_V, 1).status is Status.UNKNOWN
    assert q3_occurs(definition, BLINKER_V, BLOCK_5, 1).status is Status.UNKNOWN
    assert q5_cycle(definition, BLINKER_V, 2).status is Status.FOUND


def test_glider_exhausts_limit_and_q1_reports_unknown():
    definition = life(8, 8)
    glider = grid_from(".#...... ..#..... ###..... ........ ........ ........ ........ ........")
    assert q5_cycle(definition, glider, 8).status is Status.UNKNOWN
    q1 = q1_state_after(definition, glider, 20, max_steps=5)
    assert q1.status is Status.UNKNOWN and q1.limit_reached and "grid" not in q1.details
    assert q4_count(definition, glider, 20, "ALIVE", max_steps=5).status is Status.UNKNOWN
    assert q1_state_after(definition, glider, 4, max_steps=5).status is Status.FOUND


def test_generation_zero_edge_cases():
    definition = life(5, 5)
    assert q1_state_after(definition, BLINKER_V, 0).details["grid"] == BLINKER_V
    assert q3_occurs(definition, BLINKER_V, BLINKER_V, 0).generation == 0
    zero = q5_cycle(definition, BLINKER_V, 0)
    assert zero.status is Status.UNKNOWN and zero.steps_computed == 0


# Q1 matches the engine

@pytest.mark.parametrize("name", BUILTINS)
def test_q1_matches_run_simulation(name):
    definition, grid = builtin(name)
    states = history(definition, grid, 40)
    for n in (0, 1, 2, 3, 7, 13, 40):
        assert q1_state_after(definition, grid, n).details["grid"] == states[n]


def test_input_grids_are_not_modified():
    definition = life(5, 5)
    grid, target = copy.deepcopy(BLINKER_V), copy.deepcopy(BLINKER_H)
    analyze(definition, grid, 10, target)
    q1_state_after(definition, grid, 5)
    assert grid == BLINKER_V and target == BLINKER_H


def test_definition_as_dict_is_accepted():
    definition = life(5, 5).model_dump(by_alias=True)
    assert analyze(definition, BLINKER_V, 5).cycle_length == 2


# Invalid input

def test_invalid_inputs_raise_analysis_error():
    definition = life(5, 5)
    bad = copy.deepcopy(BLINKER_V)
    bad[0][0] = "ZOMBIE"
    with pytest.raises(AnalysisError) as error:
        analyze(definition, bad, 5)
    assert error.value.errors[0]["field"].startswith("initial_state")
    with pytest.raises(AnalysisError) as error:
        analyze(definition, BLINKER_V, 5, target=[["DEAD"] * 5] * 4)
    assert error.value.errors[0]["field"].startswith("target")
    for steps in (-1, 1.5, True):
        with pytest.raises(AnalysisError):
            analyze(definition, BLINKER_V, steps)
    with pytest.raises(AnalysisError):
        q4_count(definition, BLINKER_V, 1, "ZOMBIE")
    with pytest.raises(AnalysisError):
        q1_state_after(definition, BLINKER_V, -1)
