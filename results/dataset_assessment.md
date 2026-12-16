# Phase 1: Dataset validation and research feasibility assessment

**Assessment date:** 2026-12-16  
**Status:** CSV audit completed; user supplied synthetic-data provenance and CC BY-SA 4.0 licence information. The source card/generator and label-generation semantics are not independently verified, and real-world validity is not claimed. This is a dataset and research-feasibility audit, not model training. No predictive models, thresholds, or architecture recommendations were produced.

## Executive finding

The CSV checksum, shape, counts, missingness, exact duplicates, ranges, documented cross-tabs, and a conservative joint workload support check were independently reproduced. The user describes the data as synthetic, system-informed snapshots, generated with rule-based behavior models, and licensed CC BY-SA 4.0. This provenance is recorded as user-provided; generator/source metadata remain unverified. The data support descriptive analysis and conditional associations within these rows. They have meaningful shared workload support across five architectures within each deployment category, but size-comparable architecture comparisons involving monolith are not supported by observed service counts. The user-provided claim that labels emerge from nonlinear interactions conflicts with the exact empirical error-rate separation of severe labels. Phase 1 findings are ready for review; **stop before full implementation pending explicit user approval**.

The largest design limitation is structural confounding by construction: service count for monolith is 1–4 while every other architecture spans 5–59; database count is fixed at one for monolith and 1–4 for the others. Per the user's direction, architecture eligibility must be restricted to feasible observed sizes: monolith is eligible only for 1–4 services, and non-monolith candidates only for 5–59 services. Since no architecture family overlaps monolith on service count, the data cannot compare monolith against alternatives at the same size. At 1–4 services, report the monolith-only observed candidate as unsupported for comparative recommendation (abstain); at 5+ services exclude monolith. Shared workload support does not solve the structural-size mismatch or establish causal effects.

## Scope and evidence reviewed

Read `AGENTS.md`, `README.md`, and all eight files in `docs/`: `ARCHITECTURE.md`, `DATASETS.md`, `DECISIONS.md`, `IMPLEMENTATION_PLAN.md`, `METHODOLOGY.md`, `PROGRESS.md`, `PROJECT_CONTEXT.md`, and `PROPOSAL.md`.

The CSV was supplied at the expected path. Python 3.13.6 was used with the standard library; pandas was unavailable, so the audit uses a deterministic stdlib script. The Kaggle URL cited in `docs/DATASETS.md` opened but exposed no readable dataset-card content in this review. A secondary publication describes the Kaggle data as 200,000 snapshots and 21 columns, consistent with the local audit but not validating the generating process ([publication](https://www.svedbergopen.com/index.php/ijaiml/article/download/711/551)). The project directory is not a Git repository (`git status --short` failed). The user subsequently supplied a dataset description stating synthetic, system-informed snapshot data, generated with rule-based behavior models inspired by real systems/SRE, no production origin or personal/proprietary data, and CC BY-SA 4.0. These are attributed to the user pending independent source-card/generator inspection.

## Reproduction status

| Check | Handover claim | Phase 1 result |
|---|---|---|
| File / SHA-256 | Expected CSV; `5e49baed7ed8110fde29b188b0d8038d13e798731e52239dc0480613b0d59992` | Present, 22,156,205 bytes; SHA-256 matches exactly |
| Rows/columns/schema | 200,000 / 21 | Reproduced; all 21 headers match the documented schema and expected order |
| Missingness / exact duplicate rows | 0 / 0 | Reproduced |
| Numeric parsing / broad ranges | Not fully tabulated in handover | All numeric fields parse; services/databases are integral; audited broad logical bounds had no violations |
| Architecture/state, structural and cause tables | Values in `docs/DATASETS.md` | Reproduced in `results/phase1_audit.json`; counts match |
| Exact repeated design profiles | Not stated | 200,000 unique architecture/deployment/communication/size/workload profiles; no exact repeats |
| Label-boundary and proxy checks | Boundary ranges in `docs/DATASETS.md` | Reproduced; error rate >15% perfectly separates severe from non-severe rows; some flags/causes are highly state-specific |
| Joint workload support | Not stated | Shared central-90%-interval box exists for all five architectures within each deployment category; see below |

Reproducible command: `python3 scripts/phase1_dataset_audit.py`. It writes `results/phase1_audit.json`, including file hash, schema, row-level audit summaries, counts, label probes, and support counts. Runtime: Python 3.13.6, standard library only; audit completed successfully. The initial pandas import probe failed because pandas is not installed; no dependencies were installed. Raw CSV was not modified.

## Preliminary findings from the handover (unverified)

The audit reproduced 200,000 rows, 21 columns, no missing cells or exact duplicate rows, and these outcomes:

- Severe states (`cascading_failure` + `total_outage`): 1,253 / 200,000 (0.6265%).
- Unhealthy states (all states except `healthy`): 104,721 / 200,000 (52.3605%).
- Monolith services: 1–4; other architecture service counts: 5–59.
- Monolith database count: always 1; other architecture counts: 1–4.
- Marginal `requests_per_second` ranges overlap broadly across architectures.
- Sharp latency/error-rate boundaries between labels are reported, including degraded maximum error rate 15.00% and cascading failure minimum 15.01%.
- The documented cause table shows `service_dependency_failure` only for cascading failures, while `network_partition` occurs across severe and non-severe states; `root_cause=none` is reported for healthy and degraded observations.

The counts match `docs/DATASETS.md`. In the actual rows, `error_rate_percent > 15` occurs in all 1,253 severe rows and no healthy/degraded row, perfectly distinguishing severe from non-severe labels. Healthy rows all have error rate ≤5%; no causal or generating rule is established by that fact alone. `retry_storm_detected=1` occurs in 1,211/1,223 cascading failures and no other states; `circuit_breaker_open=1` occurs in 952/1,223 cascading failures and no other states; `service_dependency_failure` is recorded for 774/1,223 cascading failures and no other states. These are strong label-proxy/leakage signals and make proxy-inclusive classification uninformative. The user's description says labels emerge from nonlinear metric interactions rather than simple thresholds. The perfect severe/error-rate separation is inconsistent with that claim in the observed data; inspect generation/label code and clarify whether labels or error rates were postprocessed. The user identifies the dataset as synthetic; this status is user-reported, not independently verified from source materials.

## Label validity, timing, and leakage

The handover lists no timestamp, system/run identifier, architecture configuration identity, or event sequence. Consequently:

1. **Future prediction is not established.** The user says each row represents a snapshot at a given moment, but the CSV has no timestamp, system/run ID, or explicit temporal ordering. A random train/test split can estimate within-snapshot classification only, not future failure prediction or deployment generalization.
2. **State validity is uncertain.** The user-provided description says labels arise from nonlinear interactions rather than simple thresholds. The exact separation at error rate >15% for severe vs non-severe outcomes conflicts with that description and strongly suggests a threshold proxy or joint generation relationship. It does not by itself prove the label-generation rule. Obtain code and field timing.
3. **Direct/indirect leakage is empirically strong.** Error rate >15% perfectly identifies severe states in this file. `retry_storm_detected`, `circuit_breaker_open`, and the service-dependency cause are nearly/exactly state-specific as detailed above. Latency, error, resource metrics, flags, and root cause must be excluded from pre-deployment recommendation features. The proposed feature policy correctly excludes these. Predictive use is not justified without timing evidence.
4. **Recorded causes are not verified diagnoses.** Treat `root_cause` as a dataset label. Its meaning, exclusivity, generation rule, and relation to state/flags remain unknown; cross-tabs alone do not establish causal mechanisms.
5. **Independence is unverified.** With no IDs or timestamps, repeated scenarios or near duplicates across rows cannot be ruled out, and row bootstrap/splits may overstate effective sample size. A fixed random split is only a provisional within-snapshot evaluation.

## Support and comparability

The audit defines a conservative support diagnostic: within each deployment category, intersect each workload variable's architecture-specific 5th–95th percentile interval for requests/sec, payload, read/write ratio, and peak multiplier; count rows per architecture that lie inside all four intersections. It finds nonempty intersections for all three deployments. Per architecture/deployment, the joint box contains 8,259–8,878 rows for cloud, 8,526–8,762 for hybrid, and 8,582–8,878 for on-prem. Combined severe counts (cascading + outage) inside these boxes range 39–70 per architecture/deployment. The corresponding intersection ranges are broad (approximately 47.5–460.7 requests/sec; 9.2–142.2 KB payload; 0.43–0.92 read/write ratio; 1.15–3.84 peak multiplier). This establishes useful observed joint workload support for descriptive conditional comparison, not density balance, exchangeability, causal identification, or support at every workload point. Total outages are absent inside these boxes.

The structural ranges are disjoint between monolith and all other types. Thus:

- A recommendation for a 1–4-service system can potentially compare architectures only if candidate feasibility and workload support exist; the observed data contain no non-monolith systems in this size band.
- A recommendation for a 5+ service system cannot compare monolith using observed examples. Any monolith estimate there would be extrapolation and must abstain.
- Within-architecture service-count association can be investigated for the non-monolith types only over their observed ranges, subject to support and confounding. It cannot establish a cross-architecture size effect.
- A monolith database-count effect is not estimable because that feature is constant. For the other architectures, database counts may have sparse joint combinations with services/workload; inspect cell support first.

Severe events number 1,253 overall, but only 30 are total outages and none fall in the broad joint support boxes. Combined severe support in those boxes exceeds the methodology's provisional 10-event count, though intervals and more local cells may still be unstable. The 100-observation/10-event local threshold is a screening rule, not proof of precise estimates. No model-based risks or thresholds were calculated.

## Feasibility by research outcome

| Outcome | Feasibility from documented design | Conditions / current limitation |
|---|---|---|
| 1. Recommend architectures for comparable workloads | **Conditional observed-data comparisons among non-monolith types are feasible for some profiles** | Joint workload/deployment support exists, but support is not causal identification. Apply feasible-size gate: monolith only at 1–4 services; other types only at 5–59. There is no size-matched architecture comparison for monolith: abstain at 1–4 due to a single observed candidate, exclude monolith at 5+. Real-world recommendations are not supported. |
| 2. Architecture-specific structural/operational risk and thresholds | **Within-type association analysis is feasible; validated thresholds remain unproven** | Row-level support is substantial for non-monolith structures, but severe/outage events are sparse and outcome labels show proxy signals. Monolith database effect is impossible; thresholds must be prespecified and validated with uncertainty. A null/unstable threshold is a valid result. |
| Supporting root-cause profile | **Descriptive only, pending label audit** | Verify label/flag relationships and provenance. Report counts with denominators; no causal diagnosis. |
| Future failure prediction | **Not supported by current schema** | User describes snapshots, but there is no timestamp, system ID, sequence, or pre-outcome measurement evidence. |
| Real-world operational recommendation | **Not supported** | User identifies synthetic system-informed data and CC BY-SA 4.0 licence. This can support a synthetic benchmark study, not production claims or external validity. |

## Provenance, licence, and reproducibility

The only cited source is the Kaggle page: https://www.kaggle.com/datasets/niladriroy0/distributed-system-architecture-stress-and-failure. It exposed no readable metadata in this review. The user supplied these details: synthetic and system-informed; generated by rule-based behavior models inspired by distributed systems/SRE; not production data; no personal or proprietary information; CC BY-SA 4.0. Record these as user-provided dataset metadata. The checksum matches the handover claim. The generator, exact source-card version, and label semantics still need verification. The user-stated licence allows reuse under its terms; verify attribution/share-alike obligations before redistribution.

## Recommendations and required evidence to resume

1. Obtain source-card version/date and generation/label code or documentation, especially to reconcile the stated nonlinear label semantics with the observed 15% error-rate separator.
2. Clarify whether snapshots are independent generated scenarios or have temporal/system relationships hidden outside this CSV. The current schema cannot support a future-prediction claim.
3. Restrict candidate eligibility by observed feasible size. Monolith is allowed only at 1–4 services; because there are no other architecture examples at those sizes, abstain from a comparative ranking there. Exclude monolith for 5+ services. Compare remaining architecture types only in jointly supported workload/deployment regions.
4. Treat the dataset as a synthetic conditional-association benchmark. Exclude outcome-side fields from recommendation inputs. Refine estimands and prespecify thresholds/minimum support before test evaluation. Report total outage separately due to 30 observations and no support in central boxes.
5. If you approve Phase 2, implement the approved methodology with a frozen feature policy, split, seed, support rules, estimands, and validation thresholds. No models have yet been trained.

## Decision

**Stop at Phase 1 pending approval.** The checksum and empirical workload support are verified. The user-provided provenance describes a synthetic benchmark under CC BY-SA 4.0. The methodology can support conditional, support-restricted comparisons among architectures within their observed structural sizes and within-architecture risk associations. It cannot support causal or future prediction claims; size-comparable monolith-versus-other comparisons are unavailable; and the error-rate/label discrepancy requires documentation. No model training or full implementation has begun. Review this assessment and explicitly approve or revise scope before Phase 2.
