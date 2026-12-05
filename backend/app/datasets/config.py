import json
from pathlib import Path

from app.models.automaton import AutomatonDefinition


def read_definition(path: str | Path) -> AutomatonDefinition:
    """Load the automaton section of an L6 configuration for seed-based generation."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return AutomatonDefinition.model_validate(data["automaton"])
