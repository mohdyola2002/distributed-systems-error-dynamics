# A Multi-Agent Data-Driven Approach to Software Architecture Recommendation and Architecture-Specific Failure Risk Analysis

## Executive summary

This study audited and analyzed a 200,000-row synthetic, system-informed snapshot dataset to assess whether it can support architecture selection and architecture-specific failure-risk analysis. The dataset has usable overlap in several workload dimensions, and a pre-deployment feature policy avoids operational outcome proxies. A calibrated model separates the dataset's “unhealthy” labels better than a prevalence-only baseline on the one-time held-out split. That result does not establish that one architecture is safer: the severe-risk model is weak, the severe label is perfectly separated by a contemporaneous error-rate rule, and the data contain no system identifiers or time ordering. The defensible decision is to abstain from a best-architecture ranking and to report no meaningful structural risk threshold.

The project also implements a local evidence-bound, six-role workflow. Its role nodes are deterministic Python functions, not LLM agents. It validates evidence IDs, restricts each role to an allowlist, and records source hashes. A live single-agent versus multi-agent LLM comparison was not run because no provider or budget was approved. This prototype must not be presented as evidence that LLM agent collaboration improves analysis quality.

## Research questions

1. Do the data support architecture recommendations under comparable workload and deployment conditions?
2. Are architecture-specific structural or operational characteristics associated with increased failure risk, and is there evidence for meaningful risk thresholds?
3. Can recorded root-cause labels support diagnosis?
4. Does a multi-agent workflow improve analytical quality over deterministic or single-agent baselines?

## Data and audit

The supplied CSV contains 200,000 rows and 21 columns, with no missing cells or exact duplicate rows. Its SHA-256 is `5e49baed7ed8110fde29b188b0d8038d13e798731e52239dc0480613b0d59992` (E01). The unit is described as a system snapshot. The user described the data as synthetic and generated from rule-based system behavior models, with no production, personal or proprietary data, and a CC BY-SA 4.0 license. The dataset source card, generator, label code and license statement were not independently verified.

Architecture size is structurally disjoint: monoliths are supported only at 1–4 services, and other architectures at 5–59. The project therefore restricts monolith to 1–4 services and abstains from comparative rankings in that range because no alternatives are observed there. Monolith is excluded at 5+ services (E09). Shared workload support is present for several deployment/architecture profiles, but overlap alone does not establish exchangeability or causal comparability (E03).

The frozen partition assigns 119,990 rows to training, 39,991 to validation and 40,019 to test. The row-level split is stratified by architecture and state with seed 42. Missing system and timestamp identifiers prevent group or temporal separation. The held-out test set was evaluated once under the frozen plan and is for final reporting only (E10).

## Methods

### Pre-deployment architecture model

The recommendation model uses architecture as the candidate and deployment type, requests per second, payload size, read/write ratio and peak multiplier as inputs. Service count is used only for eligibility. CPU, memory, latency, error rate, operational flags, database count, state and recorded root cause are excluded. Non-monolith candidates are compared only at 5+ services and within shared support. Logistic regression with pairwise interactions and a random forest were calibrated using training-only procedures; model selection and classification cutoff selection used validation data. The selected model and cutoff were refit/frozen before the test evaluation.

### Within-architecture structural analysis

Within each architecture, workload/deployment models were compared with models that add training-defined service-count groups and a one-versus-multiple database indicator. Risks were standardized over supported workload profiles. The prespecified practical-change rule was a provisional five percentage-point difference for unhealthy risk. Monolith has one observed database count and cannot support a database-count contrast. Thresholds were not selected from post-deployment variables.

### Supporting operational and root-cause profiles

Operational metric and recorded-cause profiles are descriptive. They are not inputs to the pre-deployment model and are not interpreted as independent diagnoses or causal explanations.

### Evidence-bound workflow

The offline workflow uses six deterministic roles: workload, structural, reliability, recorded-cause, threshold and recommendation. Each role accesses a small evidence-ID allowlist through a read-only tool. The validator rejects unknown or missing evidence IDs, unsupported best-architecture decisions and causal root-cause phrasing. The workflow limits calls to five per role and 24 overall; the completed run used 19 evidence requests. It uses a small local Python orchestrator rather than LangGraph because LangGraph and Pydantic were absent; package installation was not attempted for this offline prototype. This is a documented implementation deviation, not a live multi-agent LLM system.

## Results

### Architecture recommendation feasibility

On 31,985 supported non-monolith test rows, the selected unhealthy-label logistic model achieved average precision 0.7991 against a prevalence baseline of 0.6220, ROC-AUC 0.7108 and Brier score 0.2053 against a constant-prevalence Brier score of 0.2351. The frozen validation classification cutoff yielded precision 0.656, recall 0.945 and F1 0.775 (E04). These values show classification signal for this synthetic snapshot label. They are not a causal architecture effect or evidence of future production performance.

This does not justify a general architecture ranking. Architecture estimates remain conditional on the generated dataset and available covariates. System cost, maintainability, organizational constraints and architecture-selection mechanisms are absent. The severe outcome, which is a separate primary outcome, does not have useful discrimination (below). The model also cannot resolve whether any observed architecture differences reflect the generator's rules. The result for the recommendation objective is therefore **no supported best-architecture recommendation**; provide conditional profile estimates only with their synthetic-data qualification and abstention rules.

### Severe risk feasibility

There were 207 severe test events among 31,985 supported comparator rows (prevalence 0.00647). The selected random forest achieved average precision 0.0329 against a 0.00647 prevalence baseline, ROC-AUC 0.5303 (95% bootstrap interval 0.4866–0.5703) and Brier score 0.006426 against a constant-prevalence score of 0.006430. At its frozen validation classification cutoff, precision was 0.073, recall 0.068 and F1 0.070 (E05). This signal is too weak for a severe-risk architecture recommender. The classification cutoff is not an operational action threshold.

### Structural risk and thresholds

Validation adjusted service-group unhealthy-risk spans ranged from 1.477 percentage points for microservices to 3.139 points for hybrid systems; all architecture spans were below the provisional five-point practical-change criterion (E06). In held-out within-architecture comparisons, adding structural groups produced small and inconsistent Brier changes. For unhealthy labels, changes ranged from +0.000015 for monolith to -0.000235 for serverless under the report's convention of baseline Brier minus structural-model Brier; uncertainty intervals generally included zero, except the small serverless decrease. Severe events were sparse within architecture, with 45–61 events per non-monolith architecture in the test rows, and the severe model remained weak (E07).

No stable or practically meaningful structural threshold is supported. This is a null finding under the defined models and support; it does not show that architecture structure is irrelevant in real systems.

Operational measures such as CPU, latency and error rate are contemporaneous or post-deployment values. Their descriptive association with state does not establish early warning, causation or an intervention threshold.

### Label validity and recorded causes

In the audited rows, `error_rate_percent > 15` is an exact separator: all 1,253 severe observations exceed the rule, and no healthy or degraded observation does (E02). This conflicts with the user-provided description that labels emerge from nonlinear interactions rather than simple thresholds. The data alone cannot establish whether this rule is the generator mechanism, a deterministic proxy, or an artifact of the supplied file. Until the source generator and label code are checked, severe-risk results should be treated as label prediction under unresolved target construction.

Recorded root-cause categories are profiled by architecture and state in the training-only operational report. Because categories and operational flags are strongly state-specific, root-cause labels are supporting descriptive fields, not validated diagnoses. No causal root-cause conclusion is made (E08).

### Multi-agent evaluation

The offline workflow completed all six roles, produced six findings tied to evidence records, and used 19 bounded evidence requests. Eight unit tests passed for deterministic output, role-level access control, call limits, evidence validation, numeric claim matching, required abstention and slide structure/content. Costs were $0. These checks verify the local workflow's constraints; they do not measure analytical quality against a human, a deterministic baseline, a single LLM agent or a live multi-agent LLM system.

The live comparison required by RQ4 remains **not evaluated**. No provider, model/version, settings or budget were approved. No raw CSV or credentials were sent to a model. Future evaluation should use an identical task suite, evidence bundle and rubric across deterministic, single-agent and multi-agent conditions, with repeated runs and costs/latency recorded. It must not use the held-out test split to revise models or thresholds.

## Discussion

The dataset supports a constrained classification exercise for an “unhealthy” snapshot label, but that is narrower than architecture decision support. An architecture decision requires defensible comparative risks at supported workloads and a target whose meaning is understood. Here, the serious-outcome model is close to chance by ROC-AUC, severe labels appear mechanically tied to a contemporaneous error-rate boundary, and no temporal or system-level validation is possible. The appropriate recommendation behavior is abstention. This follows the study's predeclared methodological safeguards rather than forcing a winning architecture.

The within-architecture analysis also found no stable threshold under the chosen outcome definition, model forms and available support. Its profile intervals omit model-fitting and generator uncertainty. The dataset therefore cannot support operational cutoffs or causal claims.

## Limitations

- Synthetic provenance, generator and license were supplied by the user but not independently verified.
- The severe-label rule discrepancy creates target-validity uncertainty and possible label leakage from error rate.
- Rows lack system/run identifiers and timestamps; row dependence is unknown and future prediction cannot be assessed.
- Severe events and especially total outages are rare; architecture-specific risk estimates are uncertain.
- The feature set omits cost, maintainability, capacity planning and other architecture decision constraints.
- Non-overlapping service-count ranges prevent a monolith comparison with other architectures.
- Bootstrap intervals assume independent rows and do not include model, generator or specification uncertainty.
- Root-cause labels are not independently adjudicated.
- The offline agent workflow is deterministic orchestration; live LLM collaboration and comparative performance remain untested.

## Conclusion

For this synthetic snapshot dataset, an unhealthy-label classifier generalizes better than a prevalence-only baseline. Severe-risk discrimination is inadequate for architecture recommendation. Structural risk changes are small or inconsistent and do not pass the provisional threshold criterion. The evidence supports neither a best-architecture recommendation nor a meaningful risk threshold. Recorded cause profiles remain descriptive. A valid live multi-agent evaluation is still pending an approved provider and budget, and the dataset's severe-label construction should be verified before relying on further risk modeling.

## Reproducibility

Run the deterministic audit, split preparation and Phase 2 model scripts as documented in `README.md`. Phase 2 test evaluation has already been run once; do not rerun it for tuning. The Day 3 workflow and checks can be reproduced with:

```bash
.venv/bin/python scripts/phase3_agent_workflow.py
.venv/bin/python -m unittest discover -s tests -v
```

The workflow's structured findings and evidence registry are in `results/phase3_agent_workflow.json`; run metadata and hashes are in `results/phase3_workflow_evaluation.json`. Primary supporting sources are `results/dataset_assessment.md`, `results/phase2_test_report.md`, `results/phase2_structural_report.md` and `results/phase2_operational_report.md`.
