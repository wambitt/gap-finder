# Data pipeline and ML gaps

- Reproducibility: pinned deps, seeds, versioned data and code, config files not hardcoded paths
- Input validation: schema checks, null/dup/outlier handling, data-quality tests
- Idempotent, resumable stages; checkpointing; backfill support
- Lineage and metadata: where data came from, when, transform history
- Orchestration with retries, alerting, SLAs
- Train/validation/test separation and leakage checks
- Experiment tracking, model registry, versioned artifacts
- Evaluation metrics, baselines, error analysis, fairness checks
- Monitoring for data drift and model performance decay
- Notebooks converted to tested modules; secrets out of notebooks
- Cost/time estimates; resource cleanup
- Documentation of features/targets and assumptions
- PII handling and access controls on datasets
