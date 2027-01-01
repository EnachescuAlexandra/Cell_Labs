"""Synchronous numeric effects and bounded stabilization, independent of fixture names."""
import math
from copy import deepcopy

from app.engine.dispatch import coordinates, evaluate, neighbor_offsets, select_rule
from app.models.ir import NumericOp

CARDINAL = {"N": (-1, 0), "E": (0, 1), "S": (1, 0), "W": (0, -1)}


def domain_value(value, domain):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("Numeric state requires finite numbers")
    if domain.clamp:
        if domain.minimum is not None:
            value = max(value, domain.minimum)
        if domain.maximum is not None:
            value = min(value, domain.maximum)
    if domain.minimum is not None and value < domain.minimum or domain.maximum is not None and value > domain.maximum:
        raise ValueError("Numeric state outside domain")
    if domain.type == "integer":
        if value != int(value):
            raise ValueError("Integer domain cannot contain fractional values")
        return int(value)
    return float(value)


def numeric_round(grid, definition, rng):
    incoming = [[0 for _ in row] for row in grid]
    result = deepcopy(grid)
    for row in range(definition.height):
        for col in range(definition.width):
            rule = select_rule(grid, row, col, definition, rng)
            if rule is None:
                continue
            local = grid[row][col]
            for action in rule.actions:
                if not isinstance(action, NumericOp):
                    raise ValueError("Unsupported non-numeric action")
                targets = list(coordinates(row, col, definition))
                if action.op == "redistribute":
                    local -= action.value * len(neighbor_offsets(definition))
                    for dr, dc in neighbor_offsets(definition):
                        r, c = row + dr, col + dc
                        if definition.boundary == "toroidal":
                            r, c = r % definition.height, c % definition.width
                        if 0 <= r < definition.height and 0 <= c < definition.width:
                            incoming[r][c] += action.value
                elif action.target == "self":
                    if action.op == "add":
                        local += action.value
                    elif action.op == "sub":
                        local -= action.value
                    elif action.op == "set":
                        local = action.value
                    elif action.op == "avg":
                        mean = sum(grid[r][c] for r, c in targets) / len(targets) if targets else grid[row][col]
                        local = (1 - action.value) * local + action.value * mean
                else:
                    if action.op not in ("add", "sub"):
                        raise ValueError("Neighbor numeric writes support additive effects only")
                    if action.target == "named_dir":
                        dr, dc = CARDINAL[action.direction]
                        nr, nc = row + dr, col + dc
                        if definition.boundary == "toroidal":
                            nr, nc = nr % definition.height, nc % definition.width
                        targets = [(nr, nc)] if 0 <= nr < definition.height and 0 <= nc < definition.width else []
                    sign = -1 if action.op == "sub" else 1
                    for r, c in targets:
                        incoming[r][c] += sign * action.value
            result[row][col] = local
    return [[domain_value(value + incoming[r][c], definition.numeric_domain)
             for c, value in enumerate(row)] for r, row in enumerate(result)]


def step_numeric(state, definition, rng):
    if definition.update_policy not in ("synchronous", "stable_iterate"):
        raise ValueError("Unsupported numeric policy: use synchronous or stable_iterate")
    if any(rule.agent_kind is not None or rule.from_state is not None for rule in definition.rules):
        raise ValueError("Numeric rules use SelfCond and omit categorical source/agent kind")
    if definition.update_policy == "stable_iterate":
        if any(action.op != "redistribute" for rule in definition.rules for action in rule.actions):
            raise ValueError("stable_iterate currently supports redistribution rules only")
        if any(rule.probability != 1 for rule in definition.rules):
            raise ValueError("Stabilization requires deterministic rules")
    grid = deepcopy(state.grid)
    for _ in range(definition.max_iterations if definition.update_policy == "stable_iterate" else 1):
        next_grid = numeric_round(grid, definition, rng)
        active = any(evaluate(rule.when, next_grid, r, c, definition)
                     for r in range(definition.height) for c in range(definition.width)
                     for rule in definition.rules)
        if definition.update_policy != "stable_iterate" or not active:
            return state.model_copy(deep=True, update={"grid": next_grid})
        grid = next_grid
    # A torus can preserve an unstable grid. Rule eligibility, not equality, defines stability.
    raise ValueError(f"Stabilization limit reached after {definition.max_iterations} rounds")
