"""Proposed version-one IR. Legacy definitions retain their original wire format."""
from __future__ import annotations

import math

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator, model_validator

from app.models.automaton import AutomatonDefinition
from app.models.rule import ComparisonOperator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, populate_by_name=True)


class CountCond(StrictModel):
    kind: Literal["count"] = "count"
    state: str
    op: ComparisonOperator
    value: int = Field(ge=0)


class SelfCond(StrictModel):
    kind: Literal["self"] = "self"
    op: ComparisonOperator
    value: str | int | float


class PatternCell(StrictModel):
    row: int = Field(ge=-20, le=20)
    col: int = Field(ge=-20, le=20)
    value: str


class PatternCond(StrictModel):
    kind: Literal["pattern"] = "pattern"
    cells: list[PatternCell] = Field(min_length=1, max_length=1681)

    @model_validator(mode="after")
    def unique_offsets(self):
        offsets = [(cell.row, cell.col) for cell in self.cells]
        if len(set(offsets)) != len(offsets):
            raise ValueError("Duplicate pattern offsets")
        return self


class Quantifier(StrictModel):
    kind: Literal["quantifier"] = "quantifier"
    mode: Literal["at_least", "exactly", "at_most", "none", "all"]
    state: str
    value: int = Field(default=0, ge=0)


class BooleanExpr(StrictModel):
    kind: Literal["and", "or", "not"]
    args: list[Expression] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def arity(self):
        if self.kind == "not" and len(self.args) != 1:
            raise ValueError("NOT requires exactly one argument")
        return self


Expression = Annotated[CountCond | SelfCond | PatternCond | Quantifier | BooleanExpr, Field(discriminator="kind")]
BooleanExpr.model_rebuild()


class SetState(StrictModel):
    kind: Literal["set_state"] = "set_state"
    to: str


class NumericOp(StrictModel):
    kind: Literal["numeric"] = "numeric"
    target: Literal["self", "each_neighbor", "named_dir"] = "self"
    op: Literal["add", "sub", "set", "avg", "redistribute"]
    value: float = Field(allow_inf_nan=False)
    direction: Literal["N", "E", "S", "W"] | None = None

    @model_validator(mode="after")
    def direction_required(self):
        if (self.target == "named_dir") != (self.direction is not None):
            raise ValueError("named_dir requires a direction, other targets omit it")
        if self.op == "avg" and not 0 <= self.value <= 1:
            raise ValueError("avg value is alpha in [0,1]")
        if self.op == "redistribute" and (self.target != "self" or self.value < 0):
            raise ValueError("redistribute requires self and nonnegative value")
        return self


class Move(StrictModel):
    kind: Literal["move"] = "move"
    turn: Literal["left", "right", "back", "none"] = "none"
    step: int = Field(default=1, ge=0, le=100)
    mode: Literal["forward"] = "forward"


class Interact(StrictModel):
    kind: Literal["interact"] = "interact"
    with_kind: str = Field(alias="with")
    effect: Literal["eat", "convert", "spawn", "die"]
    params: dict[str, JsonValue] = Field(default_factory=dict)


Action = Annotated[SetState | NumericOp | Move | Interact, Field(discriminator="kind")]


class Agent(StrictModel):
    id: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    row: int = Field(ge=0)
    col: int = Field(ge=0)
    direction: Literal["N", "E", "S", "W"] = "N"
    vars: dict[str, JsonValue] = Field(default_factory=dict)

    @model_validator(mode="after")
    def finite_vars(self):
        pending = list(self.vars.values())
        while pending:
            value = pending.pop()
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError("Agent variables must be finite JSON")
            if isinstance(value, list):
                pending.extend(value)
            if isinstance(value, dict):
                pending.extend(value.values())
        return self


class NumericDomain(StrictModel):
    type: Literal["integer", "float"]
    minimum: float | None = Field(default=None, allow_inf_nan=False)
    maximum: float | None = Field(default=None, allow_inf_nan=False)
    clamp: bool = False

    @model_validator(mode="after")
    def valid_bounds(self):
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("Numeric minimum exceeds maximum")
        if self.type == "integer" and any(v is not None and not v.is_integer() for v in (self.minimum, self.maximum)):
            raise ValueError("Integer domain requires integral bounds")
        return self


class Offset(StrictModel):
    row: int = Field(ge=-20, le=20)
    col: int = Field(ge=-20, le=20)


class IRRule(StrictModel):
    from_state: str | None = Field(default=None, alias="from")
    when: Expression | None = None
    actions: list[Action] = Field(alias="do", min_length=1, max_length=100)
    probability: float = Field(default=1, gt=0, le=1, allow_inf_nan=False)
    priority: int = 0
    agent_kind: str | None = None

    @field_validator("when", mode="before")
    @classmethod
    def empty_condition(cls, value):
        return None if value == [] or value == {} else value


class RNGConfig(StrictModel):
    seed: int


class IRDefinition(StrictModel):
    ir_version: Literal[1] = 1
    name: str = Field(min_length=1, max_length=100)
    width: int = Field(ge=1, le=100)
    height: int = Field(ge=1, le=100)
    states: list[str]
    topology: Literal["grid2d", "line1d"] = "grid2d"
    boundary: Literal["fixed", "toroidal"] = "fixed"
    neighborhood: Literal["moore", "von_neumann", "custom"] = "moore"
    offsets: list[Offset] = Field(default_factory=list, max_length=1680)
    radius: int = Field(default=1, ge=1, le=20)
    update_policy: Literal["synchronous", "async_scan", "async_random", "stable_iterate"] = "synchronous"
    pattern_padding: str | None = None
    default: Literal["keep"] = "keep"
    rng: RNGConfig | None = None
    numeric_domain: NumericDomain | None = None
    agents: list[Agent] = Field(default_factory=list, max_length=10000)
    move_conflict: Literal["forbid", "priority", "random"] = "forbid"
    max_iterations: int = Field(default=1000, ge=1, le=100000)
    rules: list[IRRule] = Field(default_factory=list)

    @model_validator(mode="after")
    def executable_structure(self):
        if self.topology == "line1d" and self.height != 1:
            raise ValueError("line1d requires height=1")
        if len(set(self.states)) != len(self.states) or any(not state for state in self.states):
            raise ValueError("States must be unique nonempty strings")
        if self.numeric_domain is None and len(self.states) < 2:
            raise ValueError("Categorical automata require at least two states")
        if self.pattern_padding is not None and self.pattern_padding not in self.states:
            raise ValueError("Pattern padding must be a declared state")
        offsets = [(offset.row, offset.col) for offset in self.offsets]
        if len(set(offsets)) != len(offsets) or (0, 0) in offsets:
            raise ValueError("Neighbor offsets must be unique and omit self")
        if self.neighborhood != "custom" and offsets:
            raise ValueError("Offsets require custom neighborhood")
        if self.topology == "line1d" and any(row != 0 for row, col in offsets):
            raise ValueError("1D offsets must have row zero")
        if len({a.id for a in self.agents}) != len(self.agents):
            raise ValueError("Agent IDs must be unique")
        if len({(a.row, a.col) for a in self.agents}) != len(self.agents):
            raise ValueError("Agents cannot overlap")
        if any(a.row >= self.height or a.col >= self.width for a in self.agents):
            raise ValueError("Agent position outside grid")
        if (self.update_policy == "async_random" or self.move_conflict == "random" or any(rule.probability < 1 for rule in self.rules)) and self.rng is None:
            raise ValueError("Random execution requires rng.seed")
        def check(expr, depth=0):
            if depth > 16:
                raise ValueError("Expression depth exceeds 16")
            if isinstance(expr, BooleanExpr):
                for child in expr.args:
                    check(child, depth + 1)
            if isinstance(expr, (CountCond, Quantifier)) and expr.state not in self.states:
                raise ValueError("Undeclared condition state")
            if isinstance(expr, SelfCond):
                if self.numeric_domain is None and (not isinstance(expr.value, str) or expr.value not in self.states):
                    raise ValueError("Undeclared self state")
                if self.numeric_domain is not None and (type(expr.value) not in (int, float) or not math.isfinite(expr.value)):
                    raise ValueError("Numeric self condition requires finite numeric value")
            if isinstance(expr, PatternCond):
                for cell in expr.cells:
                    if cell.value not in self.states or (self.topology == "line1d" and cell.row != 0):
                        raise ValueError("Invalid pattern state or 1D offset")
        for rule in self.rules:
            if rule.from_state is not None and rule.from_state not in self.states:
                raise ValueError("Undeclared source state")
            if any(isinstance(action, SetState) and action.to not in self.states for action in rule.actions):
                raise ValueError("Undeclared destination state")
            check(rule.when)
        return self


def normalize_legacy(definition: AutomatonDefinition) -> IRDefinition:
    """Normalize without changing the caller's legacy model or its serialization."""
    rules = []
    for rule in definition.rules:
        conditions = [CountCond(state=c.state, op=c.operator, value=c.value) for c in rule.conditions]
        when = BooleanExpr(kind="and", args=conditions) if conditions else None
        rules.append(IRRule(from_state=rule.from_state, when=when, actions=[SetState(to=rule.to)]))
    return IRDefinition(**definition.model_dump(exclude={"rules"}), rules=rules)
