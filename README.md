# Architecture recommendation — Codex handover
**Title:** A Multi-Agent Data-Driven Approach to Software Architecture Recommendation and Architecture-Specific Failure Risk Analysis

## Start
Extract this archive into a new repository (do not overwrite the earlier log-analysis project). Put the supplied CSV at `data/raw/distributed_system_architecture_stress_dataset.csv`. Open the repository in Codex. Use Python 3.11+, a virtual environment, and Git. No GPU is required. LLM API credentials must be configured locally, never pasted into chat. Budget and provider require approval.

## Current reproducible workflow
The supplied CSV is present in `data/raw/`. Run the Phase 1 audit with `python3 scripts/phase1_dataset_audit.py`, then create the frozen train/validation/test assignment and training-only EDA with `python3 scripts/phase2_prepare.py`. The current preparation scripts use only the Python standard library. Top-level Phase 2 scientific dependencies are pinned in `requirements-phase2.txt`; installation was attempted in `.venv` but the environment could not resolve the package index. No model results are available yet.

The frozen feature, estimand, support and split policy is in `results/analysis_plan.json`. The test split is assigned and remains unevaluated. The architecture size gate excludes monolith for 5+ services and requires abstention from comparative ranking at 1–4 services because no alternative architecture is observed in that size range.

## Initial Codex prompt
Read AGENTS.md and all docs. Begin Phase 1 only: inspect the actual CSV, verify the audit and hash in DATASETS.md, assess label generation, provenance/licence, feature timing, common support and feasibility of both primary outcomes. Write results/dataset_assessment.md with reproducible commands and evidence, update PROGRESS and DECISIONS, then stop for my approval. Do not train final models or claim thresholds before approval. After approval follow IMPLEMENTATION_PLAN.md and report blockers and deviations.

## Review checkpoints
Return dataset_assessment.md after Phase 1; after analysis return experiment manifests, tables, figures, PROGRESS and DECISIONS for academic review. The target is three intensive working days, not a guaranteed unattended run.
