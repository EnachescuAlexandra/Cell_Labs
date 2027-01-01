# WP-B IR contract

Status is proposed. Team ratification is pending.

The legacy AutomatonDefinition and its JSON serialization retain their original contract. `models.ir.normalize_legacy` creates a separate version-one IRDefinition without changing the source. Version-one payloads explicitly carry `ir_version=1`. Legacy `operator` normalizes to IR `op`. Mixing legacy rule keys with IR `when` and `do` is rejected through strict schemas.

Categorical execution supports grid2d and line1d, fixed and toroidal boundaries, Moore/Chebyshev and von Neumann/Manhattan radii 1–20. Dimensions retain the legacy 1–100 limit. Line1d requires height 1. Toroidal offsets retain multiplicity when several offsets map to a neighbor. Mapped self is excluded. Pattern offsets explicitly permit the center and use optional declared `pattern_padding` at fixed boundaries. Rule 30 declares zero padding.

Expressions use discriminated `kind` objects. AND and OR require one or more arguments. NOT requires exactly one. An absent/null condition is unconditional. Empty arrays are rejected. Quantifiers evaluate the multiset of neighbor values. `all` is true on an empty neighborhood. Expression depth is limited to 16. Pattern offsets are unique. Self comparisons currently support equality and inequality on declared string states.

Actions currently support ordered SetState only. Each action replaces the preceding categorical result, so the final action supplies the destination. Applicable rules pass their probability trials in declaration order. The highest priority among successful trials wins. Equal highest priorities with different final destinations raise a conflict. Identical destinations are accepted once. Numeric and agent actions, custom neighborhoods and stable_iterate remain unsupported and fail structural validation.

Synchronous evaluation reads a snapshot. async_scan reads the progressively updated copy in row-major order. async_random shuffles each coordinate exactly once and then updates the copy. A rule probability is in (0,1], with a required seed whenever stochastic rules or async_random are used. Seed zero is valid. Probability one consumes no random sample. An isolated Python Random instance carries its MT19937 state between calls, serialized as version, integer state list and optional Gaussian cache. Cross-Python-version reproducibility has not been validated.

ExecutionState is a temporary categorical state contract containing grid, rng_state and schedule_position. The latter counts completed generations. This subset has no agents, numeric fields or codec metadata. C's complete StateCodec contract remains pending. JSON serialization uses Pydantic and plain lists. Resuming uses the saved RNG state. No production StateCodec is supplied.

ReferenceStrategy implements step and capabilities. step_state and run_state are pure execution entry points. They do executable-state checks but do not replace C's semantic validation. The separate v2 router requires an injected C validation adapter. Missing integration returns 503. run_state permits 1–10000 generations and copies history frames independently.

Generated JSON Schemas live in schemas/. Regenerate them from IRDefinition.model_json_schema(by_alias=True) and ExecutionState.model_json_schema().

## Declarative fixtures

New fixtures live under backend/automata/ir because P1 intentionally scans top-level JSON files as legacy definitions. This layout adjustment preserves that caller's behavior.

SIR uses a threshold of one infected neighbor, followed by recovery after one infected generation. Recovered cells remain recovered. This is a simple discrete demonstration model. Forest Fire uses growth probability .1 and spontaneous ignition .01, seed zero, synchronous snapshot propagation with priority one, and unconditional FIRE to EMPTY. Zero probabilities are represented by omitting the corresponding rule. The voter fixture implements deterministic strict majority over radius-one Moore neighbors with tie keep. Its count enumeration assumes at most eight neighbors. It implements the roadmap's majority variant.
