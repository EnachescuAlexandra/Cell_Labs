# WP-B implementation report

All independent WP-B D4 implementation work has been completed and tested. Production C/D integration and CP3 completion remain unverified, so the complete team integration gate is pending. Contracts are proposed. Final has not started because section 5 of P1_REQUIREMENTS.md places it after D4 and CP3. No ownership-bound integration files were modified.

The requested CelLab_WP_B_Tasks_Codex.md is absent from this checkout. This continuation uses the previously authorized P1_REQUIREMENTS.md specification read for the existing commits.

## Task status

| Task | Status | Delivery and verification |
| --- | --- | --- |
| B-D4-1 | DONE in WP-B scope | Strict recursive IR, legacy normalization, discriminated actions, numeric domain, custom/radius neighborhoods, agent identities, full-state contract and generated schemas. Invalid/unsupported combinations fail explicitly. C codec/semantic contract ratification remains pending. |
| B-D4-2 | DONE in WP-B scope | Feature-based reference dispatch, separated evaluation/neighborhood/numeric/agent effects, shared run_steps orchestration, synchronous and async policies, priorities, effects/conflicts and bounded stabilization. Legacy entry points and serialization remain compatible. |
| B-D4-3 | DONE | All eight declarative Rule 30 patterns, zero fixed padding, independent Boolean/table oracles, width 1/2/7 and toroidal/fixed edges. |
| B-D4-4 | DONE | Stochastic Fire, deterministic SIR and majority Voter fixtures. Independent RNG/grid oracles, p=1, omitted p=0, invalid p=0, no eligibility, saved-state/batch/step replay, global RNG isolation. |
| B-D4-5 | DONE | Integer Sandpile and finite-float Diffusion. Independent serial toppling oracle, center/corner sinks, cascade, bounded torus, conservation tolerance, isolated cell, ordered numeric effects, domain and aggregate clamp checks. Float semantics remain proposed pending team ratification. |
| B-D4-6 | DONE | Declarative Langton, 12-step independent trace for each update policy, fixed/toroidal movement, turn/toggle/forward order, conservative occupancy, deterministic and seeded conflicts, replay and complete-state identity. |
| B-D4-7 | DONE in WP-B scope | Separate legacy/v2 router, C adapter protocol, catalog/load/init/next/run/capabilities and legacy run-all. Missing C adapter explicitly blocks production full-state operations. Live loopback harness checks real engine replay with mock semantic validation. Production mount remains pending D. |
| B-D4-8 | DONE in WP-B scope | Configuration workspace and catalog, JSON editing, dimensions/boundary/neighborhood/policy/seed, numeric painting, state colors/legend, agent overlays, batch/step/playback/history, request cancellation and branching. Component tests plus separate live Vite serving harness. Production shell mounting remains pending D. |
| B-D4-9 | DONE in WP-B scope | Complete TS IR/state/action/capability interfaces, legacy type exports, proposed parse/clarification/analysis/storage/context interfaces and typed shared mocks. Python and TS consume common fixture JSON, with runtime schema checks and Python schema drift tests. A/C/D production contracts remain pending owner confirmation. |
| B-D4-10 | DONE in WP-B scope | Independent numeric, agent, stochastic, Rule 30 and grid oracles, legacy differential tests, invalid states/AST/limits, effects, reproducibility, API/UI and real HTTP checks. Existing suites retained. Optional Torch/model suites remain unavailable. |
| B-F-1 | BLOCKED at stage gate | Traffic and stochastic SIR await D4/CP3 integration confirmation. |
| B-F-2 | BLOCKED at stage gate | Predator–Prey and Schelling await D4/CP3 integration confirmation. |
| B-F-3 | DEFERRED stretch | Falling Sand and Ecosystem follow the prior Final targets. |
| B-F-4 | BLOCKED at stage gate | Advanced Final configuration follows its execution models. D4 JSON editing already accepts complete numeric and agent definitions. |
| B-F-5 | BLOCKED at stage gate | Final freeze follows implementation and integration. |

DONE in WP-B scope records the implemented and tested owner deliverable. It does not assert production integration, semantic-validator coverage or a ratified codec contract.

## Actual verification

Commands ran from the repository root unless identified as frontend commands. The existing .venv and locked frontend dependencies were reused. No existing tests were deleted, weakened or given new skips.

| Check | Actual result |
| --- | --- |
| Initial pip check | Exit 0, no broken requirements |
| Original full Python baseline | Exit 1, two collection errors from missing Torch in test_ml_experiment.py and test_ml_phase3.py |
| Original baseline excluding those two | Exit 1, 369 passed and four unavailable-runtime test_ml_api.py failures |
| Prior delivery available Python suite | Exit 0, 385 passed |
| Final available Python suite | Exit 0, 421 passed in 10.39s |
| Focused extended engine tests before final RNG-negative additions | Exit 0, 32 passed. Three final RNG-negative cases also pass in the full suite |
| Full frontend suite | Exit 0, seven files and 34 tests passed in 29.32s |
| Available ML API cases, checked separately | Exit 0, 17 passed and four known unavailable-runtime cases deselected |
| Final focused frontend contracts and simulation checks | Exit 0, three files and 12 tests passed after final schema/mock changes |
| TypeScript typecheck | Exit 0 |
| Production Vite build | Exit 0, 39 modules transformed |
| Isolated real HTTP backend harness | Exit 0 within pytest. Catalog, init, next, run and replay verified for Rule 30, Fire, Sandpile, Diffusion and Langton. The server stops in finally. |
| Live Vite harness serving | Exit 0. sim.html and four component/contract modules served over loopback HTTP. The temporary Node process was stopped. |

The available Python command is `.venv/Scripts/python.exe -B -m pytest -p no:cacheprovider --basetemp=backend/.test-tmp -q --ignore=backend/tests/test_ml_experiment.py --ignore=backend/tests/test_ml_phase3.py --ignore=backend/tests/test_ml_api.py`.

The additional ML API command was `.venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q backend/tests/test_ml_api.py -k "not capabilities_and_real_saved_results and not predict_uses_cached_service_and_never_verifies and not router_prediction_in_fresh_process_imports_no_simulator"`. Together with the main available suite, 438 available Python cases passed. The two Torch-dependent modules remain uncollectable and four unavailable-runtime cases remain separately identified.

Frontend regression command from frontend is `npm.cmd test -- --maxWorkers=1 --testTimeout=20000`. The command-line timeout addresses existing NeuralNetwork test timeouts observed in the earlier delivery. Tests and configuration were not modified to increase it. `npm.cmd run build` includes TypeScript compilation. Isolated harness modules were also fetched through Vite. There was no manual visual browser review.

## Semantics, limits and compatibility

See IR_CONTRACT.md for exact rule/action ordering, numeric clamping, RNG, occupancy and boundary semantics. Fixed Sandpile uses sink boundaries. One stable_iterate generation means full bounded stabilization, and limit exhaustion raises an explicit error. Diffusion uses finite float snapshot averaging with alpha=.25 in its fixture, omitted fixed exterior and regular toroidal conservation within 1e-12. Its numeric contract remains proposed.

Simultaneous agent movement rejects occupied destinations, including swaps and cycles. Conflict priority uses stable ID order. Random conflicts use saved RNG. Async policies resolve occupancy in scheduler order. Numeric fields are typed, dimension-checked and preserved as auxiliary state, while supported numeric actions target the grid. Interact is structurally modeled and explicitly unsupported by the D4 executor. Other unsupported combinations appear in capabilities and raise errors.

New IR fixtures remain under backend/automata/ir because P1 scans top-level JSON files as legacy definitions. Existing legacy fixtures, storage payloads, P1 data, ML code, analysis, validators and production mounting files retain their existing code. The only modified legacy engine file is B-owned runner.py, whose generation loop now delegates to the shared I/O-free runner. Its legacy validation and result format remain compatible.

Ten of fifteen roadmap families have execution coverage, with stochastic variants counted within the same family. Game of Life is extra. CAPABILITIES.md contains the full family matrix.

## Files and presentation notes

models/ir.py defines the AST, actions, numeric domain and agent contract. normalize_legacy creates a fresh IR using AND-combined count conditions. models/execution_state.py defines the proposed complete-state interface and checks finite rectangular fields, agent identity/occupancy and RNG metadata. This is a type/validation contract, not C's production StateCodec.

engine/dispatch.py selects execution from the numeric domain, agent layer and action types. evaluate interprets expressions and coordinates enumerates neighborhoods. select_rule resolves conditions, probabilities, priorities and duplicate effects. numeric.py accumulates incoming numeric effects and applies output domain checks after aggregation. It bounds stabilization. agent.py forms movement intents and resolves destination conflicts while preserving stable identities. history.py shares generation orchestration between legacy runner.py and full-state run_state.

api/simulation.py supplies the router and adapter protocol. api/simulation_harness.py provides an isolated app with explicit mock semantic validation. Existing main.py is untouched. Test modules test_wp_b_extended.py and test_wp_b_live.py add independent numeric/agent/stochastic oracles, schema drift and real HTTP checks. Existing test_engine_strategies.py and test_simulation_api.py remain in place.

frontend/src/contracts contains complete implemented interfaces, generated-schema validation, fixed Python JSON fixtures and shared A/C/D mock transports. The mock simulation returns a fixed Rule 30 frame and rejects scenarios beyond its documented fixture. It contains no transition engine. SimulationWorkspace edits configuration and loads the catalog. SimulationPanel retains complete checkpoints, renders numeric/agent state and cancels stale requests. Configuration changes and paint begin a new trajectory. History-disabled batches retain only the server's final checkpoint. SimulationPanel.test.tsx, SimulationWorkspace.test.tsx and contracts.test.ts exercise the owner deliverables. sim.html and sim/harness.tsx supply a separate browser entry point.

INTEGRATION.md gives exact C adapter and D mount instructions and harness commands. Schemas describe canonical normalized JSON and are checked against Pydantic output. Parse/clarification/full-state analysis/context/storage envelopes are explicitly proposed until their owners publish confirmed schemas. Existing legacy types are re-exported for consumers.

## Git and pending integration

Work continues on feature/d4-wp-b from verified local main 3b97ed6. Prior commits are fe856ed, 090684c and fffc46c. New implementation commits are b08098d, `feat(wp-b): execute numeric and agent IR with replayable full-state API`, and c3dcb44, `feat(wp-b): configure simulations and provide shared contracts and mocks`. The final regression freeze is 48f86da, `test(wp-b): freeze D4 state validation and reproducibility checks`. This report is committed separately.

Only P1_REQUIREMENTS.md is intentionally left untracked. No push, PR, merge, rebase or remote update was performed. There is no confirmed CP3 completion or C/D production integration in this checkout, and no Final branch has been created. The remaining production steps require those owners' validator, codec/contract confirmation and shell mounts, as detailed in INTEGRATION.md. The isolated harness does not substitute for that integration.
