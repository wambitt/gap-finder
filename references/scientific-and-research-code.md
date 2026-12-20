# Scientific and research code

- Reproducibility: pinned environment, random seeds, versioned inputs, one command to rerun
- Raw data separated from processed data; provenance and units documented
- Input validation and unit tests on core calculations; known-answer tests; numerical tolerance
- Notebooks: run top-to-bottom; outputs cleared or intentionally kept; logic moved to modules
- Parameters/config out of code; experiment logging (params, metrics, code version)
- Statistical sanity: sample sizes, multiple comparisons, leakage, baselines, uncertainty reporting
- Performance: vectorization, memory, resumable long runs, checkpoints
- Figures scripted and regenerable; captions and units on axes
- README explaining the question, method, data sources, and how to cite
- License for code and data; data-sharing constraints (privacy, ethics approval)
