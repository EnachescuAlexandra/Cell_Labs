"""Proposed version-one IR. Legacy definitions retain their original wire format."""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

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
    op: Literal["==", "!="]
    value: str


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


class IRRule(StrictModel):
    from_state: str | None = Field(default=None, alias="from")
    when: Expression | None = None
    actions: list[SetState] = Field(alias="do", min_length=1, max_length=100)
    probability: float = Field(default=1, gt=0, le=1, allow_inf_nan=False)
    priority: int = 0


class RNGConfig(StrictModel):
    seed: int


class IRDefinition(StrictModel):
    ir_version: Literal[1] = 1
    name: str = Field(min_length=1, max_length=100)
    width: int = Field(ge=1, le=100)
    height: int = Field(ge=1, le=100)
    states: list[str] = Field(min_length=2)
    topology: Literal["grid2d", "line1d"] = "grid2d"
    boundary: Literal["fixed", "toroidal"] = "fixed"
    neighborhood: Literal["moore", "von_neumann"] = "moore"
    radius: int = Field(default=1, ge=1, le=20)
    update_policy: Literal["synchronous", "async_scan", "async_random"] = "synchronous"
    pattern_padding: str | None = None
    default: Literal["keep"] = "keep"
    rng: RNGConfig | None = None
    rules: list[IRRule] = Field(default_factory=list)

    @model_validator(mode="after")
    def executable_structure(self):
        if self.topology == "line1d" and self.height != 1:
            raise ValueError("line1d requires height=1")
        if len(set(self.states)) != len(self.states) or any(not state for state in self.states):
            raise ValueError("States must be unique nonempty strings")
        if self.pattern_padding is not None and self.pattern_padding not in self.states:
            raise ValueError("Pattern padding must be a declared state")
        if (self.update_policy == "async_random" or any(rule.probability < 1 for rule in self.rules)) and self.rng is None:
            raise ValueError("Random execution requires rng.seed")
        def check(expr, depth=0):
            if depth > 16:
                raise ValueError("Expression depth exceeds 16")
            if isinstance(expr, BooleanExpr):
                for child in expr.args:
                    check(child, depth + 1)
            if isinstance(expr, (CountCond, Quantifier)) and expr.state not in self.states:
                raise ValueError("Undeclared condition state")
            if isinstance(expr, SelfCond) and expr.value not in self.states:
                raise ValueError("Undeclared self state")
            if isinstance(expr, PatternCond):
                for cell in expr.cells:
                    if cell.value not in self.states or (self.topology == "line1d" and cell.row != 0):
                        raise ValueError("Invalid pattern state or 1D offset")
        for rule in self.rules:
            if rule.from_state is not None and rule.from_state not in self.states:
                raise ValueError("Undeclared source state")
            if any(action.to not in self.states for action in rule.actions):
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
