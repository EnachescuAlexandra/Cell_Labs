"""Read-only saved experiment payload for a future dashboard; no model/simulator."""
import json
from pathlib import Path


def load_experiment_results(directory: Path | str) -> dict:
    return json.loads((Path(directory) / "dashboard.json").read_text(encoding="utf-8"))
