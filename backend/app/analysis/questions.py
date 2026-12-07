"""Q1-Q5 built on top of the analyzer.

Q1 What is the state after N iterations?
Q2 When does the system reach a stable state? (no changes in future generations)
Q3 Does a particular configuration ever occur?
Q4 How many cells of type X exist after N iterations?
Q5 Does the simulation enter a cycle? (a repeating sequence of states)
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from app.analysis.analyzer import (
    AnalysisError, GridCodec, Grid, Status, analyze, check_steps, explore, prepare,
)
from app.models.automaton import AutomatonDefinition


@dataclass(frozen=True)
class Answer:
    question: str
    status: Status
    generation: int | None
    answer: str                       # plain-text answer for the GUI
    cycle_start: int | None
    cycle_length: int | None
    steps_computed: int
    max_steps: int
    limit_reached: bool
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        return data


def _state_after(definition: AutomatonDefinition | dict, grid: Grid, generations: int,
                 max_steps: int | None):
    """Shared by Q1 and Q4: computes G(N), using the cycle when there is one."""
    check_steps(generations, "generations")
    definition = prepare(definition, grid)
    limit = generations if max_steps is None else min(generations, check_steps(max_steps))
    trajectory = explore(definition, grid, limit)
    codec = GridCodec(definition)
    key = trajectory.key_at(generations)
    via_cycle = key is not None and generations >= len(trajectory.keys)
    budget = generations if max_steps is None else max_steps
    return codec, trajectory, key, via_cycle, budget


def q1_state_after(definition, grid: Grid, generations: int,
                   max_steps: int | None = None) -> Answer:
    codec, t, key, via_cycle, budget = _state_after(definition, grid, generations, max_steps)
    if key is None:
        return Answer("Q1", Status.UNKNOWN, generations,
                      f"G({generations}) was not computed: no repetition within {budget} steps.",
                      None, None, t.steps_computed, budget, True)
    how = (f" (cycle of length {t.cycle_length} from generation {t.cycle_start} used to jump ahead)"
           if via_cycle else "")
    return Answer("Q1", Status.FOUND, generations, f"State after {generations} iterations computed{how}.",
                  t.cycle_start, t.cycle_length, t.steps_computed, budget, False,
                  {"grid": codec.decode(key), "counts": codec.counts(key), "via_cycle": via_cycle})


def q2_stable(definition, grid: Grid, max_steps: int) -> Answer:
    a = analyze(definition, grid, max_steps)
    if a.stable_status is Status.FOUND:
        text = f"Stable from generation {a.stable_generation}: G({a.stable_generation + 1}) == G({a.stable_generation})."
    elif a.stable_status is Status.PROVEN_NO:
        text = (f"Never stable: it repeats with period {a.cycle_length} from generation "
                f"{a.cycle_start}, so the state keeps changing forever.")
    else:
        text = f"Unknown: no repetition within {max_steps} steps (not a proof that it never stabilizes)."
    return Answer("Q2", a.stable_status, a.stable_generation, text, a.cycle_start, a.cycle_length,
                  a.steps_computed, max_steps, a.limit_reached)


def q3_occurs(definition, grid: Grid, target: Grid, max_steps: int) -> Answer:
    a = analyze(definition, grid, max_steps, target)
    if a.status is Status.FOUND:
        text = f"The configuration first occurs at generation {a.generation}."
    elif a.status is Status.PROVEN_NO:
        text = (f"Never occurs: all {a.cycle_start + a.cycle_length} distinct generations up to the "
                f"cycle were checked and the future only repeats them.")
    else:
        text = f"Unknown: not seen within {max_steps} steps and no repetition was reached."
    return Answer("Q3", a.status, a.generation, text, a.cycle_start, a.cycle_length,
                  a.steps_computed, max_steps, a.limit_reached)


def q4_count(definition, grid: Grid, generations: int, state: str,
             max_steps: int | None = None) -> Answer:
    states = definition["states"] if isinstance(definition, dict) else definition.states
    if state not in states:
        raise AnalysisError([{"field": "state", "message": f"Unknown state {state!r}."}])
    q1 = q1_state_after(definition, grid, generations, max_steps)
    if q1.status is not Status.FOUND:
        return Answer("Q4", q1.status, generations,
                      f"Unknown: G({generations}) was not computed within {q1.max_steps} steps.",
                      None, None, q1.steps_computed, q1.max_steps, True, {"state": state})
    count = q1.details["counts"][state]
    return Answer("Q4", Status.FOUND, generations,
                  f"{count} cell(s) of type {state} after {generations} iterations.",
                  q1.cycle_start, q1.cycle_length, q1.steps_computed, q1.max_steps, False,
                  {"state": state, "count": count, "counts": q1.details["counts"],
                   "via_cycle": q1.details["via_cycle"]})


def q5_cycle(definition, grid: Grid, max_steps: int) -> Answer:
    a = analyze(definition, grid, max_steps)
    if a.status is Status.FOUND:
        kind = "a fixed point (period 1)" if a.cycle_length == 1 else f"a cycle of period {a.cycle_length}"
        text = f"Enters {kind} starting at generation {a.cycle_start}."
    else:
        # The state space is finite, so a cycle always exists. PROVEN_NO can't happen here.
        text = f"Unknown: no repeated state within {max_steps} steps."
    return Answer("Q5", a.status, a.cycle_start, text, a.cycle_start, a.cycle_length,
                  a.steps_computed, max_steps, a.limit_reached,
                  {"fixed_point": a.cycle_length == 1} if a.status is Status.FOUND else {})
