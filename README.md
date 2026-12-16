# Architecture recommendation — Codex handover
**Title:** A Multi-Agent Data-Driven Approach to Software Architecture Recommendation and Architecture-Specific Failure Risk Analysis

## Start
Extract this archive into a new repository (do not overwrite the earlier log-analysis project). Put the supplied CSV at `data/raw/distributed_system_architecture_stress_dataset.csv`. The CSV is not bundled. Open the repository in Codex. Use Python 3.11+, a virtual environment, and Git. Codex should create pinned dependencies and `.gitignore`; no GPU is required. LLM API credentials must be configured locally, never pasted into chat. Budget and provider require approval.

## Initial Codex prompt
Read AGENTS.md and all docs. Begin Phase 1 only: inspect the actual CSV, verify the audit and hash in DATASETS.md, assess label generation, provenance/licence, feature timing, common support and feasibility of both primary outcomes. Write results/dataset_assessment.md with reproducible commands and evidence, update PROGRESS and DECISIONS, then stop for my approval. Do not train final models or claim thresholds before approval. After approval follow IMPLEMENTATION_PLAN.md and report blockers and deviations.

## Review checkpoints
Return dataset_assessment.md after Phase 1; after analysis return experiment manifests, tables, figures, PROGRESS and DECISIONS for academic review. The target is three intensive working days, not a guaranteed unattended run.
