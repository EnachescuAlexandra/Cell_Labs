"""Versioned simulator-free prediction service for future adapters, no web API."""
from pathlib import Path

from app.ml.predict import Predictor


class PredictionService:
    def __init__(self, checkpoint: Path | str):
        self.predictor = Predictor(checkpoint)

    def capabilities(self) -> dict:
        metadata = self.predictor.metadata
        return dict(model_version=metadata["version"], architecture=metadata["architecture"],
                    automata=metadata["automata"], grid_dimensions=metadata["shape"],
                    horizon=metadata["horizon"], state_maps=metadata["state_maps"],
                    definition_hashes=metadata["definition_hashes"], threshold=metadata["threshold"],
                    probabilities="uncalibrated model estimates, not guaranteed confidence")

    def compatibility(self, grid, automaton: str, definition: dict, horizon: int = 20) -> dict:
        try:
            self.predictor.encode_request(grid, automaton, definition, horizon)
        except (ValueError, TypeError) as error:
            return dict(compatible=False, reason=str(error))
        return dict(compatible=True, reason="supported model inputs")

    def predict(self, grid, automaton: str, definition: dict, horizon: int = 20) -> dict:
        result = self.predictor.predict(grid, automaton, definition, horizon)
        return {**result, "compatible": True, "model_version": self.predictor.metadata["version"],
                "threshold": self.predictor.metadata["threshold"], "calibrated": False}
