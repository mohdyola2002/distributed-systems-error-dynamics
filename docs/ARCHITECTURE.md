# Multi-agent architecture
Use LangGraph with typed shared state (Pydantic or TypedDict), bounded tool calls, structured evidence records and deterministic validation. One LLM can serve all roles; provider not yet selected. Data preparation is a deterministic node, not a fake agent.

Flow: audit/preprocess -> orchestrator -> structural + workload + reliability + root-cause agents -> threshold agent -> recommendation agent -> validation -> bounded feedback or final report.

| Role | Tools and outputs |
|---|---|
| Orchestrator | Routes tasks, checks dependencies, requests missing evidence; run manifest |
| Structural Analysis | Grouped size distributions, adjusted within-architecture models; structural profiles |
| Workload Analysis | Quantiles, joint overlap, eligible scenarios; support matrix |
| Reliability Analysis | Health rates, calibrated risk models, held-out metrics; risk estimates |
| Root Cause Analysis | Cause/state cross-tabs, proxy audit; cause profiles |
| Threshold Analysis | Candidate changes, bootstrap stability, held-out checks; threshold or null finding |
| Recommendation | Supported risk ranking, uncertainty, abstention; evidence-linked recommendations |

State fields: run_id, dataset_hash, split_id, task_id, feature_policy, evidence_registry, support_flags, findings, warnings, retry_count, budget. Evidence record: ID, tool/version, parameters, split, artifact path, denominator, estimate, interval, limitations. Validate numeric claims against registry, reject unsupported thresholds/rankings, cap feedback at two iterations and stop with explicit unresolved issues. Never send raw CSV or secrets to LLM; only bounded aggregates. Tool functions are allowlisted and unit tested. Persist structured JSON and logs. Deterministic baseline must run without API. Optional Streamlit UI takes predeployment workload/deployment and displays eligible candidates, risks, intervals and abstentions; never presents illustrative data as trained output.
