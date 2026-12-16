# Phase 2: Training-split descriptive EDA

Dataset SHA-256: `5e49baed7ed8110fde29b188b0d8038d13e798731e52239dc0480613b0d59992`  
Scope: training split only; validation/test outcomes were not used for EDA or decisions.

## Architecture and state counts (training)

| Architecture | n | Healthy | Degraded | Cascading | Total outage | Unhealthy rate (95% Wilson) | Severe rate (95% Wilson) |
|---|---:|---:|---:|---:|---:|---:|---:|
| event_driven | 24001 | 11529 | 12340 | 132 | 0 | 0.5196 (0.5133–0.5260) | 0.0055 (0.0046–0.0065) |
| hybrid | 24167 | 6700 | 17324 | 142 | 1 | 0.7228 (0.7171–0.7284) | 0.0059 (0.0050–0.0070) |
| microservices | 23660 | 8209 | 15309 | 138 | 4 | 0.6530 (0.6470–0.6591) | 0.0060 (0.0051–0.0071) |
| monolith | 24093 | 20913 | 3025 | 155 | 0 | 0.1320 (0.1278–0.1363) | 0.0064 (0.0055–0.0075) |
| serverless | 24069 | 9814 | 14080 | 164 | 11 | 0.5923 (0.5860–0.5984) | 0.0073 (0.0063–0.0084) |

## Structural and workload summaries (training)

Values are min / median / max; workload distributions are not structural size.

| Architecture | Services | Databases | Requests/sec | Payload KB | Read/write | Peak multiplier |
|---|---|---|---|---|---|---|
| event_driven | 5.00 / 32.00 / 59.00 | 1.00 / 1.00 / 4.00 | 7.02 / 149.55 / 2319.12 | 2.00 / 75.71 / 150.00 | 0.40 / 0.67 / 0.95 | 1.00 / 2.50 / 4.00 |
| hybrid | 5.00 / 32.00 / 59.00 | 1.00 / 1.00 / 4.00 | 7.37 / 147.49 / 3199.84 | 2.00 / 76.27 / 149.99 | 0.40 / 0.68 / 0.95 | 1.00 / 2.49 / 4.00 |
| microservices | 5.00 / 32.00 / 59.00 | 1.00 / 1.00 / 4.00 | 8.33 / 147.70 / 2699.24 | 2.02 / 75.42 / 149.99 | 0.40 / 0.67 / 0.95 | 1.00 / 2.49 / 4.00 |
| monolith | 1.00 / 3.00 / 4.00 | 1.00 / 1.00 / 1.00 | 6.62 / 147.22 / 1963.11 | 2.01 / 74.59 / 149.99 | 0.40 / 0.67 / 0.95 | 1.00 / 2.50 / 4.00 |
| serverless | 5.00 / 32.00 / 59.00 | 1.00 / 1.00 / 4.00 | 10.55 / 149.53 / 1854.88 | 2.02 / 75.67 / 149.98 | 0.40 / 0.68 / 0.95 | 1.00 / 2.47 / 4.00 |

## Recorded root causes (training)

Counts by architecture and state. Root cause is a recorded label, not verified causal attribution.

| Architecture | State | Root cause | n |
|---|---|---|---:|
| event_driven | cascading_failure | network_partition | 47 |
| event_driven | cascading_failure | service_dependency_failure | 85 |
| event_driven | degraded | cpu_saturation | 49 |
| event_driven | degraded | database_lock | 6 |
| event_driven | degraded | network_partition | 95 |
| hybrid | cascading_failure | network_partition | 55 |
| hybrid | cascading_failure | service_dependency_failure | 87 |
| hybrid | degraded | cpu_saturation | 53 |
| hybrid | degraded | database_lock | 8 |
| hybrid | degraded | network_partition | 101 |
| hybrid | total_outage | cpu_saturation | 1 |
| microservices | cascading_failure | cpu_saturation | 2 |
| microservices | cascading_failure | network_partition | 47 |
| microservices | cascading_failure | service_dependency_failure | 89 |
| microservices | degraded | cpu_saturation | 49 |
| microservices | degraded | database_lock | 5 |
| microservices | degraded | network_partition | 117 |
| microservices | total_outage | cpu_saturation | 4 |
| monolith | cascading_failure | cpu_saturation | 1 |
| monolith | cascading_failure | network_partition | 47 |
| monolith | cascading_failure | service_dependency_failure | 107 |
| monolith | degraded | cpu_saturation | 55 |
| monolith | degraded | database_lock | 6 |
| monolith | degraded | network_partition | 100 |
| serverless | cascading_failure | cpu_saturation | 7 |
| serverless | cascading_failure | network_partition | 58 |
| serverless | cascading_failure | service_dependency_failure | 99 |
| serverless | degraded | cpu_saturation | 41 |
| serverless | degraded | database_lock | 5 |
| serverless | degraded | network_partition | 109 |
| serverless | total_outage | cpu_saturation | 11 |

## Training prevalence baselines

- Unhealthy prevalence: 0.523585.
- Severe prevalence: 0.006226.
- These are reference rates only, not fitted models or architecture rankings.

## Interpretation limits

The user-provided data description calls rows snapshots, but the CSV has no timestamp or system/run identifier. This split is stratified by architecture and state at row level and cannot measure future prediction or prevent hidden scenario-level dependence. Architecture risks are conditional associations. Monolith is only observed at 1–4 services; because no other architecture occurs at those sizes, abstain from a comparative architecture recommendation there. Exclude monolith at 5+ services.

The Phase 1 label audit found `error_rate_percent > 15` perfectly separates severe from non-severe rows. This is a target-proxy warning that must be resolved against generation rules before interpreting model performance.
