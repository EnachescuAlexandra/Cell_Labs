# CellLab – Phase 6: Architectural Cleanup and Experiment Directory Organization

Continue on `feature/nn-experiment` from the successfully restored and validated Phase 4 implementation.

Phase 5 was intentionally discontinued. Do not reintroduce it.

The P1 teammate has explicitly agreed that the existing `backend/p1/` directory may be reorganized, provided that the new locations are clear and documented. Apply the same organizational convention to `backend/p2/`.

The goal is to organize the repository by software responsibilities rather than individual team member identifiers.

This is strictly an organizational refactoring, not a functional development phase.

## 1. Current verified baseline

- 250 backend tests passed.
- 14 frontend tests passed.
- TypeScript and production frontend build passed.
- Live headless Edge workflow passed.
- All 336 previously snapshotted experiment files remained byte-identical after the Phase 5 rollback.
- The selected Hybrid CNN checkpoint and Phase 1–4 artifacts are preserved.
- No commit or push has occurred.

Preserve all existing functionality and experimental results.

## 2. Audit before moving files

Inspect the complete repository structure, including:

- `backend/p1/`
- `backend/p2/`
- `backend/app/`
- `backend/tests/`
- `frontend/`
- `docs/`
- Repository and directory-level `.gitignore` files.
- Dependency files.
- Model-loading configuration.
- Dataset and archive loaders.
- Experiment scripts and reproduction commands.
- API endpoints and dashboard result-loading paths.
- README files and internal documentation links.

Identify which files are:

1. Runtime application code.
2. Experimental scripts.
3. Experiment configurations and protocols.
4. Generated datasets.
5. Trained model checkpoints.
6. Machine-readable experimental results.
7. Human-readable reports.
8. Demonstration examples.
9. Automated tests.
10. AI interaction records.

Inspect both tracked and ignored local artifacts before moving anything.

Record the original file inventory and checksums of important datasets, checkpoints, results and screenshots.

Do not lose any existing uncommitted changes.

## 3. Target organization

Use the following conceptual structure:

```text
backend/
    app/
        engine/
        datasets/
        representation/
        ml/
        api/

    experiments/
        dataset_generation/
        neural_networks/

    artifacts/
        ml/

    tests/

frontend/

docs/
    architecture/
    experiments/
    ai-interactions/
```

Adapt this structure to the actual repository.

Do not introduce unnecessary empty directories or excessive nesting.

### P1 organization

Move the existing P1 experiment-related content from `backend/p1/` into:

`backend/experiments/dataset_generation/`

Preserve:

- Dataset generation examples.
- Benchmarks.
- Representation experiments.
- Fixtures.
- Existing datasets.
- Experiment results.
- Reproduction instructions.
- Original P1 contribution attribution.

Keep reusable P1 application code in `app/datasets/` and `app/representation/`.

Do not modify P1 algorithms or their behavior.

### P2 organization

Move the existing P2 experiment-related content from `backend/p2/` into:

`backend/experiments/neural_networks/`

Organize its contents clearly by purpose and experimental phase.

Distinguish:

- Phase 1 pilot experiments.
- Phase 2 initial neural network experiment.
- Phase 3 architecture comparison and selected model.
- Phase 4 application integration evidence.
- Experiment configurations and protocols.
- Demonstration examples.
- Saved results.
- Local generated datasets and training runs.

Use descriptive directory and file names where appropriate.

Preserve original experimental phase identifiers and provenance.

Avoid renaming identifiers embedded in historical experiment records unnecessarily.

Keep reusable ML implementation under `backend/app/ml/`.

## 4. Documentation

Move or organize human-readable experimental reports under `docs/experiments/` where appropriate.

Keep machine-readable result files alongside their corresponding experiments, especially when they are consumed by the application dashboard.

Do not move datasets, model weights or machine-readable runtime results into documentation directories merely for organizational consistency.

Preserve all historical AI interaction records in their existing documentation area.

Create a concise architecture overview explaining:

- Where the simulation engine is implemented.
- Where dataset generation is implemented.
- Where dense, sparse and bit-packing representations are implemented.
- Where the neural network architectures are implemented.
- Where training, evaluation and inference are implemented.
- Where the experiments and their results are stored.
- Where the deployed model checkpoint is located.
- How the backend and frontend communicate.

Document the original P1 and P2 contributions clearly.

Create an explicit old-path to new-path mapping so both teammates and the professor can locate the relocated files.

Update the root README with clear links to both experiment areas.

Preserve historical AI records verbatim; add explanatory relocation notes rather than rewriting the original interactions.

## 5. Runtime model artifacts

Inspect the current selected checkpoint and its installation mechanism.

Separate the deployed runtime model from historical training-run artifacts if appropriate.

Prefer a clear, dedicated runtime artifact location such as:

`backend/artifacts/ml/`

Preserve the exact selected model bytes, version, checksum, architecture, seed and classification threshold.

The deployed model must remain:

- Hybrid CNN.
- Seed 42.
- Threshold 0.60.
- Fixed N=20.
- Game of Life and Brian's Brain.
- 20×20 grids.

Preserve historical checkpoints and training results separately.

Update checkpoint discovery, installer instructions and checksum verification as necessary.

Do not retrain any model.

Do not regenerate datasets.

Do not publish or commit generated artifacts without explicit approval.

Report the recommended Git distribution policy for the selected 51 KB model.

## 6. Update references and compatibility

Update every affected:

- Python import.
- Python module execution command.
- Relative filesystem path.
- Configuration file.
- Dataset location.
- Artifact location.
- Experiment script.
- API result-loading reference.
- Dashboard data reference.
- Test fixture path.
- Documentation link.
- README command.
- Dependency installation instruction.
- `.gitignore` rule.

Use robust repository-relative or module-relative paths rather than machine-specific absolute paths.

Ensure that moving files does not accidentally cause large datasets, checkpoints, cache files or generated outputs to become tracked.

Preserve the existing artifact schemas and experiment provenance.

If historical records contain original paths, preserve the records and provide an explicit mapping to their new locations.

Avoid compatibility shims unless genuinely necessary.

Remove the obsolete `backend/p1/` and `backend/p2/` directories only after verifying that all contents have been safely relocated.

## 7. Strict constraints

- Do not implement new functionality.
- Do not reintroduce Phase 5.
- Do not change the simulation algorithms.
- Do not modify the scientific methodology.
- Do not retrain neural networks.
- Do not change experimental metrics.
- Do not regenerate datasets.
- Do not change the GUI design or behavior.
- Do not modify unrelated P3 or P4 functionality.
- Do not reorganize unrelated team components.
- Do not add unnecessary dependencies.
- Do not delete historical experimental evidence.
- Do not use destructive Git commands.
- Do not use `git reset --hard` or `git clean`.
- Preserve all existing uncommitted work.
- Do not commit or push yet.

If a relocation cannot be performed safely, retain the original file and explain the issue.

## 8. Verification

After reorganizing the repository:

- Verify that all original datasets, checkpoints, experimental results and screenshots remain byte-identical at their new locations.
- Verify that the deployed model loads without retraining.
- Verify that prediction remains independent of the simulator.
- Verify that P1 dataset and representation functionality remains unchanged.
- Verify all updated reproduction entry points without overwriting existing experiments.
- Verify that old paths are not accidentally referenced by runtime code.
- Verify that documentation links and commands are correct.
- Verify that generated artifacts remain appropriately ignored by Git.

Run:

- Complete backend test suite.
- Complete frontend test suite.
- TypeScript checks.
- Production frontend build.
- Python and npm dependency consistency checks.
- `git diff --check`.

Perform a live browser workflow check if available.

Verify:

- Existing simulation.
- Neural Network section.
- Predictions for both automata.
- Separate exact verification.
- Seeded initial-grid generation.
- Experimental results dashboard.

The post-refactoring functionality must match the validated Phase 4 implementation.

## 9. Final report

Provide:

1. Original directory structure.
2. Final directory structure.
3. Complete old-path to new-path mapping.
4. Explanation of architectural responsibilities.
5. Exact files moved.
6. Exact files modified to update references.
7. Confirmation that P1 and P2 individual contributions remain identifiable.
8. Checksum verification results.
9. Selected checkpoint location and distribution recommendation.
10. Actual backend and frontend test results.
11. Actual production build results.
12. Browser verification results.
13. Updated commands for launching the application.
14. Updated commands for reproducing P1 and P2 experiments.
15. Remaining risks or unresolved references.
16. Potential integration conflicts with P3 and P4.

Also provide a short developer navigation guide identifying the most important source files for understanding the neural network implementation.

The refactoring is complete only if the existing functionality, experimental evidence and reproducibility are preserved.

Do not commit or push.