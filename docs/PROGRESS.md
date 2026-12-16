# Progress tracker
- [x] Provisional topic and research questions defined.
- [x] Preliminary counts, ranges and label boundaries were documented in the handover and later independently reproduced after the CSV was supplied.
- [x] Phase 1 CSV audit: checksum, schema, counts, ranges, label proxies and joint workload support reproduced.
- [ ] Phase 1 generator/label-rule verification and user approval (user supplied synthetic provenance and CC BY-SA 4.0; source card/code and temporal ordering remain unverified).
- [x] Phase 2 initial data workflow: frozen analysis plan, deterministic split manifest, training EDA and prevalence baseline.
- [ ] Phase 2 adjusted risk models, structural analysis, threshold validation and cause profiles.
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
- Next at Phase 1 close: user review/approval. Approval received; Phase 2 is now in progress. Label semantics discrepancy remains documented for interpretation.

## 2026-12-16 Phase 2 initial workflow
- User approved moving to the next step after reviewing Phase 1; Phase 2 started.
- Scientific Python packages are absent (numpy, pandas, scipy, scikit-learn, matplotlib). Used Python 3.13.6 standard library only; no packages installed.
- Created `.venv` and pinned top-level Phase 2 dependencies in `requirements-phase2.txt` (NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.10.0, Matplotlib 3.11.2). `pip install` failed because DNS/network access to the package index is unavailable (`nodename nor servname provided, or not known`). No third-party code was installed. Versions checked against the [NumPy PyPI page](https://pypi.org/project/numpy/), [pandas release notes](https://pandas.pydata.org/docs/whatsnew/), [SciPy PyPI page](https://pypi.org/project/scipy/), [scikit-learn 1.10.0 PyPI page](https://pypi.org/project/scikit-learn/1.10.0/), and [Matplotlib PyPI page](https://pypi.org/project/matplotlib/).
- Added `results/analysis_plan.json` freezing targets, estimands, feature policy, monolith size gate, row split, seed 42, and support rule before modeling.
- Added `scripts/phase2_prepare.py`; command: `python3 scripts/phase2_prepare.py` completed successfully.
- Created `results/split_assignments.csv` and `results/split_manifest.json`: 119,990 train / 39,991 validation / 40,019 test. Stratified by architecture and state via SHA-256 ordering of row indices. Test set assigned but no test metrics computed.
- Created `results/phase2_baseline.json` and `results/phase2_eda.md` using training only. Unhealthy prevalence 0.523585 (Wilson 95% CI 0.520759–0.526410); severe prevalence 0.006226 (95% CI 0.005796–0.006687). Training has 16 total outages, so outage-specific estimates are too sparse for standalone modeling.
- No model training, threshold selection, test evaluation, tests, successful dependency installation, or data modification. No API or costs.
- Continue with validation-only model development when the pinned stack is available; reconcile label-generation caveat before interpreting outcome model results. Test remains frozen.
