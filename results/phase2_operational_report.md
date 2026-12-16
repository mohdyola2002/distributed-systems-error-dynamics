# Phase 2: Post-deployment operational and recorded-cause profiles

Dataset SHA-256: `5e49baed7ed8110fde29b188b0d8038d13e798731e52239dc0480613b0d59992`  
Split assignment SHA-256: `d418db71f6ab3c0177a4102cc7f270d1388cffd24e22e4fd23d9827a737a7364`  
Scope: training rows only. These are descriptive distributions by recorded state, not pre-deployment predictors or causal explanations.

## Operational metric distributions by architecture and state

Values are median [25th, 75th percentile]; sample size is shown. Operational metrics are measured at/around the snapshot and cannot be used in the primary pre-deployment recommender.

| Architecture | State | n | CPU % | Memory % | Network ms | Packet loss % | Avg latency ms | p95 latency ms | Error rate % |
|---|---|---:|---|---|---|---|---|---|---|
| event_driven | healthy | 11529 | 11.79 [6.37, 18.50] | 48.98 [23.72, 79.46] | 9.65 [4.24, 17.46] | 0.29 [0.00, 0.69] | 144.06 [119.77, 167.32] | 226.66 [186.68, 262.92] | 0.98 [0.29, 1.87] |
| event_driven | degraded | 12340 | 14.74 [8.28, 23.97] | 76.60 [44.25, 100.00] | 39.60 [24.00, 60.31] | 0.31 [0.00, 0.71] | 245.62 [203.24, 305.57] | 408.28 [346.60, 515.18] | 1.21 [0.43, 2.22] |
| event_driven | cascading_failure | 132 | 13.90 [9.35, 22.75] | 58.78 [36.68, 85.85] | 140.75 [130.06, 158.34] | 0.23 [0.00, 0.71] | 541.59 [510.56, 604.25] | 911.34 [788.86, 1061.64] | 28.68 [27.88, 29.61] |
| hybrid | healthy | 6700 | 11.33 [6.12, 17.71] | 45.42 [22.16, 75.49] | 5.97 [2.63, 10.59] | 0.28 [0.00, 0.69] | 155.93 [132.93, 179.95] | 242.23 [205.63, 270.85] | 1.03 [0.30, 2.00] |
| hybrid | degraded | 17324 | 13.92 [7.72, 22.41] | 71.02 [39.43, 99.31] | 30.54 [17.57, 50.41] | 0.30 [0.00, 0.71] | 290.17 [228.05, 390.51] | 477.29 [377.42, 650.28] | 1.23 [0.42, 2.32] |
| hybrid | cascading_failure | 142 | 12.76 [6.57, 21.46] | 65.88 [31.14, 92.70] | 142.15 [129.62, 164.94] | 0.30 [0.00, 0.63] | 854.62 [789.18, 962.96] | 1414.89 [1223.96, 1642.52] | 31.06 [30.33, 32.30] |
| hybrid | total_outage | 1 | 100.00 [100.00, 100.00] | 20.56 [20.56, 20.56] | 41.86 [41.86, 41.86] | 1.96 [1.96, 1.96] | 454.83 [454.83, 454.83] | 877.34 [877.34, 877.34] | 16.70 [16.70, 16.70] |
| microservices | healthy | 8209 | 11.55 [6.17, 18.23] | 45.58 [22.58, 74.95] | 7.25 [3.21, 13.07] | 0.29 [0.00, 0.70] | 150.95 [127.51, 175.35] | 236.73 [201.49, 269.01] | 1.14 [0.34, 2.22] |
| microservices | degraded | 15309 | 14.04 [7.84, 22.92] | 73.03 [40.79, 100.00] | 33.54 [20.08, 53.83] | 0.30 [0.00, 0.71] | 267.44 [216.75, 349.70] | 443.68 [360.89, 584.26] | 1.37 [0.46, 2.51] |
| microservices | cascading_failure | 138 | 14.05 [7.92, 19.72] | 60.95 [32.97, 87.94] | 141.39 [130.60, 159.38] | 0.25 [0.00, 0.73] | 701.88 [645.33, 750.01] | 1163.41 [992.87, 1356.32] | 33.63 [32.81, 34.79] |
| microservices | total_outage | 4 | 100.00 [100.00, 100.00] | 38.65 [17.79, 66.41] | 8.64 [5.59, 13.96] | 1.01 [0.86, 1.23] | 288.62 [261.16, 331.48] | 457.20 [408.08, 505.95] | 15.64 [15.23, 16.21] |
| monolith | healthy | 20913 | 12.29 [6.74, 19.45] | 57.18 [29.14, 88.38] | 17.87 [7.65, 34.51] | 0.30 [0.00, 0.70] | 119.39 [93.17, 140.58] | 189.57 [147.97, 233.41] | 0.84 [0.27, 1.57] |
| monolith | degraded | 3025 | 20.84 [11.72, 36.11] | 93.70 [69.13, 100.00] | 59.08 [35.21, 87.78] | 0.30 [0.00, 0.71] | 188.01 [169.97, 215.31] | 340.42 [315.50, 380.84] | 1.32 [0.54, 2.32] |
| monolith | cascading_failure | 155 | 13.69 [7.84, 20.95] | 72.81 [33.67, 99.09] | 138.60 [127.90, 160.20] | 0.31 [0.00, 0.66] | 247.26 [223.56, 266.59] | 393.78 [338.84, 476.21] | 23.34 [22.82, 24.07] |
| serverless | healthy | 9814 | 11.21 [5.94, 17.60] | 42.00 [20.72, 70.89] | 10.34 [4.49, 19.27] | 0.29 [0.00, 0.69] | 158.62 [137.95, 182.20] | 246.17 [213.24, 272.95] | 1.20 [0.35, 2.34] |
| serverless | degraded | 14080 | 14.74 [8.39, 23.99] | 78.12 [47.32, 100.00] | 33.50 [17.37, 56.08] | 0.31 [0.00, 0.72] | 227.02 [196.39, 269.52] | 384.20 [337.84, 455.97] | 1.54 [0.54, 2.84] |
| serverless | cascading_failure | 164 | 13.59 [7.53, 21.43] | 73.09 [43.07, 96.86] | 138.82 [128.61, 160.23] | 0.29 [0.00, 0.75] | 437.03 [406.02, 481.58] | 742.33 [624.13, 851.00] | 36.30 [35.39, 37.73] |
| serverless | total_outage | 11 | 100.00 [100.00, 100.00] | 76.05 [60.16, 96.38] | 29.65 [9.80, 36.16] | 0.60 [0.55, 0.72] | 335.46 [325.74, 372.38] | 581.11 [508.76, 609.52] | 15.69 [15.55, 15.91] |

## Operational flags and recorded causes

Flag and root-cause counts by state are in `results/phase2_operational_profiles.json`; the flag denominator is the corresponding architecture/state row count.
Recorded `root_cause` is treated as a dataset label, not a verified diagnosis. Flags/cause categories are strongly state-specific in this dataset and may encode outcome information.

## Limits

- Error rate above 15% perfectly separates severe from non-severe labels in the source data; its strong distributional separation is not evidence of an independently validated operational threshold.
- Operational metrics are contemporaneous/post-deployment measurements. These profiles support descriptive diagnosis only and do not establish early warning, causation, or intervention effects.
- No threshold was inferred or selected from these post-deployment distributions.

## Reproduction

```bash
.venv/bin/python scripts/phase2_operational_profiles.py
```
