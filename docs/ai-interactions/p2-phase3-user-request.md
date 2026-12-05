# CellLab P2 – Phase 3: Neural Network Performance Improvement and Experimental Validation

Continue on `feature/nn-experiment` from the completed Phase 1 and Phase 2 implementations.

The initial CNN achieved:
- Test accuracy: 71.67%.
- Binary F1: 0.7848.
- 56,545 trainable parameters.

The initial-state-proportion baseline achieved:
- Test accuracy: 76.11%.
- Binary F1: 0.8340.

The existing experiment satisfies the core Deliverable 3 requirement, but we want to investigate whether an improved neural network can learn meaningful spatial patterns beyond simple initial-state statistics.

The final goal is a scientifically meaningful, reproducible neural network experiment that can subsequently be integrated into the existing CellLab graphical interface.

## 0. Project requirements and constraints

The official Deliverable 3 requirement is:

"Building a dataset of generations and running a NN or RL experiment on it."

The professor additionally suggested predicting whether a future phenomenon occurs directly from the initial configuration, without running the simulation at inference time, and validating the experiment on two different automata.

Respect the following constraints:

- Preserve all Phase 1 and Phase 2 results, reports, configurations and checkpoints.
- Treat Phase 2 as the original reference experiment.
- Do not overwrite existing experimental artifacts.
- Inspect the existing implementation before making changes.
- Reuse P1's dataset generator, archive format, state mappings and numeric representations.
- Do not rewrite or duplicate P1's implementation.
- Do not modify the simulation engine, P1, P3 or P4 functionality.
- Do not implement competing Q1–Q5 algorithms.
- Keep Game of Life and Brian's Brain.
- Keep 20×20 grids.
- Keep the prediction target: fixed-point stabilization within N=20.
- Preserve the exact existing stabilization label convention, including G(N+1).
- Do not implement RL, additional prediction questions or additional automata in this phase.
- Inference must use only the initial configuration and automaton identity.
- Initial-state statistics derived exclusively from G0 are allowed.
- Never use future generations, stabilization times, labels or simulator outputs as inference features.
- Keep dense tensors for standard CNN and MLP training.
- Explain the distinction between sparse storage and dense neural network computation.
- Do not duplicate P1's codecs or implement specialized sparse neural networks.
- Do not introduce runtime calls to conversational agents or external AI services.
- Keep the implementation modular, maintainable and consistent with the existing architecture.
- Do not modify FastAPI or React yet.
- Do not commit or push.

## 1. Diagnose the existing experiment

Inspect the actual Phase 2 implementation, learning curves, evaluation results, architecture and dataset distributions.

Investigate:

- Overfitting.
- Insufficient independent training examples relative to model capacity.
- Class imbalance.
- Poor Brian's Brain performance at activity 0.10.
- Whether pooling may discard relevant local spatial information.
- Whether the CNN learns spatial patterns beyond initial-state proportions.
- Whether the current preprocessing and state encoding are appropriate.
- Whether the existing training and evaluation pipeline can be reused without unnecessary duplication.

Clearly distinguish measured evidence from hypotheses.

Do not tune the new models against the already evaluated Phase 2 test set.

## 2. Generate an expanded dataset

Reuse the existing P1 dataset-generation infrastructure.

Start with approximately 4,800 fresh independent trajectories:

- Game of Life, density 0.05: 1,200 trajectories.
- Game of Life, density 0.10: 1,200 trajectories.
- Brian's Brain, activity 0.05: 1,200 trajectories.
- Brian's Brain, activity 0.10: 1,200 trajectories.

If justified by validation results and measured computational costs, expand toward 9,600 trajectories.

Preserve:

- Complete histories from G0 through G21.
- Exact stabilization label semantics.
- Reproducible generation seeds.
- Trajectory-level train/validation/test separation.
- Automaton definitions and definition hashes.
- Numeric state mappings.
- Source metadata and archive provenance.
- Existing P1 archive compatibility.

Check exact duplicate initial configurations across:

- Training, validation and test subsets.
- Different source exports.
- Phase 1 pilot data.
- Phase 2 datasets.
- The independent confirmatory test cohort.

Where computationally reasonable, also investigate symmetry-equivalent configurations and report whether additional leakage checks are necessary.

Reserve a fresh independent confirmatory test cohort that will not be used for model selection.

Freeze the final evaluation protocol before inspecting its model results.

Report actual class distributions per automaton, density and split before training.

Do not remove difficult examples or manipulate the test distribution to inflate metrics.

Any class weighting or resampling strategy must be applied to training data only.

Report actual generation time, storage requirements and number of independent trajectories.

## 3. Compare four controlled neural network architectures

Implement or reuse the following candidates:

### A. Original CNN

Retrain the original Phase 2 CNN on the expanded dataset.

This provides a controlled comparison showing whether additional data improves the original architecture.

### B. Compact regularized CNN

Implement a smaller CNN with fewer trainable parameters.

Investigate appropriate:

- Convolutional layers.
- Pooling strategy.
- Dropout.
- Weight decay.

Avoid unnecessarily large fully connected layers.

Preserve spatial information relevant to cellular automata patterns.

### C. CNN augmented with initial-state proportions

Implement a lightweight CNN combining:

- Spatial features extracted from G0.
- Observed state proportions computed exclusively from G0.
- Automaton identity.

This candidate should investigate whether spatial features provide measurable predictive value beyond simple initial-state statistics.

### D. Compact MLP

Implement a traditional fully connected neural network using the flattened encoded initial grid and automaton identity.

Use the same data splits, prediction target and evaluation protocol as the CNN candidates.

This comparison is required to determine whether convolutional layers offer a measurable advantage over a fully connected neural network.

Report the architecture and trainable parameter count for every candidate.

Keep the architectures lightweight and understandable.

Do not conduct an unnecessarily large hyperparameter search.

## 4. Training improvements and model selection

Investigate a limited, justified set of improvements:

- Standard BCE with logits.
- Class-weighted BCE where justified by training class distributions.
- Adam or AdamW.
- Early stopping.
- Dropout.
- Weight decay.
- Validation-based decision-threshold selection.

Use three predetermined reproducible training seeds, for example 42, 123 and 2026.

Use training data only to:

- Fit neural network weights.
- Fit baseline models.
- Calculate class weights.
- Fit preprocessing or normalization statistics.

Use validation data only to:

- Select architectures.
- Select checkpoints.
- Select hyperparameters.
- Select classification thresholds.

Use validation macro F1 averaged across the three predetermined training seeds as the primary architecture-selection criterion.

Document any tie-breaking criterion.

Freeze the selected architecture, training configuration, checkpoint-selection rule, model seed-selection policy and classification threshold before evaluating the independent confirmatory test cohort.

Do not select the best individual checkpoint based on test performance.

Do not repeatedly inspect or tune against the confirmatory test set.

## 5. Baselines and experimental evaluation

Reuse and evaluate the existing baseline methods:

- Majority-class baseline.
- Automaton-identity-only baseline.
- Initial-state-proportion baseline.

Ensure that all baselines are fitted using training data only.

If baseline thresholds are optimized, use validation data only.

Compare the neural network candidates and baselines on identical evaluation examples.

Report:

- Accuracy.
- Precision.
- Recall.
- Binary F1.
- Macro F1.
- Balanced accuracy.
- Confusion matrix.
- Class support.
- Positive prediction rate.
- Performance separately for Game of Life and Brian's Brain.
- Performance separately by initial density/activity.
- Mean and standard deviation across training seeds.
- Model parameter counts.
- Training time.
- Inference time under clearly documented measurement conditions.

Include learning curves for training and validation.

Provide comparisons between:

1. Original Phase 2 experiment.
2. Original CNN trained on the expanded dataset.
3. Compact CNN.
4. CNN augmented with initial-state proportions.
5. Compact MLP.
6. Existing statistical baselines.

Clearly distinguish comparisons made on different datasets from controlled comparisons made on the same held-out examples.

Investigate whether the expanded dataset improves generalization.

Investigate whether spatial neural network features add value beyond the strongest statistical baseline.

If the improved neural networks do not outperform the strongest baseline, report that honestly.

Do not fabricate results, hide negative findings or artificially inflate metrics.

## 6. Select and save the final neural network

Select the best neural network using the predefined validation-based methodology.

Save its checkpoint and metadata, including:

- Model version.
- Architecture and parameter count.
- Training seed.
- Training hyperparameters.
- Supported automaton definitions.
- Definition hashes.
- State mappings.
- Input encoding.
- Grid dimensions.
- Prediction horizon.
- Decision threshold.
- Dataset provenance.
- Validation and confirmatory evaluation results.
- Software environment information.

Preserve the existing Phase 2 checkpoint.

Preserve compatibility with the current inference interface, or introduce a documented versioned interface if necessary.

Ensure that the selected model can be loaded and used without retraining.

Verify that inference remains completely independent of the simulation engine.

The model must reject unsupported grid sizes, state mappings, automaton definitions and horizons with clear error messages.

Do not claim that the model generalizes to arbitrary unseen automaton rules.

## 7. Prepare the prediction service for future GUI integration

Prepare a clean reusable prediction service that can subsequently be exposed through FastAPI and the existing React application.

The service should provide:

- Supported automata.
- Supported grid dimensions.
- Supported prediction horizon.
- Model version.
- Compatibility status.
- Predicted stabilization label.
- Estimated probability of stabilization.
- Classification threshold.

Probabilities must be described as model estimates, not guaranteed confidence. Document whether they are calibrated.

Prepare a clean way to expose saved experimental results for a future GUI dashboard, including:

- Dataset statistics.
- Model architecture.
- Parameter count.
- Evaluation metrics.
- Baseline comparisons.
- Confusion matrices.
- Training curves.
- Scientific limitations.

Keep prediction separate from exact simulator verification.

The future interface will have two distinct operations:

1. Predict with NN, without executing the simulator.
2. Verify with the exact simulator, independently of NN inference.

Do not implement FastAPI endpoints or React components yet.

Do not depend on P3's Q2 implementation in this phase.

## 8. Architecture and code quality

Keep reusable ML functionality under `backend/app/ml/`.

Keep P2 experiment scripts, reports and generated artifacts within the existing `backend/p2/` structure.

Do not reorganize P1 directories or unrelated project files.

Reuse existing modules wherever possible.

Avoid unnecessary duplication between the four neural network architectures.

Follow the existing project coding conventions and maintain clear separation of responsibilities.

Use meaningful function and variable names, appropriate type annotations and concise documentation.

Keep the pipeline extensible for future additional automata, horizons and prediction targets, but do not implement those extensions now.

## 9. Testing and verification

Add appropriate automated tests covering:

- Expanded dataset compatibility.
- Correct fixed-point label semantics.
- Preservation of trajectory splits.
- Prevention of data leakage.
- State encoding correctness.
- Input and output dimensions of all architectures.
- Checkpoint saving and loading.
- Decision-threshold handling.
- Reproducible training behavior.
- Metric calculation.
- Prediction service compatibility checks.
- Rejection of unsupported inputs.
- Inference independence from the simulator.
- Compatibility with existing Phase 2 functionality.

Run:

- All new ML tests.
- Existing P1 dataset and representation tests.
- The complete backend test suite.
- Dependency consistency checks.
- `git diff --check`.

Report exact commands, test counts and failures, if any.

Do not claim successful validation unless the checks were actually executed.

## 10. Documentation and reproducibility

Update `backend/p2/README.md` and the relevant experiment reports with:

- Scientific objective.
- Professor's recommendation.
- Motivation for the selected prediction target.
- Explanation of why Game of Life and Brian's Brain were selected.
- Diagnosis of Phase 2.
- Expanded dataset configuration.
- Explanation of dense versus sparse representations in this experiment.
- Explanation of MLP and CNN architectures.
- Training methodology.
- Model-selection protocol.
- Actual measured results.
- Baseline comparisons.
- Learning curves.
- Scientific interpretation.
- Limitations and future extensions.
- Model-loading and prediction instructions.
- Exact commands required to reproduce the experiment.

Keep generated raw datasets and large checkpoints out of Git where appropriate, but provide reproducible generation and model-training instructions.

Ensure that the selected model can later be made available to the GUI without undocumented local dependencies.

Preserve Phase 1 and Phase 2 documentation and results.

Record this interaction according to the project's AI documentation requirements.

Do not fabricate a complete conversation export if it is unavailable.

## 11. Final report

At the end, provide a structured report containing:

A. Diagnosis of Phase 2.

B. Actual expanded dataset statistics, generation costs and class distributions.

C. Neural network architectures and parameter counts.

D. Training configurations and validation-based selection methodology.

E. Actual results across architectures and training seeds.

F. Independent confirmatory test results.

G. Comparison with all statistical baselines.

H. Analysis of whether spatial features improve prediction.

I. Training and inference times.

J. Test execution results.

K. Files created or modified.

L. Exact commands for reproducing the experiments and using the selected model.

M. Recommended neural network for future GUI integration.

N. Scientific limitations, remaining risks and any implementation blockers.

O. Confirmation that P1, P3, P4, the simulation engine, FastAPI and React remain unchanged.

Complete the performance improvement phase without implementing unrelated features.

If the results do not improve over Phase 2 or the strongest baseline, preserve the experiment and explain why.

Do not commit or push.