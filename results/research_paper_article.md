# Architecture Recommendations and Failure-Risk Analysis in a Synthetic Distributed-Systems Benchmark

## Abstract

This study evaluates whether a supplied synthetic, system-informed dataset can support software-architecture comparison across system sizes and comparable workloads, and whether it can identify architecture-specific failure risks or thresholds. The CSV contains 200,000 snapshots and 21 fields. Monoliths occur only at 1–4 services; non-monolith architectures occur at 5–59, so no same-size monolith comparator exists. A training-only, cross-fitted logistic model compared four non-monolith architectures within three service-count bands and deployment types, scoring each architecture on the same workload profiles inside common support. Event-driven had the lowest estimated unhealthy-label rate and hybrid the highest across every size/deployment group. This ordering matched the validation ranking in 36 of 36 cells and persisted across five training fold assignments and central 80%/90% workload-support definitions. These results describe the generated benchmark, not production systems or causal architecture effects. The severe label is exactly separated by `error_rate_percent > 15`; the data card does not document the label rule and the generator could not be verified. Severe-risk results therefore remain exploratory. No meaningful structural or operational threshold is supported. Recorded root causes remain unvalidated descriptive labels.

**Keywords:** software architecture, synthetic data, workload support, failure risk, architecture recommendation, data leakage, cross-fitting

## 1. Introduction

Software-architecture choices involve trade-offs among reliability, cost, maintainability, team capacity, and operational complexity. A dataset with architecture labels and workload snapshots can support a controlled comparison only when candidate architectures have comparable support and the outcome is valid for the decision being studied. Snapshot associations alone do not establish that an architecture caused an outcome or will perform similarly in production.

This project addresses two primary research outcomes: (1) compare suitable architectures across supported system sizes under comparable workload and deployment conditions; and (2) identify structural or operational characteristics associated with greater failure risk, including meaningful thresholds where the evidence supports them. Root-cause profiling is a supporting objective. A fourth project question concerns the multi-agent workflow; the current implementation is deterministic role orchestration, not an empirical evaluation of live large-language-model agents.

The supplied data create several limits for these questions. The user describes them as synthetic, rule-generated snapshots, but no system/run identifiers or timestamps are present. More importantly, the data card does not specify label-generation rules. The severe outcome has an exact contemporaneous error-rate separator. This study therefore separates descriptive benchmark patterns from predictive claims and keeps severe-label analyses exploratory.

## 2. Data and integrity assessment

The supplied CSV has 200,000 rows and 21 columns, zero missing cells, zero exact duplicate rows, and zero repeated full design profiles. Its SHA-256 is `5e49baed7ed8110fde29b188b0d8038d13e798731e52239dc0480613b0d59992`. The user describes the dataset as synthetic and system-informed, with no production, personal, or proprietary data, and reports a CC BY-SA 4.0 license. These provenance and license details are user-provided; the source card and generator materials were not independently verified.[^1]

Architecture and service count have disjoint support. Monoliths have 1–4 services and one database; event-driven, hybrid, microservices, and serverless systems have 5–59 services and 1–4 databases. Monolith is therefore not eligible for comparative recommendations at 1–4 services because no alternative architecture is observed there, and is excluded at 5+ services. Comparisons among non-monolith types are restricted to common support.

The frozen row-level split contains 119,990 training, 39,991 validation, and 40,019 test records. It is stratified by architecture and state with seed 42. The held-out test protocol was run once and is retained only for its original final report. New scale-specific analyses in this paper use training and validation as described below; they do not access or recompute test metrics. The lack of system/run identifiers means row independence cannot be checked, and lack of time prevents temporal or future prediction claims.

A target-validity audit found that all 1,253 severe rows have `error_rate_percent > 15`, while no healthy or degraded rows do. The supplied description says labels arise through nonlinear interactions, but the data card does not explain this exact separator and the rule cannot be verified. Error rate and other contemporaneous operational fields are excluded from pre-deployment architecture inputs. Severe-label models and comparisons are treated as exploratory, not as independent prediction of failure risk or as evidence for a 15% alert threshold.

## 3. Methods

### 3.1. Estimands and eligibility

The primary comparison concerns the unhealthy snapshot label, defined as any state other than healthy. The severe target (cascading failure or total outage) is reported only as exploratory because of unresolved target construction. Root-cause labels are descriptive and are not treated as adjudicated diagnoses.

Only non-monolith architectures are compared because they share service-count support from 5 to 59. Three service-count bands were defined from training-set tertiles: 5–23, 24–41, and 42–59 services. These are descriptive scale groups, not validated risk thresholds. Deployment type is retained as a comparison stratum.

### 3.2. Training-only adjusted comparison

For each deployment, a common workload box was derived from overlap of architecture-specific central 90% intervals for requests per second, average payload, read/write ratio, and peak traffic multiplier. Rows outside the box were excluded. The resulting training reference population had 62,858 profiles. A narrower central 80% overlap retained 38,921 profiles for sensitivity analysis.

A logistic model with L2 regularization used architecture-by-size-band categories, deployment type, and the four pre-deployment workload measures represented with spline bases.[^3] It excluded error rate, CPU, memory, latency, database-connection exhaustion, retry and circuit-breaker flags, system state, and root cause. Five-fold stratified cross-fitting was performed on training data with seed 42. For each held-out training profile, the model scored all four eligible architectures while holding deployment, size band, and workload values fixed. Standardized risks were averaged by deployment and size band. Paired bootstrap intervals resampled the reference profiles 1,000 times.[^4] These intervals reflect reference-profile sampling only; they do not include model-fitting, generator, or row-dependence uncertainty.

The model and estimand were then checked on validation data without tuning. Training-defined size bands and workload bounds were applied unchanged. The fitted training model scored each validation reference profile under each eligible architecture. Because validation had already informed earlier project model selection, this is a secondary consistency check rather than independent confirmation.

### 3.3. Stability analysis

The training-only comparison was repeated with five fixed five-fold seeds (42–46) and two prespecified support widths: central 90% and central 80%. The feature list, size bands, estimator, regularization, and support gate were held fixed. Fold-to-fold ranges are reported as stability ranges, not confidence intervals. Repeated folds reuse the same training rows and are not independent replications.

### 3.4. Structural and operational risk

Service count, database count, deployment type, communication type, and the database-connection-pool-exhaustion flag were explored through training-only cross-tabs, rates, and plots. Wilson score intervals were used for binomial proportions.[^2] The project used a provisional local support rule of at least 100 observations and at least 10 events and 10 non-events per candidate/cell. Sparse cells are interpreted cautiously. No threshold was selected from observed outcomes.

## 4. Results

### 4.1. Architecture comparison by size and deployment

All 36 architecture-by-deployment-by-size cells (four candidates, three deployments, three size groups) passed the provisional support gate. In the shared central 90% workload population, cross-fitted standardized unhealthy-label estimates ranged from about 50.3% to 51.4% for event-driven, 57.5% to 59.1% for serverless, 64.0% to 65.4% for microservices, and 70.8% to 72.3% for hybrid systems. Event-driven ranked lowest and hybrid highest in each of the nine deployment/size comparisons.

Cross-fitted training diagnostics on 62,858 common-support profiles were: prevalence 0.6123, Brier score 0.2132, average precision 0.7639, and ROC-AUC 0.6880. The model shows label-related signal in this generated data; these metrics do not validate architecture choice in production.

### 4.2. Validation consistency

The frozen training model scored 20,844 validation profiles in the training-defined common support. Validation prevalence was 0.6142, Brier score 0.2129, average precision 0.7671, and ROC-AUC 0.6879. All 36 candidate cells passed the local support rule. The low-to-high architecture ranking exactly matched the training result in all 36 cells. Validation was previously used in project model selection, so this agreement is a secondary consistency check, not a new independent test.

### 4.3. Stability to fold assignment and support width

Across five fold assignments and both workload-support definitions, event-driven remained lowest and hybrid highest in all 18 support-by-deployment-by-size groups. Estimates varied little across fold seeds relative to the gaps between these two candidates. The ordering therefore appears stable to these specific analysis choices within the training data. This analysis does not cover alternative model forms, hidden scenario dependence, or generator uncertainty.

### 4.4. Structural characteristics and thresholds

The training split contained 120 connection-pool-exhaustion flags among 119,990 rows (0.10%). Rates by database count were non-monotonic: approximately 0.097% for one database, 0.154% for two, 0.068% for three, and zero observed events among 4,414 rows with four databases. Zero observed events do not establish zero risk. Rates by service count were also non-monotonic. Database counts were concentrated at one, and monoliths had no database-count variation.

Deployment summaries showed similar service-count distributions within each architecture. Communication-type rates for connection-pool exhaustion were close: about 0.105% for asynchronous, 0.108% for mixed, and 0.087% for synchronous communication. With only 120 events and no run identifiers, these descriptive rates do not support a communication safety ranking. Earlier within-architecture structural analyses also found small or inconsistent risk changes and no stable practically meaningful threshold. No structural or operational threshold is supported by the available evidence.

### 4.5. Severe labels and root-cause profiles

The exact `error_rate_percent > 15` severe-label separator remains unexplained. Because the data card omits the rule and the generator code is unavailable, severe-risk models and risk patterns remain exploratory. They cannot support an independent severe-failure prediction claim. Recorded root-cause labels vary by state, but they are not independently validated diagnoses and are presented only as supporting profiles.

### 4.6. Multi-agent implementation status

The project includes a deterministic, offline six-role workflow with evidence allowlists, structured outputs, hashes, and bounded calls. It is not a live LLM multi-agent system. No single-agent versus multi-agent comparison was run because no provider, model, or budget was approved. Thus, the project demonstrates constrained evidence orchestration, not that agent collaboration improves analytical quality.

## 5. Discussion

Within this synthetic benchmark, event-driven architecture has the lowest modeled unhealthy-label rate and hybrid the highest across the supported non-monolith service bands and deployment types. The relationship persists when candidates are scored on common training workload profiles, when the model is applied to validation profiles, and across five fold assignments and two workload-support widths. This is evidence of a repeatable association in this dataset, and it provides a scale-conditional benchmark hypothesis for further study.

It is not a production recommendation. The data do not represent independently sampled production deployments, do not provide system/run identifiers or temporal ordering, and omit decision criteria such as cost, maintainability, team capability, and migration risk. Workload overlap reduces one source of incomparable conditions but does not make architecture groups exchangeable. The exact severe-label separator and unverified generation rule further weaken failure-risk interpretation. The reported bootstrap intervals do not capture all uncertainty.

The second primary outcome has a negative result: no meaningful structural or operational risk threshold is established. The connection-pool-exhaustion flag is rare, and observed rates do not change monotonically with service or database count. A threshold should not be forced from sparse, synthetic, contemporaneous labels.

## 6. Limitations

1. Synthetic provenance and license are user-reported; generator and label code were unavailable.
2. Severe labels are perfectly separated by a contemporaneous error-rate rule whose generation mechanism is unverified.
3. No timestamps, system IDs, or run IDs are available; temporal generalization and row dependence cannot be assessed.
4. Validation has already informed earlier project model selection and is not independent confirmation.
5. Bootstrap intervals cover reference-profile sampling only, not model fit, generator variation, or dependence.
6. Architecture groups may differ on unmeasured or residual workload and design factors; no causal effect is identified.
7. Monolith has no cross-architecture size comparator; its database count is constant.
8. Root-cause values are unverified labels, not ground truth.
9. The live LLM multi-agent evaluation remains unperformed.

## 7. Conclusion

The training-only size-specific analysis, secondary validation check, and stability analysis consistently rank event-driven lowest and hybrid highest for the unhealthy snapshot label among the four supported non-monolith architectures in this synthetic dataset. This pattern is a conditional benchmark association, not production advice or a causal result. Monolith cannot be ranked against alternatives because its supported service sizes do not overlap.

The data do not support a meaningful structural or operational threshold. Severe-risk analyses remain exploratory because the data card does not state the label rule and the exact error-rate separator cannot be verified. The appropriate final report is therefore a qualified benchmark comparison, explicit abstentions, and a recommendation to seek independently generated or production data before making operational architecture decisions.

## Reproducibility and data availability

The guided analysis is in `notebooks/main.ipynb`; the frozen split is `results/split_assignments.csv`. The held-out test report in `results/phase2_test_report.md` records the one-time frozen evaluation; it must not be reused for tuning. Project source scripts, result artifacts, license caveat, and implementation status are maintained in `README.md` and `docs/`. No new test-set analysis was performed for this article. The source CSV is user-supplied and remains unchanged.

## References

1. niladriroy0. “Distributed System Architecture Stress & Failure.” Kaggle dataset page. https://www.kaggle.com/datasets/niladriroy0/distributed-system-architecture-stress-and-failure. Dataset details and license were reported by the user; the generator and label rule were not independently verified.
2. Wilson, Edwin B. “Probable Inference, the Law of Succession, and Statistical Inference.” *Journal of the American Statistical Association* 22, no. 158 (1927): 209–212. https://doi.org/10.1080/01621459.1927.10502953.
3. Pedregosa, Fabian, et al. “Scikit-learn: Machine Learning in Python.” *Journal of Machine Learning Research* 12 (2011): 2825–2830. https://jmlr.org/papers/v12/pedregosa11a.html.
4. Efron, Bradley, and Robert J. Tibshirani. *An Introduction to the Bootstrap*. New York: Chapman & Hall, 1993.
