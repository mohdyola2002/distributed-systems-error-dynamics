# Progress tracker
- [x] Provisional topic and research questions defined.
- [x] Preliminary counts, ranges and label boundaries were documented in the handover and later independently reproduced after the CSV was supplied.
- [x] Phase 1 CSV audit: checksum, schema, counts, ranges, label proxies and joint workload support reproduced.
- [x] Phase 1 assessment and user approval to proceed (source card/code and temporal ordering remain unverified).
- [x] Phase 2 initial data workflow: frozen analysis plan, deterministic split manifest, training EDA and prevalence baseline.
- [x] Phase 2 recommendation baselines, within-architecture structural analysis, threshold feasibility review, and supporting operational/cause profiles.
- [x] One-time held-out evaluation under the frozen protocol; severe outcome remains too weak for useful recommendation.
- [ ] Multi-agent implementation and baseline evaluation (deterministic baseline modeling is complete; multi-agent orchestration not implemented or required for the current evidence).
- [ ] Report, slides and optional dashboard.

User-provided licence is CC BY-SA 4.0. Source-card/generator and label-rule verification remain open; no API agent runs were used. Update each phase with date, commands, artifacts, tests, decisions and next actions.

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
- At this stage no model training, threshold selection, test evaluation, tests, successful dependency installation, or data modification occurred. No API or costs.
- Validation-only model development was initially blocked on the scientific stack; the user later installed it and the recommendation baselines were fitted. Reconcile label-generation caveat before interpreting these results. Test remained frozen until the final protocol was locked.

## 2026-12-16 Phase 2 recommendation baselines
- User confirmed scientific dependencies were installed in `.venv`; verified Python 3.13.6, NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.10.0, Matplotlib 3.11.2. Captured full environment in `requirements-lock-phase2.txt`.
- Froze candidate model protocol in `results/analysis_plan.json` before model evaluation: non-monolith only, workload/deployment/architecture inputs, logistic pairwise interactions and random forest, sigmoid CV calibration on training, no class weights/resampling, validation model selection, test sealed.
- `python scripts/phase2_models.py` had two initial errors before fitting: split alignment `IndexError`, then scikit-learn 1.10 removed LogisticRegression `penalty`; both corrected. A subsequent run warned `C` is deprecated; switched to equivalent `alpha=1.0` and reran cleanly.
- Successful run: 95,897 eligible training rows, 31,961 validation rows, zero test rows used. Selected logistic interactions for unhealthy; RF for severe under frozen validation rule. Validation unhealthy AP 0.7934 vs prevalence 0.6219, ROC-AUC 0.7053, Brier 0.2070 vs constant baseline 0.2351. Severe AP 0.0144 vs prevalence 0.0061, ROC-AUC 0.5596, Brier 0.006061 vs constant baseline 0.006064; severe signal remains weak and improvement in Brier is tiny.
- Generated validation conditional-risk estimates for non-monolith architectures across cloud/hybrid/on-prem common support boxes (6,906 / 6,942 / 6,996 shared validation profiles), `results/phase2_model_report.md`, `results/experiment_manifest_phase2.json`, and calibration/risk figures in `figures/`.
- Validation profile bootstrap intervals omit model fitting and generator uncertainty. Results are conditional associations, not final rankings; no threshold was selected and the test set remains unopened. Severe label/error-rate conflict remains unresolved.
- Model run cost: $0. No tests were added or run; no API calls. Rendering initially emitted font cache warnings due unwritable default paths; reran with workspace cache paths.
- Next: within-architecture structural risk analysis; hold thresholds and final evaluation until the label rule is clarified or limitations are accepted and frozen.

## 2026-12-16 Phase 2 structural, operational, and final evaluation
- Completed within-architecture structural comparison and training-only operational/root-cause profiles. Outputs: `results/phase2_structural_report.md`, `results/phase2_operational_report.md`, their JSON result files and experiment manifests; figure: `figures/phase2_structural_profiles.png`.
- Structural models added service-count groups and database-count category to workload/deployment models. Validation unhealthy-risk spans were 1.48–3.14 percentage points across architectures, below the provisional five-point criterion. Test paired Brier differences were near zero or negative for most architecture/target pairs; one small positive unhealthy difference for monolith had an interval spanning zero. Serverless unhealthy structural addition worsened Brier by 0.000235 (95% paired CI -0.000410 to -0.000054). These results do not support a stable structural threshold or consistent incremental value.
- After freezing selected models, validation cutoffs, refit policy, metrics, bootstrap and structural confirmation protocol in `results/analysis_plan_test_lock.json` (SHA-256 `65e6e97e2aa70df5a76198fb62681039ea38ab0b0e12271ab506138141a40b8f`), ran `MPLCONFIGDIR=.mplconfig XDG_CACHE_HOME=.cache .venv/bin/python scripts/phase2_final_evaluation.py` exactly once. It produced `results/phase2_test_results.json` and `results/experiment_manifest_test.json`; report rendered with `.venv/bin/python scripts/phase2_render_test_report.py` to `results/phase2_test_report.md`.
- On 31,985 supported non-monolith test rows, unhealthy logistic model AP was 0.7991 versus prevalence 0.6220; ROC-AUC 0.7108; Brier 0.205285 versus constant training-prevalence 0.235106. The frozen validation classification cutoff 0.3789 gave precision 0.656, recall 0.945, F1 0.775. These metrics indicate classification signal for the synthetic unhealthy label, not future production failure prediction or a causal architecture effect.
- Severe RF AP was 0.0329 versus prevalence 0.0065; ROC-AUC 0.5303 (95% bootstrap CI 0.4866–0.5703); Brier 0.006426 versus constant baseline 0.006430. At the frozen classification cutoff 0.0081, precision was 0.073, recall 0.068, F1 0.070. Severe-risk recommendation is not feasible on this evidence. The exact `error_rate_percent > 15` label separator remains inconsistent with the user-provided nonlinear-label account.
- Operational and recorded-cause profiles are descriptive only; they do not establish early warning, independent diagnosis, causation, or operational thresholds. No meaningful structural or operational risk threshold was found. No causal or future prediction claims are supported because rows lack system identifiers and timestamps.
- Commands, environment versions, hashes, reuse restrictions and cost ($0) are recorded in manifests. No tests were requested, added, or run; no LLM/API costs; raw CSV was not modified. The test split is now used once for final reporting and must not be reused for tuning.
- Next: prepare the integrated research report and slides; resolve provenance and label-generation discrepancy with source evidence if available; document that the primary severe-risk outcome and production recommendation objective remain unsupported by this dataset. Dashboard remains optional. No further modeling on the held-out test split.
