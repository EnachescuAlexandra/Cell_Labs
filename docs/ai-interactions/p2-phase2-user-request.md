# Captured P2 Phase 2 user request — 2026-12-05

Assistant: Codex (OpenAI). Owner: P2 contributor (personal name not supplied).
Source: task request in the current Codex conversation, copied below verbatim.
IDE context, assistant/tool exchanges and the full original conversation export
are not included. This is a partial capture, not a complete conversation archive.
The factual outcome is registered in `docs/AI_Interactions.md`.

---

## P2 – Phase 2: Neural Network Implementation and Evaluation

Continue from the completed Phase 1 on `feature/nn-experiment`.

Implement a complete, lightweight and reproducible neural network experiment that follows the professor's recommendation: predict whether a cellular automaton reaches a fixed point within N generations, using only the initial configuration at inference time.

### Scope and constraints

- Reuse the existing P1 dataset generator and archive loader.
- Reuse the P2 preprocessing module implemented in Phase 1.
- Use Game of Life and Brian's Brain, as justified by the pilot results.
- Use 20×20 grids and a fixed horizon N=20 for the initial experiment.
- Keep the implementation extensible to additional horizons, automata and prediction targets, but do not implement these extensions yet.
- Do not modify P1 modules, the simulation engine, P3 questions, P4 compression, FastAPI or React.
- Do not depend on P3's Q2 implementation. Use the existing trajectories and P2 stabilization labels for ground truth.
- Do not commit or push yet.
- Avoid unnecessary architectural complexity and dependencies.

### 1. Final dataset

Generate 1,200 fresh independent trajectories using the existing P1 infrastructure:

- Game of Life: 300 trajectories at density 0.05 and 300 at density 0.10.
- Brian's Brain: 300 trajectories at activity 0.05 and 300 at activity 0.10.
- Retain G0 through G21.
- Use fresh reproducible seeds.
- Preserve trajectory-level train/validation/test splits.
- Check duplicate initial configurations across datasets and against the pilot.
- Report actual class distributions per automaton, density and split before training.

If the final distribution exposes serious problems, report them and justify any adjustment.

### 2. Neural network

Implement a small CNN using PyTorch:

- Three-channel one-hot state encoding, based on the actual state mappings.
- Automaton identity as an additional model input.
- Two small convolutional blocks with ReLU and pooling.
- A lightweight fully connected classifier.
- One output logit for binary classification.
- Binary cross-entropy with logits.
- CPU-compatible execution, with optional GPU support if available.

The model must receive only G0 and automaton identity. N=20 is fixed for this experiment and recorded in the model metadata.

### 3. Training

Implement a reproducible training pipeline with:

- Configurable random seed, learning rate, batch size and epochs.
- Training and validation loss.
- Validation-based checkpoint selection.
- Early stopping if appropriate.
- Saved model weights and configuration.
- No use of test data for model selection or hyperparameter tuning.

### 4. Baselines and evaluation

Compare the CNN against:

- Majority-class baseline.
- Automaton-identity-only baseline.
- A simple initial-state-proportion baseline.

Fit baselines using training data only.

Report:

- Accuracy.
- Precision.
- Recall.
- F1-score.
- Confusion matrix.
- Class support.
- Results separately for each automaton and density.
- Training and validation learning curves.

Report real measured results, including weaknesses and incorrect predictions. Do not artificially inflate performance or remove difficult test examples.

### 5. Direct inference

Implement model loading and prediction from an initial grid.

The inference path must not run or import the simulation engine.

Return:

- Predicted stabilization label.
- Estimated probability.
- Supported automaton.
- Prediction horizon.

Validate model compatibility with grid dimensions, state mapping and automaton rules.

### 6. Demonstration

Provide a simple CLI demonstration showing:

- Initial configuration.
- NN prediction without simulation.
- Estimated probability.
- Ground truth obtained separately from a saved trajectory or offline simulator verification.
- Whether the prediction was correct.

Keep verification separate from inference.

Do not implement GUI integration yet.

### 7. Testing and documentation

Add tests for encoding, model input/output dimensions, training pipeline, checkpoint loading and inference independence.

Run the new tests and the existing full backend suite.

Update `backend/p2/README.md` with:

- Experiment objective and scientific motivation.
- Dataset configuration.
- Model architecture.
- Training and evaluation commands.
- Actual results and baseline comparisons.
- Limitations and future extensions.
- Reproduction and demonstration instructions.

Preserve the AI interaction documentation.

### Final report

Provide:

1. Files created or modified.
2. Actual dataset statistics.
3. Model architecture and parameter count.
4. Training results.
5. Baseline comparison.
6. Overall and per-automaton metrics.
7. Test execution results.
8. Exact commands for training, evaluation and demonstration.
9. Limitations, blockers and recommendations.

Complete the core experiment without implementing unrelated features. Do not commit or push.
