# Phase 2: One-time held-out test evaluation

Dataset SHA-256: `5e49baed7ed8110fde29b188b0d8038d13e798731e52239dc0480613b0d59992`  
Split assignment SHA-256: `d418db71f6ab3c0177a4102cc7f270d1388cffd24e22e4fd23d9827a737a7364`  
Test plan SHA-256: `65e6e97e2aa70df5a76198fb62681039ea38ab0b0e12271ab506138141a40b8f`  
Test population: 40,019 rows overall; 31,985 supported non-monolith rows for recommendation models.

Models and classification cutoffs were frozen from validation before this evaluation. Test outcomes were used only for final reporting; no model, feature, cutoff or threshold was changed afterward.

## Recommendation model performance

| Target | Frozen model | Events / n | Prevalence (95% Wilson) | AP (test prevalence baseline) | ROC-AUC (95% CI) | Brier (constant train-prevalence Brier; 95% CI) | Calibration intercept / slope | Frozen validation cutoff | Precision | Recall | F1 |
|---|---|---:|---|---|---|---|---|---:|---:|---:|---:|
| unhealthy | logistic_interactions | 19896 / 31,985 | 0.6220 (0.6167–0.6273) | 0.7991 (0.6220; 0.7948–0.8038) | 0.7108 (0.7057–0.7165) | 0.205285 (0.235106; 0.203742–0.206700) | -0.011 / 1.021 | 0.3789 | 0.656 | 0.945 | 0.775 |
| severe | random_forest | 207 / 31,985 | 0.0065 (0.0057–0.0074) | 0.0329 (0.0065; 0.0158–0.0651) | 0.5303 (0.4866–0.5703) | 0.006426 (0.006430; 0.006424–0.006429) | -0.187 / 0.955 | 0.0081 | 0.073 | 0.068 | 0.070 |

## Per-architecture test support and discrimination

These are evaluation summaries by candidate architecture, not comparative recommendations.

| Target | Architecture | Events / n | Prevalence | AP | ROC-AUC | Brier |
|---|---|---:|---:|---:|---:|---:|
| unhealthy | event_driven | 4160 / 8,004 | 0.5197 | 0.7045 | 0.6847 | 0.223412 |
| unhealthy | hybrid | 5827 / 8,062 | 0.7228 | 0.8466 | 0.6837 | 0.184251 |
| unhealthy | microservices | 5154 / 7,891 | 0.6531 | 0.7909 | 0.6680 | 0.209118 |
| unhealthy | serverless | 4755 / 8,028 | 0.5923 | 0.7973 | 0.7293 | 0.204570 |
| severe | event_driven | 45 / 8,004 | 0.0056 | 0.0060 | 0.4973 | 0.005591 |
| severe | hybrid | 51 / 8,062 | 0.0063 | 0.0373 | 0.5220 | 0.006284 |
| severe | microservices | 50 / 7,891 | 0.0063 | 0.0492 | 0.5182 | 0.006291 |
| severe | serverless | 61 / 8,028 | 0.0076 | 0.0603 | 0.5603 | 0.007534 |

## Structural model confirmation

On test, compare within-architecture workload/deployment-only models with models adding service-count group and database group. Positive Brier improvement means structure helped. The paired bootstrap interval is for the Brier difference (base minus structural). This is confirmatory reporting only; it does not authorize threshold or feature changes.

| Architecture | Target | Events / n | Brier: workload only | Brier: + structure | Difference (95% paired bootstrap) |
|---|---|---:|---:|---:|---|
| event_driven | unhealthy | 4160 / 8,004 | 0.223543 | 0.223673 | -0.000129 (-0.000299–+0.000031) |
| event_driven | severe | 45 / 8,004 | 0.005590 | 0.005591 | -0.000001 (-0.000002–+0.000000) |
| hybrid | unhealthy | 5827 / 8,062 | 0.184315 | 0.184381 | -0.000066 (-0.000182–+0.000056) |
| hybrid | severe | 51 / 8,062 | 0.006286 | 0.006286 | -0.000000 (-0.000002–+0.000001) |
| microservices | unhealthy | 5154 / 7,891 | 0.209099 | 0.209196 | -0.000097 (-0.000198–+0.000005) |
| microservices | severe | 50 / 7,891 | 0.006297 | 0.006296 | +0.000001 (+0.000000–+0.000003) |
| monolith | unhealthy | 1063 / 8,034 | 0.097123 | 0.097108 | +0.000015 (-0.000021–+0.000049) |
| monolith | severe | 53 / 8,034 | 0.006555 | 0.006556 | -0.000001 (-0.000002–+0.000001) |
| serverless | unhealthy | 4755 / 8,028 | 0.204535 | 0.204770 | -0.000235 (-0.000410–-0.000054) |
| serverless | severe | 61 / 8,028 | 0.007487 | 0.007490 | -0.000003 (-0.000030–+0.000021) |

## Interpretation

- The unhealthy model's AP and Brier results are stronger than the rare severe model. Interpret both as classification of labels in this synthetic snapshot dataset, not future production failures.
- Severe-event ROC-AUC and thresholded recall remain weak; the predicted severe risk differences are not a useful basis for architecture recommendations. The severe target's perfect 15% error-rate separator remains inconsistent with the user-provided nonlinear-label description.
- Structural terms do not show stable incremental predictive value across architectures. Validation-adjusted service-group risk ranges stayed below the provisional five-point unhealthy threshold; held-out results do not support a meaningful structural threshold. No severe threshold was specified or claimed.
- Monolith remains restricted to 1–4 services. There are no same-size alternatives in the data, so comparative recommendations at those sizes are unsupported; exclude monolith at 5+ services.
- Bootstrap intervals assume independent test rows. The CSV contains no system IDs or timestamps, so dependence and future-prediction performance cannot be assessed.

## Reproduction

```bash
MPLCONFIGDIR=.mplconfig XDG_CACHE_HOME=.cache .venv/bin/python scripts/phase2_final_evaluation.py
.venv/bin/python scripts/phase2_render_test_report.py
```

The evaluation script was run once. Do not rerun against this test split for further tuning.
