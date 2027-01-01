# WP-B IR contract

Status is proposed. Team ratification and C's production StateCodec integration remain pending.

## Compatibility and structure

Legacy AutomatonDefinition, wire aliases, fixtures and entry points retain their contracts. normalize_legacy creates a separate version-one IRDefinition without changing its source. Legacy operator becomes IR op. Extra keys and mixed legacy/IR rule syntaxes are rejected. Numeric cells remain numbers. Categorical definitions require at least two unique declared string states. Numeric definitions may declare an empty categorical state list.

AND/OR require one or more arguments, NOT exactly one. Absent/null/empty when is unconditional. Empty arrays/objects normalize to null. Canonical exported schemas describe the normalized representation. CountCond supports all six comparators and extended neighborhoods. SelfCond compares declared categorical values or finite numbers according to the domain. Quantifiers evaluate the neighbor multiset, with all true on an empty multiset. Depth is bounded to 16. Pattern offsets are bounded and unique, with explicit center permitted.

Grid dimensions are 1–100. line1d requires height 1. Moore uses Chebyshev radius and von Neumann Manhattan radius, 1–20. Custom integer offsets lie within ±20 and exclude duplicates and center. Fixed neighbors outside the grid are omitted. Toroidal categorical neighbors retain offset multiplicity while excluding mapped self. Patterns wrap or use declared pattern_padding. Rule 30 declares zero fixed padding.

## Evaluation and RNG

Synchronous categorical stepping reads a snapshot. async_scan reads the progressively updated work copy in row-major order. async_random shuffles each coordinate once. Agent async policies visit each initial agent once, ordered by row, column and ID or shuffled. Shared run_steps drives legacy and full-state runners without I/O.

Rules match source, expression and agent_kind. Probability trials occur in declaration order among matching rules. The highest priority among successful trials wins. Equal highest priorities may share an identical final categorical destination. Other actions must have identical ordered effect lists to be deduplicated and executed once. Incompatible effects raise a conflict. Self numeric actions execute in order. Neighbor additions aggregate once. SetState after forward agent movement and multiple forward moves per rule are unsupported.

Probability is in (0,1]. Zero is represented by omitting the rule. Random rules, async_random and random movement conflicts require rng.seed. Seed zero is valid. Probability one consumes no draw. RNG instances are isolated. JSON rng_state contains Python Random's version, integer state list and optional Gaussian cache. Restoring it preserves step/batch and checkpoint replay. Cross-Python-version reproducibility is unverified. No pickle or global RNG is used.

## Numeric semantics

NumericDomain selects integer or finite float, optional bounds and clamp. Input must already satisfy the domain. Output clamping happens after effects aggregate. Integer domains reject fractional results. Named numeric fields are dimension-checked and preserved as auxiliary state. The currently supported numeric target layer is the grid.

NumericOp supports ordered self add/sub/set/avg/redistribute. Neighbor and named-direction targets support additive add/sub. Other combinations raise unsupported errors. avg's value is alpha in [0,1], with new=(1-alpha)*self+alpha*mean(snapshot neighbors). No neighbors keeps self. Fixed boundaries omit missing neighbors and need not conserve mass. Regular toroidal diffusion conserves mass without clamping within 1e-12 in tests. Float arithmetic is a proposed contract.

redistribute subtracts value times the number of offsets and adds value along valid offsets. Fixed exterior is a sink. Toroidal redistribution retains physical offset multiplicity including mapped self, preserving mass on small tori. Sandpile uses four cardinal offsets, threshold >=4 and unit redistribution. stable_iterate executes bounded deterministic redistribution rounds until no rule is eligible. One generation means full stabilization. Exhausting max_iterations raises a clear limit error. Equality of an unstable toroidal grid is insufficient for convergence. Numeric async, stochastic stabilization and mixed numeric/agent actions are unsupported.

## Agents and occupancy

Agent IDs and positions are unique and stable. Directions N/E/S/W correspond to decreasing row, increasing column, increasing row and decreasing column. kind, row, col, direction and JSON vars form a separate layer. Move turns before forward displacement. step=0 supports rotation. Fixed out-of-bounds movement stays and preserves the new direction. Toroidal destinations wrap.

Synchronous agents read snapshot rules and form intents. SetState writes the original agent cell before forward movement. Destinations occupied at the start are blocked, including swaps and cycles. For competition over an initially empty cell, forbid leaves all competitors in place, priority chooses the lexicographically smallest ID, and random draws from sorted IDs using saved RNG. Async movement checks current occupancy after each visited agent. Its scheduler order resolves access to newly vacated cells. Output agent ordering is by ID. Movement-conflict settings govern simultaneous contests. There is no overlap.

Langton's Ant is declarative. White rotates right, toggles black, then advances. Black rotates left, toggles white, then advances. Interact eat/convert/spawn/die are represented structurally and rejected explicitly by the current D4 strategy. Numeric-agent combinations and agent stable_iterate are unsupported.

## Complete state and API

ExecutionState contains grid, agents, numeric_fields, rng_state and schedule_position. The latter counts completed generations. Grids and fields are finite and rectangular. Agent JSON variables and RNG values are finite. C must confirm this proposed complete-state interface and metadata/versioning before production integration. No production StateCodec is supplied.

initial_state initializes definition agents. step_state checks executable state and returns one generation. run_state permits 1–10000 generations and optional independent history including generation zero. Errors leave the caller's state untouched.

The v2 router supplies catalog, load, init, next, run and capabilities, requiring C's semantic adapter for execution. Missing integration returns 503. Legacy validation delegates to the existing C service. Generated JSON schemas and Python drift tests live under schemas/ and test_wp_b_extended.py. Frontend contracts validate the emitted schema subset while Python retains model validators and semantic checks.

## Declarative fixtures

New fixtures live under backend/automata/ir because P1 scans top-level JSON files as legacy definitions. SIR uses an infected-neighbor threshold of one, recovery after one infected generation and absorbing R. It is a discrete demonstration model. Forest Fire uses growth .1, spontaneous ignition .01, seed zero, snapshot propagation with priority one and FIRE to EMPTY. Voter implements strict majority over radius-one Moore neighbors with tie keep. Its count enumeration assumes at most eight neighbors. Variants remain within their original family counts.
