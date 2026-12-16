# Implementation plan (three intensive days, approximately 18–26 hours)
## Day 1 — audit and analysis (6–8h)
Phase 1 (2h): locate CSV, verify hash/schema/counts, audit provenance/licence/labels/support, write results/dataset_assessment.md; STOP for approval. Acceptance: evidence for feasibility, explicit exclusions and unresolved issues. Phase 2 (4–6h): initialize repo, pinned dependencies, deterministic data loader, tests, split manifest, EDA and baseline rates. Acceptance: reproducible tables, counts reconcile, no leakage.
## Day 2 — models and risk analysis (6–9h)
Implement recommendation feature policy, overlap checks, calibrated logistic/RF models, within-architecture size analysis, candidate threshold stability and root-cause profiles. Acceptance: held-out metrics and uncertainty, support-aware rankings, explicit no-threshold results where appropriate. Freeze model choices before test. Save results and manifests.
## Day 3 — agents and reporting (6–9h)
Implement LangGraph roles and evidence validation, compare deterministic/single/multi-agent workflows, tests, final report and slides. Optional dashboard only after core results. Acceptance: end-to-end run, traceable evidence, baseline comparison or explicit API blocker, no fabricated claims, documented limitations and reproducibility instructions.

## Suggested repository layout
`data/raw/`, `data/processed/`, `src/agents/`, `src/tools/`, `src/workflows/`, `notebooks/`, `experiments/`, `tests/`, `results/`, `figures/`, `docs/`, `app/` (optional). Provide CLI for audit, analysis, evaluation and agent workflow. Include requirements lock, .env.example, README run commands and experiment manifests. Use pandas, numpy, scipy, scikit-learn, matplotlib, LangGraph, Pydantic; optional SHAP/Streamlit. CPU laptop, 8–16GB RAM sufficient provisionally. API budget/provider unapproved; deterministic workflow first. Prioritize core outcomes if deadline tight.
