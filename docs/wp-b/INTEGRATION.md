# WP-B integration

All contracts are proposed. Existing production mounting files are owned by D and remain unchanged.

## Production integration by D and C

D imports create_router from app.api.simulation and mounts app.include_router(create_router(validate_state=C_adapter)) after removing its six matching discovery/validation/simulation handlers. Preserve the existing HTTP exception handlers. Health, ML, questions, compression and storage retain their owners. Avoid registering both sets of matching routes.

C's adapter accepts IRDefinition and ExecutionState and raises ValueError on semantic rejection. Missing adapter returns 503 for v2 initialization and execution. Legacy validation delegates to C's existing validation_service. The current proposed state interface includes grid, agents, numeric_fields, rng_state and schedule_position. C's final codec contract and global semantic validator have not been integrated or claimed as ratified.

The legacy catalog retains the original five definitions and run-all the original four. The v2 catalog includes normalized legacy definitions plus Rule 30, SIR, seeded Forest Fire, majority Voter, Sandpile, Diffusion and Langton. The endpoints supply load, init, next, run and capabilities. init accepts automaton and initial_state. next/run accept automaton, complete state, generations and retain_history. next forces one generation. Responses retain every state layer.

D imports SimulationWorkspace from frontend/src/sim/SimulationWorkspace for a catalog and configuration editor, or SimulationPanel for a supplied configuration. Optional SimulationClient and CatalogClient props provide integration points. SimulationPanel's onStateChange supplies the whole selected frame for C's active-context adapter. The live client validates response structure against generated JSON schemas. A/C/D mocks are provisional transports documented in frontend/src/contracts/README.md.

## Isolated live harness

Run these commands from the repository root in separate terminals.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.api.simulation_harness:app --app-dir backend --host 127.0.0.1 --port 8000
cd frontend
npm.cmd run dev
```

Open http://127.0.0.1:5173/sim.html. The harness explicitly identifies mock semantic validation and uses the real Python reference engine. Its API identity endpoint is /api/wp-b/harness. This is separate from the team application entry point. Production C validation and D shell integration remain pending. The harness supplies no production StateCodec.

The live test binds an ephemeral loopback port, starts this ASGI app, checks catalog/init/next/run and checkpoint replay, then stops the server. It covers Rule 30, stochastic Fire, Sandpile, Diffusion and Langton. Python tests exercised real HTTP. Browser interactions were exercised through component tests and the independently served Vite harness, without claiming a manual visual browser review.

## Configuration and semantics

SimulationWorkspace offers catalog selection, dimensions, boundary, neighborhood, supported policies, seed and JSON editing. JSON provides expression/action parameters, thresholds, probabilities, numeric domains and agent definitions. SimulationPanel displays state colors, numeric values and agent directions, with paint, reset, step/batch, playback/speed, history retention and navigation. Numeric editing enforces the declared domain. Resizing cannot strand an agent outside the grid. Applying configuration starts a new trajectory and cancels stale execution.

The full-state runner makes independent history frames. Stepping from an old frame branches and truncates its future. Disabling history retains only the server's final checkpoint and never invents intermediate frames. Reset, configuration changes and unmount abort pending requests. Mocks are visibly labeled and fixed to documented examples. Python computes all transitions.

Final work is gated by D4 and CP3 in section 5 of P1_REQUIREMENTS.md. The WP-B isolated D4 implementation is tested. Production C/D integration and CP3 completion have no confirmation in this checkout, so that gate is recorded as pending.
