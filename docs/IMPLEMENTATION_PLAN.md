# Implementation plan (three intensive days, approximately 18–26 hours)
## Day 1 — audit and analysis (6–8h)
Phase 1 (2h): locate CSV, verify hash/schema/counts, audit provenance/licence/labels/support, write results/dataset_assessment.md; STOP for approval. Acceptance: evidence for feasibility, explicit exclusions and unresolved issues. Phase 2 (4–6h): initialize repo, pinned dependencies, deterministic data loader, tests, split manifest, EDA and baseline rates. Acceptance: reproducible tables, counts reconcile, no leakage.
## Day 2 — models and risk analysis (6–9h)
Implement recommendation feature policy, overlap checks, calibrated logistic/RF models, within-architecture size analysis, candidate threshold stability and root-cause profiles. Acceptance: held-out metrics and uncertainty, support-aware rankings, explicit no-threshold results where appropriate. Freeze model choices before test. Save results and manifests.
## Day 3 — agents and reporting (6–9h)
Implement LangGraph roles and evidence validation, compare deterministic/single/multi-agent workflows, tests, final report and slides. Optional dashboard only after core results. Acceptance: end-to-end run, traceable evidence, baseline comparison or explicit API blocker, no fabricated claims, documented limitations and reproducibility instructions.

## Suggested repository layout
`data/raw/`, `data/processed/`, `src/agents/`, `src/tools/`, `src/workflows/`, `notebooks/`, `experiments/`, `tests/`, `results/`, `figures/`, `docs/`, `app/` (optional). Provide CLI for audit, analysis, evaluation and agent workflow. Include requirements lock, .env.example, README run commands and experiment manifests. Use pandas, numpy, scipy, scikit-learn, matplotlib, LangGraph, Pydantic; optional SHAP/Streamlit. CPU laptop, 8–16GB RAM sufficient provisionally. API budget/provider unapproved; deterministic workflow first. Prioritize core outcomes if deadline tight.

## Day 3 status (2026-12-17)

- Complete: offline six-role deterministic workflow, evidence registry with artifact hashes, role-specific read allowlists, bounded evidence requests, validation guards, eight tests, integrated research report and eight-slide HTML deck.
- Deviation: implemented with a small Python orchestrator, not LangGraph/Pydantic; those packages were absent. No API provider or budget was approved, so no live LLM was invoked and the LLM comparison is explicitly not evaluated.
- Presentation tooling: a Spaces presentation was created, but inspection failed before returning document content. A workspace-local HTML deck is the fallback; visual browser inspection was unavailable, so structural/content checks are recorded instead.
- Remaining: verify dataset generator and label rules; if a live agent evaluation is still desired, approve provider, model and budget, then run the fixed task suite three times per condition if feasible. Do not reuse held-out test outcomes for decisions.
