# WP-B contracts

IR and execution-state shapes are checked against generated Pydantic JSON schemas at runtime. validate.ts evaluates the subset those schemas emit. Python remains responsible for model validators, semantic validation and execution checks. The live simulation adapter validates response shapes before applying frames.

parse.ts, clarification.ts, analysis.ts, context.ts and the full-state storage record are proposed CP0 envelopes. A/C/D have not published matching interfaces in this checkout. They require owner confirmation before production use. They do not replace the existing Q1–Q5 or storage APIs. storage.ts re-exports the existing legacy types for compatibility.

mocks.ts imports the same JSON fixtures exercised by Python. The mock simulation returns a fixed independent Rule 30 frame for exactly its documented request. It rejects other requests. sharedMocks supplies typed happy/error examples for parse, clarification, analysis, context and storage. No frontend cellular automaton engine is included.

Run the contract harness through `npm.cmd test -- src/contracts/contracts.test.ts`. Live adapters and fixed mock implementations have separate exports. The component's mock prop visibly identifies mock simulations. Production owner integration remains pending.
