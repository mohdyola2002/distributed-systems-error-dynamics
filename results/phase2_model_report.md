# Phase 2: Validation-only recommendation model results

Dataset SHA-256: `5e49baed7ed8110fde29b188b0d8038d13e798731e52239dc0480613b0d59992`  
Split assignment SHA-256: `d418db71f6ab3c0177a4102cc7f270d1388cffd24e22e4fd23d9827a737a7364`  
Software: Python 3.13.6, NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.10.0, Matplotlib 3.11.2

**Evaluation boundary:** model fitting and calibration use training rows only; reported model metrics and risk profiles use validation rows. Test rows were not parsed into features or predicted. No final recommendation is made from validation alone.

## Model comparison

All models use non-monolith rows with at least five services. Inputs are candidate architecture, deployment type, requests/sec, payload, read/write ratio and peak multiplier. Outcome proxies, root cause and service/database counts are excluded; service count is an eligibility gate. Probabilities are sigmoid calibrated using five-fold stratified CV within training. No class weighting or resampling was used.

| Outcome | Model | AP (prevalence baseline) | ROC-AUC | Brier (constant train-prevalence Brier) | Calibration intercept / slope | Validation max-F1 threshold (F1; precision; recall) |
|---|---|---:|---:|---:|---|---|
| unhealthy | logistic_interactions | 0.793424 (0.621945) | 0.7053 | 0.206956 (0.235129) | 0.013 / 0.981 | 0.3789 (0.774; 0.655; 0.945) |
| unhealthy | random_forest | 0.792286 (0.621945) | 0.7051 | 0.206990 (0.235129) | 0.009 / 0.990 | 0.3962 (0.774; 0.662; 0.932) |
| severe | logistic_interactions | 0.014801 (0.006101) | 0.4988 | 0.006080 (0.006064) | -0.189 / 0.963 | 0.0221 (0.052; 0.095; 0.036) |
| severe | random_forest | 0.014365 (0.006101) | 0.5596 | 0.006061 (0.006064) | -0.190 / 0.966 | 0.0081 (0.049; 0.046; 0.051) |

Frozen validation selection for **unhealthy**: `logistic_interactions`. Lowest validation Brier among candidates beating the constant-prevalence Brier and validation AP baseline.

Frozen validation selection for **severe**: `random_forest`. Lowest validation Brier among candidates beating the constant-prevalence Brier and validation AP baseline.

The max-F1 cutoff is a classification metric threshold only; it is not a system-risk or operational trigger. Average precision for severe events is only modestly above the rare-event prevalence baseline and ROC-AUC is weak. The selected severe model improves Brier score over a constant-prevalence predictor only slightly; do not interpret it as a useful severe-risk recommender without stronger evidence.

## Conditional risks among non-monolith candidates

For each deployment category, all candidates are scored on the same validation workload profiles inside a four-feature central support box estimated from training. Values are standardized over these reference profiles. Intervals are paired bootstrap intervals over validation profile sampling only; they exclude model fitting, row dependence and generator uncertainty. Predicted ordering is exploratory and not a final architecture recommendation.

| Deployment | Outcome | Candidate | Mean predicted risk | Profile-only 95% interval |
|---|---|---|---:|---:|
| cloud | unhealthy | event_driven | 0.511590 | 0.508475–0.514789 |
| cloud | unhealthy | hybrid | 0.713087 | 0.710587–0.715589 |
| cloud | unhealthy | microservices | 0.650221 | 0.647435–0.653047 |
| cloud | unhealthy | serverless | 0.584961 | 0.580836–0.589092 |
| cloud | severe | event_driven | 0.006028 | 0.006014–0.006043 |
| cloud | severe | hybrid | 0.006215 | 0.006199–0.006228 |
| cloud | severe | microservices | 0.006208 | 0.006194–0.006221 |
| cloud | severe | serverless | 0.006204 | 0.006189–0.006219 |
| hybrid | unhealthy | event_driven | 0.506543 | 0.503040–0.509334 |
| hybrid | unhealthy | hybrid | 0.724161 | 0.721597–0.726298 |
| hybrid | unhealthy | microservices | 0.646121 | 0.643085–0.648665 |
| hybrid | unhealthy | serverless | 0.584417 | 0.579959–0.588058 |
| hybrid | severe | event_driven | 0.006093 | 0.006077–0.006108 |
| hybrid | severe | hybrid | 0.005745 | 0.005730–0.005760 |
| hybrid | severe | microservices | 0.005975 | 0.005960–0.005989 |
| hybrid | severe | serverless | 0.006194 | 0.006175–0.006212 |
| on_prem | unhealthy | event_driven | 0.510617 | 0.507542–0.513763 |
| on_prem | unhealthy | hybrid | 0.715142 | 0.712693–0.717668 |
| on_prem | unhealthy | microservices | 0.647244 | 0.644472–0.650100 |
| on_prem | unhealthy | serverless | 0.582328 | 0.578378–0.586447 |
| on_prem | severe | event_driven | 0.005839 | 0.005824–0.005853 |
| on_prem | severe | hybrid | 0.006065 | 0.006050–0.006081 |
| on_prem | severe | microservices | 0.005967 | 0.005952–0.005981 |
| on_prem | severe | serverless | 0.006144 | 0.006130–0.006158 |

## Feasibility and interpretation

- The comparison model excludes monolith because it has no service-count overlap with alternatives. Per the frozen gate, monolith is observed only at 1–4 services; at those sizes the data provide no competing architecture, so abstain from comparative ranking. Exclude monolith at 5+ services.
- Training support in each deployment-specific workload box exceeded the provisional 100-row and 10-event/non-event minimum for each non-monolith candidate and both targets. The validation profile counts were: cloud=6906; hybrid=6942; on_prem=6996.
- The severe target has a 15% error-rate perfect separator in the source rows, while the input policy excludes error rate. That label-rule discrepancy remains unresolved and limits interpretation of even feature-clean models.
- The dataset is synthetic and has no timestamps or system IDs. These are conditional associations for this generated snapshot benchmark, not future prediction, causal effects or production recommendations.
- The 5 percentage-point threshold criterion applies only to unhealthy risk changes; severe-risk threshold criteria remain unspecified. No structural/operational threshold was selected in this model step.

## Figures

- `figures/phase2_validation_calibration.png` — validation calibration curves.
- `figures/phase2_conditional_risks.png` — validation-profile risk estimates with profile-sampling intervals.

## Reproduction

```bash
MPLCONFIGDIR=.mplconfig .venv/bin/python scripts/phase2_models.py
.venv/bin/python scripts/phase2_render_report.py
```

No test metrics were computed. The test set remains sealed pending completion of model/threshold review.
