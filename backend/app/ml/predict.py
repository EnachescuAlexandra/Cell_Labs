"""Direct inference from G0 and identity; no simulation or archive imports."""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from app.ml.contract import AUTOMATA, definition_hash, validate_metadata
from app.ml.encoding import encode_initials
from app.ml.model import SmallCNN


class Predictor:
    def __init__(self, checkpoint: Path | str):
        payload = torch.load(checkpoint, map_location="cpu", weights_only=True)
        self.metadata = payload["metadata"]
        validate_metadata(self.metadata)
        if self.metadata["version"] == "celllab.p2.nn.v3":
            from app.ml.architectures import build_model
            self.model = build_model(self.metadata["architecture"], self.metadata.get("normalization"))
        else:
            self.model = SmallCNN()
        self.model.load_state_dict(payload["state_dict"], strict=True)
        self.model.eval()
        if ("parameter_count" in self.metadata
                and self.metadata["parameter_count"] != sum(p.numel() for p in self.model.parameters())):
            raise ValueError("checkpoint parameter count differs from architecture")

    def encode_request(self, grid, automaton: str, definition: dict, horizon: int = 20):
        if type(horizon) is not int or horizon != self.metadata["horizon"]:
            raise ValueError("unsupported prediction horizon; this model requires N=20")
        if automaton not in AUTOMATA:
            raise ValueError("unsupported automaton")
        if definition_hash(definition) != self.metadata["definition_hashes"][automaton]:
            raise ValueError("automaton rules, dimensions or state mapping differ from checkpoint")
        # Reject Python booleans and floats rather than silently narrowing state IDs.
        objects = np.asarray(grid, dtype=object)
        if any(isinstance(v, (bool, np.bool_)) for v in objects.flat):
            raise ValueError("boolean cells are not numeric state IDs")
        grids = np.asarray(grid)
        if grids.shape != (20, 20):
            raise ValueError("expected a 20x20 initial grid")
        x, identity = encode_initials(grids[None], np.array([AUTOMATA.index(automaton)]))
        return x, identity

    def predict(self, grid, automaton: str, definition: dict, horizon: int = 20):
        x, identity = self.encode_request(grid, automaton, definition, horizon)
        with torch.inference_mode():
            probability = float(torch.sigmoid(self.model(x, identity))[0])
        return dict(label=int(probability >= self.metadata["threshold"]), probability=probability,
                    automaton=automaton, horizon=self.metadata["horizon"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("input", type=Path, help="JSON with grid numeric IDs, automaton identity and full definition")
    args = parser.parse_args()
    source = json.loads(args.input.read_text(encoding="utf-8"))
    result = Predictor(args.checkpoint).predict(source["grid"], source["automaton"], source["definition"], source.get("horizon", 20))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
