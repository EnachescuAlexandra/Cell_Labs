# WP-B implementation report

This delivery is partial. D4's mandatory gate is unmet and Final has not started. Contract status remains proposed.

## Task status

| Task | Status | Implementation and remaining work |
| --- | --- | --- |
| B-D4-1 | PARTIAL | models/ir.py adds strict recursive categorical AST, priorities, probabilities, bounds and legacy normalization, with generated JSON schemas. Numeric/agent actions, numeric domain, custom offsets, stable_iterate and the complete C state contract remain unfinished. Empty when arrays are currently rejected. |
| B-D4-2 | PARTIAL | engine/dispatch.py supplies Strategy protocol, ReferenceStrategy, step_state and run_state. Synchronous, async scan/random, priorities and serialized RNG replay are tested. Legacy entry points preserve their existing implementation. Numeric/agent dispatch and unified runner integration remain unfinished. |
| B-D4-3 | DONE | automata/ir/rule_30.json supplies all eight patterns with zero fixed padding. test_engine_strategies.py checks the truth table, central trace, width 1/2/7, fixed/toroidal edges, independent Boolean oracle and invalid height. The shared reference engine executes the fixture. A separate elementary module would duplicate that evaluator. |
| B-D4-4 | PARTIAL | Forest Fire stochastic, deterministic SIR and deterministic majority Voter have declarative fixtures. SIR/Voter have independent one-step expectations and all three have replay checks. Additional probability edge cases and independent stochastic oracle coverage remain unfinished. |
| B-D4-5 | DEFERRED | Numeric operations, Sandpile and Diffusion remain unsupported. D4 mandatory gate has priority. |
| B-D4-6 | DEFERRED | Agent layer, conflict handling and Langton remain unsupported. D4 mandatory gate has priority. |
| B-D4-7 | PARTIAL | api/simulation.py supplies the six legacy routes, separate v2 next/run, IR catalog/load and capabilities. TestClient checks legacy execution, errors, history, and mock validator integration. Production mounting, full state init and C validator integration remain pending. Missing validator produces 503 explicitly. |
| B-D4-8 | PARTIAL | sim/SimulationPanel.tsx supplies categorical grid paint, reset, step, batch, playback, speed and history with request cancellation. Config/catalog editor, custom JSON editor, history toggle, advanced rendering, browser harness and live integration remain unfinished. |
| B-D4-9 | PARTIAL | contracts/ir.ts and simulation.ts describe the implemented categorical contracts and live client. Shared A/C/D parse/clarification/analysis/storage/context contracts and mock infrastructure remain unfinished. |
| B-D4-10 | PARTIAL | Independent Rule 30 oracle, legacy differential tests, reproducibility, immutability, conflict, priority, bounds and API/UI checks added. Full numeric/agent/AST/model negative coverage and cross-language fixture validation remain unfinished. |
| B-F-1 | DEFERRED | Traffic and stochastic SIR await the D4 gate. |
| B-F-2 | DEFERRED | Predator–Prey and Schelling await the D4 gate. |
| B-F-3 | DEFERRED | Sand and Ecosystem await prior Final targets. |
| B-F-4 | DEFERRED | Advanced numeric/agent configuration awaits engine capabilities. |
| B-F-5 | DEFERRED | Advanced freeze awaits implementation and integration. |

## Verification

Commands ran from the repository root unless identified as frontend commands. The existing .venv was reused. No existing tests were deleted, weakened or given new skips.

| Check | Actual result |
| --- | --- |
| `.venv/Scripts/python.exe -m pip check` | Exit 0, no broken requirements |
| Baseline full pytest, no cache provider, backend/.test-tmp | Exit 1, two collection errors because test_ml_experiment.py and test_ml_phase3.py import unavailable Torch |
| Baseline pytest excluding those two modules | Exit 1, 369 passed and four test_ml_api.py failures associated with unavailable runtime |
| Focused initial model/engine/API checks | Exit 0, 42 passed |
| Final pytest excluding test_ml_experiment.py, test_ml_phase3.py and test_ml_api.py | Exit 0, 385 passed in 38.48s |
| `npm.cmd ci --cache .npm-cache`, frontend | Exit 0 after sandbox escalation. Lockfile unchanged. Installer reported three dependency vulnerabilities, two high and one critical. Dependencies were not upgraded as part of this delivery. |
| `npm.cmd run typecheck`, frontend | Exit 0 |
| `npm.cmd run build`, frontend | Exit 0 after sandbox escalation, Vite 39 modules transformed |
| `npm.cmd test`, frontend | Exit 1, 24 passed and one existing NeuralNetwork test timeout at 5000ms |
| `npm.cmd test -- --maxWorkers=1`, frontend | Exit 1, 22 passed and three existing NeuralNetwork test timeouts at 5000ms |
| `npm.cmd test -- src/sim/SimulationPanel.test.tsx --maxWorkers=1`, frontend | Exit 0, three passed |
| `npm.cmd test -- --maxWorkers=1 --testTimeout=20000`, frontend | Exit 0, all five files and 25 tests passed. This command increases the timeout without changing tests or configuration. |

The final Python command was `.venv/Scripts/python.exe -B -m pytest -p no:cacheprovider --basetemp=backend/.test-tmp -q --ignore=backend/tests/test_ml_experiment.py --ignore=backend/tests/test_ml_phase3.py --ignore=backend/tests/test_ml_api.py`.

An initial root-level Rule 30 fixture caused the existing P1 dataset test to treat IR as legacy. Moving new fixtures into automata/ir restored regression compatibility without changing P1 code or its tests. The initial Voter expectation had an incorrect top-middle cell. Counting its three A and two B neighbors corrected the independent expectation before committing.

New route execution was tested using a FastAPI TestClient with a mock semantic validator. There has been no production live integration verification. Build success compiles the new component, while the application's existing entry point retains its shell. The UI currently always requests history. The supplied live client assumes the backend response matches its TypeScript interface and lacks runtime schema validation.

## Files and presentation notes

models/ir.py contains the recursive models and adapter. normalize_legacy converts every legacy neighbor condition into a count expression, combining those expressions with AND. It creates fresh models and preserves the legacy wire format.

engine/dispatch.py separates expression evaluation from neighborhood enumeration and stepping. coordinates produces boundary-aware neighbor positions. evaluate recursively interprets the AST. ReferenceStrategy.step reads either a frozen snapshot or the progressively updated work grid according to policy, resolves probabilities and priorities, and returns a fresh execution state. run_state repeats stepping and copies retained frames independently.

automata/ir contains Rule 30, SIR, stochastic Forest Fire and Voter examples. tests/test_engine_strategies.py and test_simulation_api.py verify the engine and router respectively. Existing models, engine, storage, datasets, ML, validators and application mounting files have not been edited.

frontend/src/contracts contains the implemented typed IR, state and simulation client. frontend/src/sim contains the exported component, scoped stylesheet and three component tests. docs/wp-b contains proposed contracts, integration instructions, capability matrix, schemas and this report. P1_REQUIREMENTS.md remains untracked by user agreement.

SimulationPanel delegates every transition to its supplied client. It keeps whole frames so continuing from a historical state retains the RNG checkpoint. Reset aborts requests, and an identity check prevents late responses from being applied to the new trajectory.

## Git and handoff

Base main and locally recorded origin/main both pointed to 3b97ed6 before work. Branch feature/d4-wp-b was created with user approval. Local implementation commits are fe856ed, `feat(wp-b): add proposed categorical IR and reference Rule 30 execution`, and 090684c, `feat(wp-b): add simulation router typed panel and declarative fixtures`. This report is committed separately.

No Final branch has been created. No push, PR, merge, rebase or remote update was performed. D mounts the router and panel using INTEGRATION.md. C supplies semantic validation and confirms the complete-state/codec interface. A/C/D published contract integration remains unverified. Independent implementation gaps in the task table remain open and are not blocked solely by those external integrations.
