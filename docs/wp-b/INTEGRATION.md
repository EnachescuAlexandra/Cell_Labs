# WP-B integration

Status is proposed. The application shell currently retains its existing mounts.

D can import `router` from `app.api.simulation` and call `app.include_router(router)` after removing the six corresponding discovery/validation/simulation handlers from main.py. Preserve the existing exception handlers. Health, ML, questions, compression and storage remain owned by their existing modules. Mounting both sets of handlers would register duplicate routes.

For complete-state execution, use `create_router(validate_state=adapter)` instead. C supplies an adapter accepting IRDefinition and ExecutionState and raising ValueError when semantic validation fails. This temporary interface needs confirmation against C's final codec contract. Without the adapter, v2 execution returns 503. Tests use an explicitly named mock validator. They do not establish production semantic validation.

The legacy catalog contains the original five definitions. Legacy run-all executes the original four. The proposed endpoint `/api/v2/automata/rule_30` loads the separate IR fixture. `/api/v2/simulations/capabilities` reports execution support and whether the semantic adapter exists. POST v2 next/run accepts automaton, state, generations and retain_history and returns complete categorical state/history.

Run the router tests from the root with `.venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q backend/tests/test_simulation_api.py`. Production mounting and live UI integration remain pending D's work.

D can import `SimulationPanel` from `frontend/src/sim/SimulationPanel` and supply `config` containing an IR automaton and initial_state. The optional client implements SimulationClient, and mock=true visibly labels a supplied mock. onStateChange supplies the current complete categorical frame for C's active context adapter. The live client uses the proposed v2 route. The component supports paint, reset, step, batch execution, playback, speed and history navigation. It aborts requests on reset or replacement configuration and discards stale results. Editing starts a fresh trajectory. Stepping from an older frame truncates the later trajectory. Integration into the application shell remains pending.

The panel is currently driven by props. A catalog/configuration editor, numeric/agent rendering, independent browser harness and optional history controls remain unfinished. The frontend contracts currently cover categorical IR and simulation only. A/C/D parse, clarification, analysis and storage mocks remain pending their published schemas.
