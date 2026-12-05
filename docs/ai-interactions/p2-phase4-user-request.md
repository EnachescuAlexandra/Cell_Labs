# CellLab P2 – Phase 4: Neural Network GUI Integration

Continue on `feature/nn-experiment` after the successful completion of Phase 3.

Integrate the validated neural network experiment into the existing CellLab FastAPI backend and React frontend.

## 1. Existing implementation

Phase 3 is complete and verified.

The selected model is:

- Architecture: Hybrid CNN.
- Trainable parameters: 10,497.
- Training seed: 42.
- Classification threshold: 0.60.
- Supported automata: Game of Life and Brian's Brain.
- Supported grid dimensions: 20×20.
- Prediction horizon: N=20.
- Checkpoint: `backend/p2/runs/phase3/selected/model.pt`.
- Prediction service: `backend/app/ml/service.py`, using `PredictionService`.
- Experimental results loader: `load_experiment_results()`.
- Detailed report: `backend/p2/results/phase3/REPORT.md`.

The selected checkpoint loads without retraining and has been verified to perform inference without importing or executing the simulation engine.

The complete backend suite currently passes 229 tests.

Reuse these existing components rather than implementing a new ML pipeline.

## 2. Constraints

- Inspect the existing FastAPI and React architecture before modifying anything.
- Integrate into the existing application; do not create a separate frontend or application.
- Preserve the existing visual style and navigation.
- Preserve all Phase 1, Phase 2 and Phase 3 experiments and artifacts.
- Do not retrain the neural network.
- Do not change the selected architecture, seed or classification threshold.
- Do not tune against the already evaluated confirmatory test cohort.
- Do not modify the simulation engine or P1 dataset and representation functionality.
- Do not modify P4 compression.
- Inspect existing P3 functionality before integrating exact verification.
- Do not duplicate or compete with the general Q1–Q5 implementation.
- Minimize changes to shared application files.
- Keep P2-specific logic modular.
- Do not implement RL, new automata or additional prediction targets.
- Do not claim support for arbitrary grid dimensions, horizons or custom automaton rules.
- Do not introduce external AI services or runtime agent calls.
- Do not fabricate predictions, experimental results or performance metrics.
- Do not commit or push yet.

## 3. Backend API

Create a dedicated ML router following the existing FastAPI conventions.

Provide endpoints for:

### Model capabilities

Return:

- Model version.
- Architecture.
- Parameter count.
- Supported automata.
- Supported grid dimensions.
- Supported prediction horizon.
- Classification threshold.
- Model availability.
- Probability calibration status.

### Neural network prediction

Accept a compatible automaton identifier and an initial grid.

Reuse `PredictionService` for compatibility validation and inference.

Return:

- Predicted stabilization label.
- Estimated probability of stabilization.
- Classification threshold.
- Prediction horizon.
- Model version.
- Automaton identity.
- Compatibility status.

Inference must use only G0 and automaton identity, including initial-state statistics derived exclusively from G0.

Inference must not execute the simulator.

Load the checkpoint efficiently and avoid reloading it for every prediction.

Use clear API errors for invalid inputs, incompatible automaton definitions, unsupported dimensions and missing model artifacts.

The rest of the CellLab application must remain usable when the optional ML checkpoint or ML dependencies are unavailable.

### Experimental results

Expose actual saved experiment results using `load_experiment_results()`.

Do not recalculate or hardcode metrics unnecessarily.

### Exact verification

Keep exact verification separate from neural network prediction.

If P3's Q2 implementation is available and compatible, reuse it.

Otherwise, implement only a minimal isolated adapter around the existing simulation functionality for verifying this specific N=20 prediction target.

Do not implement a competing general Q2 subsystem.

Preserve the exact label semantics, including verification through G21.

When stabilization occurs, return:

- Exact stabilization result.
- First fixed-point generation.
- Stable configuration.

When no stabilization occurs within N=20, report that explicitly.

Do not claim that the automaton will never stabilize.

## 4. Frontend: Neural Network section

Add a dedicated Neural Network or ML Experiment section to the existing React application.

Reuse existing components, grid rendering, color mappings and design conventions wherever possible.

The interface should contain the following areas.

### A. Initial configuration

Allow the user to:

- Select Game of Life or Brian's Brain.
- Visualize a 20×20 initial grid.
- Edit the grid using the existing grid editor, if available.
- Generate a compatible random initial configuration using existing functionality.
- Load a small set of reproducible demonstration examples.
- Reuse the initial grid from the simulation workflow when compatible.

Show the state legend for the selected automaton.

Use the actual state mappings rather than hardcoded assumptions.

Allow unsupported automata or grid dimensions to remain available in the normal simulator, but clearly explain why they cannot be used with the current trained model.

The ML prediction horizon is fixed at N=20. Do not expose an adjustable horizon that the model does not support.

### B. Neural network prediction

Provide a clearly visible action:

`Predict with Neural Network`

Display:

- Predicted result: stabilization expected or not expected within 20 generations.
- Estimated probability of stabilization.
- Classification threshold.
- Model architecture and version.
- Supported horizon.

Clearly indicate that the prediction was generated without executing the simulator.

Do not describe uncalibrated model probabilities as guaranteed confidence or empirical success probabilities.

Handle loading, unavailable-model and error states.

Clear or invalidate stale predictions when the initial grid or automaton changes.

### C. Exact verification

Provide a separate action:

`Verify with Simulator`

Display:

- Actual stabilization result.
- First fixed-point generation, when available.
- Whether the NN prediction matches the exact result.
- The stable configuration, when found.

Use the same initial grid that was used for the prediction.

Make the distinction between estimated prediction and exact simulation visually clear.

Allow both successful and unsuccessful NN predictions to be demonstrated.

Do not automatically run exact verification as part of the prediction operation.

## 5. Experimental results dashboard

Add a compact but informative experimental results view.

Use actual Phase 2 and Phase 3 artifacts.

Include:

- Dataset size and number of independent trajectories.
- Supported automata.
- Prediction target and horizon.
- Selected model architecture.
- Trainable parameter count.
- Comparison of the four neural network architectures.
- Comparison with the statistical baselines.
- Validation and confirmatory test metrics, clearly distinguished.
- Accuracy, precision, recall, binary F1, macro F1 and balanced accuracy.
- Confusion matrix for the selected checkpoint.
- Performance separately for Game of Life and Brian's Brain.
- Training and validation learning curves.
- Inference timing with its measurement limitations.
- Scientific limitations.

Clearly distinguish:

- The selected seed-42 checkpoint results.
- Mean results across the three training seeds.
- Phase 2 results.
- Phase 3 results.
- Validation results.
- Confirmatory test results.

Do not mix metrics from different datasets without labeling them.

Display the documented finding that the hybrid CNN does not establish a statistically reliable advantage over the initial-state-proportion baseline.

Include the weak Brian's Brain activity 0.10 recall and the fact that probabilities are uncalibrated.

Avoid excessive visual complexity. The dashboard should remain suitable for a short academic demonstration.

## 6. Demonstration examples

Provide reproducible example configurations covering both automata.

Where available, include:

- A correct positive prediction.
- A correct negative prediction.
- A false positive or false negative.
- A configuration that actually stabilizes.
- A configuration that does not stabilize within N=20.

Use actual model inference and independent exact verification.

Do not hardcode the prediction results.

Clearly label curated examples as demonstration examples, not as an unbiased evaluation dataset.

## 7. Checkpoint availability and installation

The selected checkpoint is approximately 51 KB.

Investigate the repository's existing artifact and ignore policies.

Ensure that another team member can run the GUI without undocumented dependencies on the original developer's machine.

Provide a clear checkpoint-loading strategy.

Do not force users to regenerate the complete dataset or retrain all models every time they launch CellLab.

Document:

- Required Python dependencies.
- Checkpoint location.
- Model version.
- Model availability behavior.
- Reproduction procedure.
- How to run the application on a clean environment.

Do not commit or push the checkpoint yet; report the recommended distribution strategy.

Preserve the existing Phase 3 artifacts.

## 8. Testing

Add appropriate backend and frontend tests for:

- Model capabilities.
- Successful predictions for both supported automata.
- Invalid grid dimensions.
- Invalid state values.
- Unsupported automata.
- Incompatible rule definitions.
- Missing checkpoints.
- Optional ML dependency failures, where applicable.
- Inference without executing the simulator.
- Independent exact verification.
- Correct fixed-point horizon semantics.
- Accurate rendering of experimental metrics.
- Clearing stale predictions after input changes.
- Existing simulation functionality remaining unaffected.

Run:

- All new API and ML tests.
- The complete backend test suite.
- Existing frontend tests.
- New frontend tests, following existing project conventions.
- Frontend linting, if configured.
- Production frontend build.
- Dependency consistency checks.
- `git diff --check`.

If browser testing is available, launch the actual application and manually verify the new workflow.

Capture screenshots of the implemented Neural Network section and experimental dashboard if possible.

Do not claim browser validation unless it was actually performed.

## 9. Documentation

Update P2 documentation and relevant application instructions with:

- How to launch the backend and frontend.
- How to make the trained model available.
- How to open the Neural Network section.
- How to generate or load initial configurations.
- How prediction differs from exact simulation.
- How to demonstrate both automata.
- How to interpret the probability and threshold.
- How to inspect the experimental dashboard.
- Known scientific limitations.
- Supported and unsupported inputs.
- Any integration dependencies on P3.

Preserve the project's AI interaction documentation requirements.

## 10. Final report

Provide:

1. Existing architecture inspected.
2. Backend endpoints implemented.
3. Frontend components implemented.
4. Integration with the existing simulator and grid editor.
5. Checkpoint-loading and distribution strategy.
6. Actual demonstration results for both automata.
7. Actual test results and production build status.
8. Browser verification results and screenshots, if available.
9. Files created or modified.
10. Potential merge conflicts with other team members.
11. Exact commands to run and demonstrate the GUI.
12. Remaining limitations and blockers.
13. Confirmation that the selected model and previous experiment artifacts were preserved.

Implement the complete GUI integration without expanding the scientific experiment or modifying unrelated team functionality.

Do not commit or push.