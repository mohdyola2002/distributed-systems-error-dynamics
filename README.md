# Architecture recommendation — Codex handover
**Title:** A Multi-Agent Data-Driven Approach to Software Architecture Recommendation and Architecture-Specific Failure Risk Analysis

## Start
Extract this archive into a new repository (do not overwrite the earlier log-analysis project). Put the supplied CSV at `data/raw/distributed_system_architecture_stress_dataset.csv`. Open the repository in Codex. Use Python 3.11+, a virtual environment, and Git. No GPU is required. LLM API credentials must be configured locally, never pasted into chat. Budget and provider require approval.

## Current reproducible workflow
The supplied CSV is present in `data/raw/`. Phase 1 audit outputs are in `results/dataset_assessment.md` and `results/phase1_audit.json`. The frozen split and training-only EDA are in `results/split_assignments.csv`, `results/split_manifest.json`, and `results/phase2_eda.md`. Top-level Phase 2 scientific dependencies are pinned in `requirements-phase2.txt`; the installed environment is captured in `requirements-lock-phase2.txt`.

Validation model development and within-architecture structural analysis are reported in `results/phase2_model_report.md` and `results/phase2_structural_report.md`. The one-time held-out evaluation is reported in `results/phase2_test_report.md`; do not rerun it for model selection. Supporting training-only operational and recorded-cause profiles are in `results/phase2_operational_report.md`. Experiment manifests record versions, hashes, commands and reuse policy.

The frozen feature, estimand, support and split policy is in `results/analysis_plan.json`; the pre-evaluation test lock is preserved at `results/analysis_plan_test_lock.json`. The architecture size gate excludes monolith for 5+ services and requires abstention from comparative ranking at 1–4 services because no alternative architecture is observed in that size range. Findings remain limited by synthetic row snapshots, missing system/time identifiers, and the unresolved severe-label/error-rate rule discrepancy. The data do not support a production recommendation or meaningful structural risk threshold.

## Day 3 workflow and deliverables
The integrated findings are in `results/research_report.md`; the 11-slide PowerPoint is `results/research_presentation.pptx`. An HTML companion is `results/presentation.html`. The local, deterministic, evidence-bound six-role prototype is `scripts/phase3_agent_workflow.py`; it reads saved artifacts only, applies role-specific evidence allowlists, validates evidence IDs, and records its run in `results/phase3_agent_workflow.json` and `results/phase3_workflow_evaluation.json`. Run it with `.venv/bin/python scripts/phase3_agent_workflow.py`.

The workflow is not a live LLM multi-agent system: no provider or budget was approved, and LangGraph/Pydantic were unavailable in the environment. The live deterministic/single-agent/multi-agent comparison remains open. Run the unit checks with `.venv/bin/python -m unittest discover -s tests -v`. The held-out Phase 2 evaluation was already run once and must not be rerun for tuning.

For the authoritative guided, cell-by-cell analysis with explanations and embedded outputs, open `notebooks/main.ipynb`. The earlier `notebooks/research_project_walkthrough.ipynb` is retained as a historical walkthrough. Notebook outputs were executed in-process because the standard kernel launcher could not bind a local socket in this environment. The final test section reads the saved one-time results and does not recompute them.

## Initial Codex prompt
Read AGENTS.md and all docs. Begin Phase 1 only: inspect the actual CSV, verify the audit and hash in DATASETS.md, assess label generation, provenance/licence, feature timing, common support and feasibility of both primary outcomes. Write results/dataset_assessment.md with reproducible commands and evidence, update PROGRESS and DECISIONS, then stop for my approval. Do not train final models or claim thresholds before approval. After approval follow IMPLEMENTATION_PLAN.md and report blockers and deviations.

## Review checkpoints
Return dataset_assessment.md after Phase 1; after analysis return experiment manifests, tables, figures, PROGRESS and DECISIONS for academic review. The target is three intensive working days, not a guaranteed unattended run.

## Final research deliverables

- Guided analysis notebook: `notebooks/main.ipynb`
- Standalone end-to-end notebook (requires only the supplied raw CSV; computes the frozen split and all analyses inline, including train/validation selection and final test reporting): `notebooks/standalone_end_to_end.ipynb`
- Integrated research report: `results/research_report.md`
- Research-paper article source and Word document: `results/research_paper_article.md`, `results/research_paper.docx`
- PowerPoint presentation: `results/research_presentation.pptx`

The scale-specific ranking is limited to this synthetic benchmark. Severe-label analyses remain exploratory because the label rule is undocumented and unverifiable. The held-out test evaluation was performed once and must not be reused for further model selection.
