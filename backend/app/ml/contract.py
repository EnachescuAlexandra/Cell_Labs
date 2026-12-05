"""Inference-safe model contract: no dataset loader or simulation imports."""
import hashlib
import json
import math

from app.models.automaton import AutomatonDefinition

TARGET = "fixed_point_exists_t_0_through_N_inclusive_v1"
AUTOMATA = ("life", "brain")
STATES = {"life": ("DEAD", "ALIVE"), "brain": ("OFF", "FIRING", "DYING")}


def canonical_definition(definition: dict) -> dict:
    return AutomatonDefinition.model_validate(definition).model_dump(by_alias=True)


def definition_hash(definition: dict) -> str:
    raw = json.dumps(canonical_definition(definition), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def validate_metadata(metadata: dict) -> None:
    original = metadata.get("version") == "celllab.p2.cnn.v1"
    phase3 = metadata.get("version") == "celllab.p2.nn.v3"
    threshold = metadata.get("threshold")
    if (not (original or phase3) or metadata.get("target") != TARGET
            or metadata.get("horizon") != 20 or metadata.get("shape") != [20, 20]
            or metadata.get("automata") != list(AUTOMATA) or metadata.get("channels") != 3
            or (original and (metadata.get("architecture") != "small_cnn_v1" or threshold != .5))
            or (phase3 and metadata.get("architecture") not in ("original", "compact", "hybrid", "mlp"))
            or not isinstance(threshold, (int, float)) or not math.isfinite(threshold) or not 0 < threshold < 1):
        raise ValueError("unsupported model contract")
    if set(metadata.get("definitions", {})) != set(AUTOMATA):
        raise ValueError("missing automaton definitions")
    if phase3 and metadata["architecture"] == "hybrid":
        normalization = metadata.get("normalization")
        if (not isinstance(normalization, dict)
                or any(not isinstance(normalization.get(k), list) or len(normalization[k]) != 3
                       or any(not isinstance(v, (int, float)) or not math.isfinite(v) for v in normalization[k])
                       for k in ("mean", "scale"))
                or any(v <= 0 for v in normalization["scale"])):
            raise ValueError("invalid training-fitted proportion normalization")
    for name in AUTOMATA:
        definition = canonical_definition(metadata["definitions"][name])
        if (definition["height"] != 20 or definition["width"] != 20
                or tuple(definition["states"]) != STATES[name]
                or metadata.get("state_maps", {}).get(name) != {s: i for i, s in enumerate(STATES[name])}
                or metadata.get("definition_hashes", {}).get(name) != definition_hash(definition)):
            raise ValueError("incompatible dimensions, state mapping or definition hash")
