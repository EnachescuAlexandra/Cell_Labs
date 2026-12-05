# Captured P2 Phase 1 user request — 2026-12-05

Assistant: Codex (OpenAI). Owner: P2 contributor (personal name not supplied).
Source: user message in the current Codex conversation, copied below verbatim.
This is a captured request, not a full client conversation export. The prior audit,
assistant/tool exchanges and original complete client export are not reproduced
here. A factual implementation summary is registered in `docs/AI_Interactions.md`.

---

## P2 – Phase 1: Dataset validation and phenomenon prediction pilot

Proceed with the first implementation phase based on the previous P1 audit.

I am responsible for P2 (Neural Network) on the feature/nn-experiment branch.

The professor suggested training a neural network to predict whether a future phenomenon occurs directly from the initial configuration, without running the simulator at inference time. We want to evaluate the experiment on two different cellular automata.

### Constraints

- Reuse the existing P1 dataset generator, archive loader, state mapping and simulator.
- Do not rewrite or duplicate P1's implementation.
- Do not modify unrelated P1, P3, P4, API or frontend functionality.
- Keep P2-specific code in separate ML modules.
- Do not commit or push yet.
- Follow the existing project architecture and coding conventions.
- Document decisions and preserve the AI interaction history according to the project requirements.

### Tasks

1. Inspect the existing P1 generation commands and run the relevant existing dataset and representation tests. Report any failures before proceeding.
2. Implement a small, isolated P2 preprocessing module that derives fixed-point stabilization labels from complete P1 trajectories.

Define the target as:

label = 1 if there exists a generation t, with 0 <= t <= N, such that G(t) equals G(t+1).

Otherwise label = 0, provided the history contains enough generations to establish the result within the selected horizon.

Require histories through G(N+1). Do not confuse a periodic oscillator with a fixed point.

3. Add unit tests for:
   - Game of Life block.
   - Blinker oscillator.
   - Stabilization at generation zero.
   - Stabilization exactly at the horizon.
   - Insufficient trajectory history.
   - Preservation of original trajectory splits.
4. Run a small exploratory dataset-generation pilot using P1's existing infrastructure.

Start with Game of Life and Crystal Growth, using 20x20 grids, reproducible seeds, several initial densities and prediction horizons of 5, 10 and 20 generations.

Keep the pilot computationally inexpensive. Benchmark generation speed before scaling.

5. Measure and report:
   - Positive and negative label counts.
   - Class distributions per automaton, density and horizon.
   - Number of independent trajectories.
   - Dataset generation time and storage requirements.
   - Potential class imbalance, trivial prediction shortcuts and duplicate configurations.
6. Determine whether Crystal Growth provides a meaningful prediction task. If necessary, evaluate a small pilot for Brian's Brain or Cyclic Cellular Automaton instead.
7. Recommend two suitable automata, a final prediction horizon or horizon distribution, and a scientifically meaningful dataset configuration.
8. Propose the next P2 implementation phase, including a small CNN architecture, training, baselines, evaluation, checkpoint saving and inference without simulation.

Do not implement the neural network yet. First establish that the experiment and data are suitable.

At the end, report:

- Files created or modified.
- Exact commands executed.
- Test results.
- Actual pilot statistics.
- Recommended final experiment.
- Any blockers or required coordination with P1.

Do not fabricate results or claim successful execution without evidence.
