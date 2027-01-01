"""Independent numeric/agent oracles and executable-state boundary checks."""
import json
import random
from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.engine.dispatch import ExecutionState, initial_state, run_state, step_state
from app.models.ir import IRDefinition

FIXTURES = Path(__file__).resolve().parents[1] / 'automata' / 'ir'


def load(name):
    data = json.loads((FIXTURES / f'{name}.json').read_text())
    definition = IRDefinition.model_validate(data['automaton'])
    return definition, initial_state(data['initial_state'], definition)


def test_sandpile_center_corner_cascade_and_input():
    definition, _ = load('sandpile')
    for location, expected_mass in [((2, 2), 4), ((0, 0), 2)]:
        grid = [[0] * 5 for _ in range(5)]
        r, c = location
        grid[r][c] = 4
        state = ExecutionState(grid=grid)
        original = deepcopy(grid)
        result = step_state(state, definition)
        expected = [[0] * 5 for _ in range(5)]
        for nr, nc in [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]:
            if 0 <= nr < 5 and 0 <= nc < 5:
                expected[nr][nc] = 1
        assert result.grid == expected
        assert sum(map(sum, result.grid)) == expected_mass
        assert state.grid == original
    definition, state = load('sandpile')
    actual = step_state(state, definition).grid
    # Independent serial toppling oracle, contrasting the synchronous rounds.
    expected = deepcopy(state.grid)
    while any(v >= 4 for row in expected for v in row):
        for r in range(5):
            for c in range(5):
                if expected[r][c] >= 4:
                    expected[r][c] -= 4
                    for nr, nc in [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]:
                        if 0 <= nr < 5 and 0 <= nc < 5:
                            expected[nr][nc] += 1
    assert actual == expected


def test_torus_does_not_claim_unchanged_unstable_grid_is_stable():
    definition, state = load('sandpile')
    definition = definition.model_copy(update={'width': 1, 'height': 1, 'boundary': 'toroidal', 'max_iterations': 3})
    with pytest.raises(ValueError, match='limit reached'):
        step_state(ExecutionState(grid=[[4]]), definition)
    definition, state = load('sandpile')
    with pytest.raises(ValueError, match='limit reached'):
        step_state(state, definition.model_copy(update={'max_iterations': 1}))


def test_diffusion_uniform_impulse_mass_and_clamp():
    definition, _ = load('diffusion')
    uniform = ExecutionState(grid=[[2.0] * 5 for _ in range(5)])
    assert step_state(uniform, definition).grid == uniform.grid
    definition, impulse = load('diffusion')
    result = step_state(impulse, definition)
    assert result.grid[2][2] == .75
    assert result.grid[2][1] == .0625
    torus = definition.model_copy(update={'boundary': 'toroidal'})
    for frame in run_state(impulse, torus, 10, True)['history']:
        assert sum(map(sum, frame.grid)) == pytest.approx(1.0, abs=1e-12)
    definition.numeric_domain.maximum = .5
    definition.numeric_domain.clamp = True
    # Initial values must already satisfy the domain.
    with pytest.raises(ValueError, match='outside domain'):
        step_state(impulse, definition)
    definition.rules[0].actions[0].op = 'add'
    definition.rules[0].actions[0].value = 1
    assert step_state(ExecutionState(grid=[[0.] * 5 for _ in range(5)]), definition).grid == [[.5] * 5 for _ in range(5)]


@pytest.mark.parametrize('policy', ['synchronous', 'async_scan', 'async_random'])
def test_ant_ten_step_independent_trace_and_replay(policy):
    definition, state = load('langtons_ant')
    definition.update_policy = policy
    from app.models.ir import RNGConfig
    definition.rng = RNGConfig(seed=0)
    original = state.model_dump()
    grid = deepcopy(state.grid)
    r, c, direction = 5, 5, 0
    offsets = [(-1, 0), (0, 1), (1, 0), (0, -1)]
    for _ in range(12):
        white = grid[r][c] == 'WHITE'
        direction = (direction + (1 if white else -1)) % 4
        grid[r][c] = 'BLACK' if white else 'WHITE'
        dr, dc = offsets[direction]
        r, c = (r + dr) % 11, (c + dc) % 11
        state = ExecutionState.model_validate_json(step_state(state, definition).model_dump_json())
        assert state.grid == grid
        assert (state.agents[0].row, state.agents[0].col, state.agents[0].direction) == (r, c, 'NESW'[direction])
    assert state == run_state(ExecutionState.model_validate(original), definition, 12)['final_state']


@pytest.mark.parametrize('conflict', ['forbid', 'priority', 'random'])
def test_agent_conflicts_and_conservative_swaps(conflict):
    data = {'name': 'Movement', 'width': 3, 'height': 1, 'states': ['W', 'B'], 'rng': {'seed': 0},
        'move_conflict': conflict, 'rules': [{'agent_kind': 'ant', 'do': [{'kind': 'move'}]}],
        'agents': [{'id': 'a', 'kind': 'ant', 'row': 0, 'col': 0, 'direction': 'E'},
                   {'id': 'b', 'kind': 'ant', 'row': 0, 'col': 2, 'direction': 'W'}]}
    definition = IRDefinition.model_validate(data)
    state = initial_state([['W'] * 3], definition)
    result = step_state(state, definition)
    assert len({(a.row, a.col) for a in result.agents}) == 2
    assert result == step_state(state, definition)
    if conflict == 'forbid':
        assert [a.col for a in result.agents] == [0, 2]
    elif conflict == 'priority':
        assert [a.col for a in result.agents] == [1, 2]
    definition.agents[1].col = 1
    state = initial_state([['W'] * 3], definition)
    assert [a.col for a in step_state(state, definition).agents] == [0, 1]


@pytest.mark.parametrize('bad', [float('nan'), float('inf'), True])
def test_invalid_full_state_numbers(bad):
    with pytest.raises(ValidationError):
        ExecutionState(grid=[[bad]])


def test_stochastic_independent_rng_oracle_and_no_eligibility():
    definition, state = load('forest_fire_stochastic')
    # One row of empty cells has only growth trials, in row-major order.
    definition.width, definition.height = 8, 1
    state = ExecutionState(grid=[['EMPTY'] * 8])
    oracle = random.Random(0)
    expected = [['TREE' if oracle.random() < .1 else 'EMPTY' for _ in range(8)]]
    assert step_state(state, definition).grid == expected
    definition.rules = [rule for rule in definition.rules if rule.from_state != 'EMPTY']
    assert step_state(state, definition).grid == state.grid
    definition.rules[0].probability = 0
    with pytest.raises(ValidationError):
        step_state(state, definition)


def test_forest_probability_one_and_propagation_snapshot():
    definition, _ = load('forest_fire_stochastic')
    definition.width, definition.height = 4, 1
    for rule in definition.rules:
        rule.probability = 1
    state = ExecutionState(grid=[['EMPTY', 'TREE', 'FIRE', 'EMPTY']])
    assert step_state(state, definition).grid == [['TREE', 'FIRE', 'EMPTY', 'TREE']]


def test_custom_offsets_empty_when_and_unsupported_interaction():
    definition = IRDefinition.model_validate({'name': 'Custom', 'width': 2, 'height': 1,
        'states': ['A', 'B'], 'neighborhood': 'custom', 'offsets': [{'row': 0, 'col': 1}],
        'rules': [{'when': [], 'do': [{'kind': 'set_state', 'to': 'B'}]}]})
    assert step_state(ExecutionState(grid=[['A', 'A']]), definition).grid == [['B', 'B']]
    data = definition.model_dump(by_alias=True)
    data['offsets'] *= 2
    with pytest.raises(ValidationError):
        IRDefinition.model_validate(data)
    data['offsets'] = []
    data['rules'][0]['do'] = [{'kind': 'interact', 'with': 'ant', 'effect': 'eat'}]
    with pytest.raises(ValueError, match='Unsupported'):
        step_state(ExecutionState(grid=[['A', 'A']]), IRDefinition.model_validate(data))


@pytest.mark.parametrize('mode,value,expected', [('none', 0, True), ('all', 0, False),
    ('at_least', 1, False), ('at_most', 0, True), ('exactly', 0, True)])
def test_recursive_quantifiers_and_not(mode, value, expected):
    definition = IRDefinition.model_validate({'name': 'Expressions', 'width': 2, 'height': 1,
        'states': ['A', 'B'], 'rules': [{'when': {'kind': 'not', 'args': [
            {'kind': 'quantifier', 'mode': mode, 'state': 'B', 'value': value}]},
            'do': [{'kind': 'set_state', 'to': 'B'}]}]})
    result = step_state(ExecutionState(grid=[['A', 'A']]), definition)
    assert result.grid[0][0] == ('A' if expected else 'B')


def test_numeric_action_order_and_aggregated_neighbor_effects():
    definition, _ = load('diffusion')
    definition.width, definition.height = 3, 1
    definition.numeric_domain.minimum = None
    data = definition.model_dump(by_alias=True)
    data['rules'] = [{'do': [{'kind': 'numeric', 'op': 'set', 'value': 2},
                            {'kind': 'numeric', 'op': 'sub', 'value': 1},
                            {'kind': 'numeric', 'target': 'named_dir', 'direction': 'E', 'op': 'add', 'value': 3}]}]
    assert step_state(ExecutionState(grid=[[0., 0., 0.]]), IRDefinition.model_validate(data)).grid == [[1., 4., 4.]]
    data['rules'][0]['do'][0], data['rules'][0]['do'][1] = data['rules'][0]['do'][1], data['rules'][0]['do'][0]
    assert step_state(ExecutionState(grid=[[0., 0., 0.]]), IRDefinition.model_validate(data)).grid == [[2., 5., 5.]]


def test_async_scan_uses_working_copy_and_random_is_isolated():
    definition = IRDefinition.model_validate({'name': 'Spread', 'width': 4, 'height': 1,
        'states': ['A', 'B'], 'rng': {'seed': 0}, 'rules': [{'from': 'A',
        'when': {'kind': 'count', 'state': 'B', 'op': '>=', 'value': 1},
        'do': [{'kind': 'set_state', 'to': 'B'}]}]})
    state = ExecutionState(grid=[['B', 'A', 'A', 'A']])
    assert step_state(state, definition).grid == [['B', 'B', 'A', 'A']]
    definition.update_policy = 'async_scan'
    assert step_state(state, definition).grid == [['B'] * 4]
    definition.update_policy = 'async_random'
    global_state = random.getstate()
    first = step_state(state, definition)
    _ = step_state(ExecutionState(grid=[['A'] * 4]), definition)
    assert first == step_state(state, definition)
    assert random.getstate() == global_state


@pytest.mark.parametrize('bad_update', [
    {'offsets': [{'row': 0, 'col': 0}], 'neighborhood': 'custom'},
    {'numeric_domain': {'type': 'float', 'minimum': 2, 'maximum': 1}},
    {'numeric_domain': {'type': 'float', 'maximum': float('nan')}},
    {'agents': [{'id': 'x', 'kind': 'ant', 'row': 999, 'col': 0}]},
    {'move_conflict': 'random', 'rng': None},
])
def test_structural_model_negative_cases(bad_update):
    definition, _ = load('rule_30')
    with pytest.raises(ValidationError):
        IRDefinition.model_validate({**definition.model_dump(by_alias=True), **bad_update})


def test_schemas_match_models():
    from app.models.execution_state import ExecutionState
    from app.api.simulation import InitialRequest, StateRequest
    schema_dir = Path(__file__).resolve().parents[2] / 'docs' / 'wp-b' / 'schemas'
    for model in (IRDefinition, ExecutionState, InitialRequest, StateRequest):
        assert json.loads((schema_dir / f'{model.__name__}.json').read_text()) == model.model_json_schema(by_alias=True)


def test_fixed_ant_turns_and_toggles_before_blocked_forward():
    definition, _ = load('langtons_ant')
    definition.width, definition.height, definition.boundary = 1, 1, 'fixed'
    definition.agents[0].row = definition.agents[0].col = 0
    result = step_state(initial_state([['WHITE']], definition), definition)
    assert result.grid == [['BLACK']]
    assert (result.agents[0].row, result.agents[0].col, result.agents[0].direction) == (0, 0, 'E')


def test_diffusion_isolated_cell_and_numeric_policy_rejection():
    definition, _ = load('diffusion')
    definition.width = definition.height = 1
    state = ExecutionState(grid=[[3.]])
    assert step_state(state, definition).grid == [[3.]]
    definition.update_policy = 'async_scan'
    with pytest.raises(ValueError, match='numeric policy'):
        step_state(state, definition)


def test_expression_depth_pattern_duplicates_and_agent_state_failures():
    definition, _ = load('rule_30')
    data = definition.model_dump(by_alias=True)
    expr = {'kind': 'self', 'op': '==', 'value': '0'}
    for _ in range(18):
        expr = {'kind': 'not', 'args': [expr]}
    data['rules'][0]['when'] = expr
    with pytest.raises(ValidationError, match='depth'):
        IRDefinition.model_validate(data)
    data['rules'][0]['when'] = {'kind': 'pattern', 'cells': [
        {'row': 0, 'col': 1, 'value': '0'}, {'row': 0, 'col': 1, 'value': '1'}]}
    with pytest.raises(ValidationError, match='Duplicate'):
        IRDefinition.model_validate(data)
    with pytest.raises(ValidationError):
        ExecutionState(grid=[['0']], agents=[{'id': 'a', 'kind': 'ant', 'row': 0, 'col': 0, 'vars': {'energy': float('nan')}}])


def test_equal_priority_numeric_effect_conflict_is_transactional():
    definition, state = load('diffusion')
    original = state.model_dump()
    other = definition.rules[0].model_copy(deep=True)
    other.actions[0].value = .5
    definition.rules.append(other)
    with pytest.raises(ValueError, match='Conflicting'):
        step_state(state, definition)
    assert state.model_dump() == original


@pytest.mark.parametrize('rng_state', [[3, [], None], [3, [0] * 625, 'bad'], [3, [0] * 624 + [625], None]])
def test_invalid_rng_state(rng_state):
    with pytest.raises(ValidationError):
        ExecutionState(grid=[['A']], rng_state=rng_state)
