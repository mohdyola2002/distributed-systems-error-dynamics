# Integrated Research Report

## Project question

Can architecture choice and architecture-specific failure risk be compared across supported system sizes under comparable workloads using the supplied dataset?

## Executive finding

The training-only adjusted comparison found a consistent architecture ordering for the dataset's **unhealthy snapshot label** among non-monolith candidates: event-driven had the lowest estimated rate and hybrid the highest across all three exploratory size bands and all deployment types. The ordering matched the secondary validation ranking in 36 of 36 groups and persisted across five fold assignments and two workload-support widths.

Treat that as a conditional association in this synthetic benchmark. It is not a production recommendation or a causal effect. Monoliths can only be compared at 1–4 services, where no alternative architecture is observed, so the data require abstention from a monolith ranking.

No meaningful structural or operational risk threshold is supported. Severe-label results remain exploratory because the data card omits the label-generation rule and the observed `error_rate_percent > 15` separator could not be verified.

## Evidence summary

| Question | Evidence | Supported conclusion |
|---|---|---|
| Architecture comparison across scale | 36 non-monolith architecture × deployment × size cells pass support. Size-specific standardized unhealthy-label ranges: event-driven 50.3%–51.4%; serverless 57.5%–59.1%; microservices 64.0%–65.4%; hybrid 70.8%–72.3%. | Stable generated-benchmark association; not production guidance or causation. |
| Secondary validation consistency | 20,844 validation reference profiles. Training/validation low-to-high candidate ranks agree in 36/36 cells. Validation AP 0.7671, Brier 0.2129, ROC-AUC 0.6879. | Consistent across these splits, but validation previously informed project model selection; not independent confirmation. |
| Training stability | Five seeded five-fold cross-fits, central 90% and 80% common-workload boxes. 62,858 and 38,921 profiles. Event-driven lowest, hybrid highest in all 18 support × deployment × size groups. | Ordering is stable to fold assignment and these support widths only. Fold ranges omit generator and row-dependence uncertainty. |
| Severe failure risk | Exact `error_rate_percent > 15` separator; label-generation rule unavailable. | Exploratory only; no independent severe prediction claim or operational threshold. |
| Structural/operational threshold | 120 connection-pool-exhaustion flags among 119,990 training rows (0.10%); rates by database and service count are non-monotonic. Earlier structural risk changes were small/inconsistent. | No meaningful risk threshold supported. |
| Recorded root causes | Categories strongly track recorded state and are not independently adjudicated. | Supporting descriptive profiles only, not diagnoses or causes. |
| Multi-agent evaluation | Offline deterministic six-role workflow; no live LLM comparison. | Workflow constraints were tested; agent collaboration quality was not evaluated. |

## Analysis protocol and boundaries

The CSV contains 200,000 rows and 21 columns, no missing cells or exact duplicate rows, and has SHA-256 `5e49baed7ed8110fde29b188b0d8038d13e798731e52239dc0480613b0d59992`. The user describes it as synthetic, rule-based, system-informed snapshots and reports a CC BY-SA 4.0 license. Source card, generator, license, and label code were not independently verified. The file has no system/run IDs or timestamps.

The frozen split assigns 119,990 rows to training, 39,991 to validation, and 40,019 to test. New scale-specific fitting and stability analyses use training only. The validation check applies the frozen model form without tuning; validation had previously informed earlier model selection, so the result is secondary. The held-out test protocol was run once and is retained only for its original final report. No new test analysis was performed.

The cross-fitted logistic model uses architecture × training-derived size band, deployment, and four workload variables. It excludes error rate, operational metrics, and failure flags. It scores each candidate on the same workload profiles inside a deployment-specific common support box. Paired bootstrap intervals cover reference-profile sampling only; they omit model-fitting, generator, and possible row-dependence uncertainty.

## Recommendation and risk interpretation

For a student benchmark conclusion, report that event-driven systems show the lowest unhealthy snapshot-label rate and hybrid systems the highest among eligible non-monolith systems at the observed sizes and workloads. State that this pattern is synthetic-data-specific and does not support selecting an architecture in production. For monoliths at 1–4 services, abstain from comparative ranking because the dataset has no comparator.

For the risk-threshold outcome, report **no supported threshold**. The severe label is structurally suspect and must remain exploratory. Connection-pool exhaustion is too rare for a communication-type safety ranking. No causal, future-prediction, operational alert, or validated root-cause claim is supported.

## Project artifacts

- Guided analysis: `notebooks/main.ipynb`
- Research-paper source: `results/research_paper_article.md`
- Word article: `results/research_paper.docx`
- PowerPoint: `results/research_presentation.pptx`
- Existing one-time test report: `results/phase2_test_report.md`
- Structural and operational reports: `results/phase2_structural_report.md`, `results/phase2_operational_report.md`
- Evidence-bound workflow: `scripts/phase3_agent_workflow.py` and `results/phase3_agent_workflow.json`

The test split must not be reused to alter features, models, scale bands, cutoffs, or thresholds. The severe-label rule, synthetic provenance, and absent row identifiers remain major limitations.
