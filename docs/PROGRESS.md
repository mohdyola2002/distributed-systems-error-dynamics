# Progress tracker
- [x] Provisional topic and research questions defined.
- [x] Preliminary counts, ranges and label boundaries were documented in the handover and later independently reproduced after the CSV was supplied.
- [x] Phase 1 CSV audit: checksum, schema, counts, ranges, label proxies and joint workload support reproduced.
- [ ] Phase 1 generator/label-rule verification and user approval (user supplied synthetic provenance and CC BY-SA 4.0; source card/code and temporal ordering remain unverified).
- [ ] Reproducible repository, split manifest and EDA.
- [ ] Risk models, structural analysis, threshold validation and cause profiles.
- [ ] Multi-agent implementation and baseline evaluation.
- [ ] Report, slides and optional dashboard.

No formal experiments, models or agent runs completed. Blockers: source-card/generator and label-rule verification, API provider/budget, lecturer format requirements. Licence is user-stated as CC BY-SA 4.0; joint workload support audit completed. Update each phase with date, commands, artifacts, tests, decisions and next actions.

## 2026-12-16 Phase 1 audit
- Read AGENTS.md, README.md and every document in docs/.
- Initial workspace search did not find the CSV; it was subsequently supplied at `data/raw/distributed_system_architecture_stress_dataset.csv` during the task.
- `python3 --version`: Python 3.13.6. pandas import failed (`ModuleNotFoundError`); implemented a stdlib audit, no dependency installation.
- `git status --short` failed because this workspace directory is not a Git repository.
- Opened Kaggle source page; no readable dataset-card content available. User later supplied provenance/licence metadata; source card and label-generation verification remain unresolved.
- Added deterministic audit `scripts/phase1_dataset_audit.py`; command: `python3 scripts/phase1_dataset_audit.py`; output: `results/phase1_audit.json`.
- Reproduced SHA-256 `5e49baed7ed8110fde29b188b0d8038d13e798731e52239dc0480613b0d59992`, 200,000 rows, 21 columns, zero missing cells, zero exact duplicate rows, and documented cross-tabs/ranges.
- Found shared central-90% joint workload boxes across all architectures in each deployment type; per architecture/deployment counts approximately 8.2k–8.9k, with 39–70 combined severe observations per box. No outages occur inside those boxes.
- Verified target-proxy signals: `error_rate_percent > 15` perfectly separates severe from non-severe rows; retry/circuit-breaker flags and one root-cause category are strongly state-specific. 200,000 exact design-profile keys are unique.
- User clarified the intended size eligibility: monolith 1–4 services only; non-monolith architectures 5+ services only. No cross-architecture size comparison is supported at 1–4 services, so the recommendation workflow must abstain there.
- User supplied synthetic/system-informed provenance, snapshot semantics, rule-based generation description, no production/personal/proprietary data, and CC BY-SA 4.0. Logged in `docs/DATASETS.md`; source materials remain unverified. Flagged conflict between nonlinear-label description and exact 15% severe/error separation.
- Updated `results/dataset_assessment.md`, `docs/PROGRESS.md`, and `docs/DECISIONS.md`. No models or thresholds produced; no tests requested or run; raw data unchanged; no costs.
- Next: review assessment, reconcile the stated label semantics with the observed 15% error-rate separator, and explicitly approve or revise scope. Stop before Phase 2 pending approval.
