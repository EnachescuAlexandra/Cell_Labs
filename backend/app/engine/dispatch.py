"""Feature-based reference strategy for categorical cellular automata."""
from copy import deepcopy
import operator
import random
from typing import Protocol

from app.models.ir import (
    BooleanExpr, CountCond, IRDefinition, PatternCond, Quantifier, SelfCond, SetState, NumericOp, Move, Interact,
)
from app.models.execution_state import ExecutionState
from app.engine.history import run_steps


class Strategy(Protocol):
    def step(self, state: ExecutionState, definition: IRDefinition) -> ExecutionState: ...
    def capabilities(self) -> dict: ...


def check_state(state: ExecutionState, definition: IRDefinition):
    """Executable-state checks complement C's semantic validation."""
    if len(state.grid) != definition.height or any(len(row) != definition.width for row in state.grid):
        raise ValueError("Grid dimensions do not match definition")
    if definition.numeric_domain is None:
        if any(value not in definition.states for row in state.grid for value in row):
            raise ValueError("Grid contains undeclared states")
    else:
        from app.engine.numeric import domain_value
        domain = definition.numeric_domain.model_copy(update={"clamp": False})
        for row in state.grid:
            for value in row:
                domain_value(value, domain)


COMPARISONS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt,
               "<=": operator.le, ">": operator.gt, ">=": operator.ge}


def neighbor_offsets(definition):
    if definition.neighborhood == "custom":
        return [(offset.row, offset.col) for offset in definition.offsets]
    radius = definition.radius
    rows = range(-radius, radius + 1) if definition.topology == "grid2d" else [0]
    return [(dr, dc) for dr in rows for dc in range(-radius, radius + 1)
            if (dr, dc) != (0, 0) and (definition.neighborhood != "von_neumann" or abs(dr) + abs(dc) <= radius)]


def coordinates(row, col, definition):
    """Offsets retain multiplicity on a torus, excluding mapped self."""
    for dr, dc in neighbor_offsets(definition):
        nr, nc = row + dr, col + dc
        if definition.boundary == "toroidal":
            nr, nc = nr % definition.height, nc % definition.width
        if 0 <= nr < definition.height and 0 <= nc < definition.width and (nr, nc) != (row, col):
            yield nr, nc


def evaluate(expr, grid, row, col, definition):
    if expr is None:
        return True
    if isinstance(expr, BooleanExpr):
        values = [evaluate(child, grid, row, col, definition) for child in expr.args]
        if expr.kind == "not":
            return not values[0]
        return all(values) if expr.kind == "and" else any(values)
    if isinstance(expr, SelfCond):
        return COMPARISONS[expr.op](grid[row][col], expr.value)
    if isinstance(expr, PatternCond):
        for cell in expr.cells:
            nr, nc = row + cell.row, col + cell.col
            if definition.boundary == "toroidal":
                nr, nc = nr % definition.height, nc % definition.width
            value = definition.pattern_padding
            if 0 <= nr < definition.height and 0 <= nc < definition.width:
                value = grid[nr][nc]
            if value != cell.value:
                return False
        return True
    neighbors = [grid[r][c] for r, c in coordinates(row, col, definition)]
    count = neighbors.count(expr.state)
    if isinstance(expr, CountCond):
        return COMPARISONS[expr.op](count, expr.value)
    if isinstance(expr, Quantifier):
        if expr.mode == "all":
            return count == len(neighbors)
        if expr.mode == "none":
            return count == 0
        comparison = {"at_least": operator.ge, "exactly": operator.eq, "at_most": operator.le}
        return comparison[expr.mode](count, expr.value)
    raise ValueError("Unsupported expression")


def select_rule(grid, row, col, definition, rng, agent_kind=None):
    matches = [rule for rule in definition.rules
               if rule.agent_kind == agent_kind
               and (rule.from_state is None or rule.from_state == grid[row][col])
               and evaluate(rule.when, grid, row, col, definition)]
    eligible = [rule for rule in matches if rule.probability == 1 or rng.random() < rule.probability]
    if not eligible:
        return None
    priority = max(rule.priority for rule in eligible)
    winners = [rule for rule in eligible if rule.priority == priority]
    first = winners[0]
    if all(all(isinstance(action, SetState) for action in rule.actions) for rule in winners):
        compatible = len({rule.actions[-1].to for rule in winners}) == 1
    else:
        # Identical effects are executed once. Other overlapping effect lists are ambiguous.
        compatible = all(rule.actions == first.actions for rule in winners)
    if not compatible:
        raise ValueError(f"Conflicting transitions at ({row}, {col})")
    return first


class ReferenceStrategy:
    def capabilities(self):
        return {"topologies": ["grid2d", "line1d"],
                "policies": ["synchronous", "async_scan", "async_random", "stable_iterate"],
                "actions": ["set_state", "numeric", "move"], "seeded": True,
                "numeric": True, "agents": True,
                "numeric_operations": {"self": ["add", "sub", "set", "avg", "redistribute"],
                                       "each_neighbor": ["add", "sub"], "named_dir": ["add", "sub"]},
                "unsupported": ["interact", "mixed numeric/agent layers", "async numeric", "stable_iterate agents",
                                "multiple forward moves", "SetState after forward", "stochastic stabilization",
                                "stable_iterate without redistribution"]}

    def step(self, state, definition):
        definition = IRDefinition.model_validate(definition.model_dump(by_alias=True))
        state = ExecutionState.model_validate(state.model_dump())
        check_state(state, definition)
        rng = random.Random(definition.rng.seed if definition.rng else 0)
        if state.rng_state is not None:
            try:
                version, internal, gaussian = state.rng_state
                rng.setstate((version, tuple(internal), gaussian))
            except (TypeError, ValueError, OverflowError):
                raise ValueError("Invalid RNG state") from None
        actions = [action for rule in definition.rules for action in rule.actions]
        if any(isinstance(action, Interact) for action in actions):
            raise ValueError("Unsupported action: interact")
        if definition.numeric_domain is not None:
            if state.agents or definition.agents or any(not isinstance(action, NumericOp) for action in actions):
                raise ValueError("Unsupported mixed numeric/agent or categorical actions")
            from app.engine.numeric import step_numeric
            result = step_numeric(state, definition, rng)
        elif state.agents or definition.agents or any(isinstance(action, Move) for action in actions):
            from app.engine.agent import step_agents
            result = step_agents(state, definition, rng)
        else:
            if any(not isinstance(action, SetState) for action in actions) or definition.update_policy == "stable_iterate":
                raise ValueError("Unsupported categorical action or update policy")
            result = self.step_categorical(state, definition, rng)
        if definition.rng is not None:
            version, internal, gaussian = rng.getstate()
            result.rng_state = [version, list(internal), gaussian]
        result.schedule_position = state.schedule_position + 1
        return result

    def step_categorical(self, state, definition, rng):
        grid = deepcopy(state.grid)
        source = state.grid if definition.update_policy == "synchronous" else grid
        cells = [(r, c) for r in range(definition.height) for c in range(definition.width)]
        if definition.update_policy == "async_random":
            rng.shuffle(cells)
        for row, col in cells:
            rule = select_rule(source, row, col, definition, rng)
            if rule is not None:
                grid[row][col] = rule.actions[-1].to
        return state.model_copy(deep=True, update={"grid": grid})


def step_state(state: ExecutionState, definition: IRDefinition) -> ExecutionState:
    return ReferenceStrategy().step(state, definition)


def initial_state(grid, definition: IRDefinition) -> ExecutionState:
    state = ExecutionState(grid=deepcopy(grid), agents=deepcopy(definition.agents))
    check_state(state, definition)
    return state


def run_state(state: ExecutionState, definition: IRDefinition, generations=1, retain_history=False):
    if type(generations) is not int or not 1 <= generations <= 10000:
        raise ValueError("generations must be an integer in [1, 10000]")
    return run_steps(state, lambda current: step_state(current, definition), generations, retain_history)
