"""Ordered categorical agent actions with explicit conservative occupancy semantics."""
from copy import deepcopy
from collections import defaultdict

from app.engine.dispatch import select_rule
from app.models.ir import Move, SetState

DIRECTIONS = "NESW"
OFFSETS = [(-1, 0), (0, 1), (1, 0), (0, -1)]


def resolve_moves(agents, destinations, definition, rng):
    occupied = {(agent.row, agent.col): agent.id for agent in agents}
    competitors = defaultdict(list)
    for agent in agents:
        target = destinations[agent.id]
        if target != (agent.row, agent.col) and target not in occupied:
            competitors[target].append(agent)
    winners = {}
    for target, candidates in sorted(competitors.items()):
        candidates.sort(key=lambda agent: agent.id)
        if len(candidates) == 1:
            winner = candidates[0]
        elif definition.move_conflict == "forbid":
            continue
        elif definition.move_conflict == "priority":
            winner = candidates[0]
        else:
            winner = rng.choice(candidates)
        winners[winner.id] = target
    for agent in agents:
        if agent.id in winners:
            agent.row, agent.col = winners[agent.id]


def intent(agent, source, output, definition, rng):
    rule = select_rule(source, agent.row, agent.col, definition, rng, agent.kind)
    row, col = agent.row, agent.col
    if rule is None:
        return row, col
    moved = False
    for action in rule.actions:
        if isinstance(action, SetState):
            if moved:
                raise ValueError("SetState after forward movement is unsupported")
            output[row][col] = action.to
        elif isinstance(action, Move):
            if moved:
                raise ValueError("Multiple forward moves per rule are unsupported")
            index = (DIRECTIONS.index(agent.direction) + {"none": 0, "right": 1, "back": 2, "left": -1}[action.turn]) % 4
            agent.direction = DIRECTIONS[index]
            dr, dc = OFFSETS[index]
            nr, nc = row + dr * action.step, col + dc * action.step
            if definition.boundary == "toroidal":
                nr, nc = nr % definition.height, nc % definition.width
            if 0 <= nr < definition.height and 0 <= nc < definition.width:
                row, col = nr, nc
            moved = action.step > 0
        else:
            raise ValueError("Unsupported agent action")
    return row, col


def step_agents(state, definition, rng):
    if definition.update_policy == "stable_iterate":
        raise ValueError("Unsupported agent stabilization policy")
    if any(rule.agent_kind is None for rule in definition.rules):
        raise ValueError("Agent strategies require agent_kind on every rule")
    result = state.model_copy(deep=True)
    agents = sorted(result.agents, key=lambda a: (a.row, a.col, a.id))
    if definition.update_policy == "async_random":
        rng.shuffle(agents)
    if definition.update_policy == "synchronous":
        destinations = {agent.id: intent(agent, state.grid, result.grid, definition, rng) for agent in agents}
        resolve_moves(agents, destinations, definition, rng)
    else:
        for agent in agents:
            target = intent(agent, deepcopy(result.grid), result.grid, definition, rng)
            occupied = {(other.row, other.col) for other in agents if other.id != agent.id}
            if target not in occupied:
                agent.row, agent.col = target
    # Preserve stable identity order independently of scheduler permutation.
    result.agents = sorted(agents, key=lambda a: a.id)
    return result
