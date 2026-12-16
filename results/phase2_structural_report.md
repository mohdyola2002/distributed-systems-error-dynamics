# Phase 2: Within-architecture structural risk analysis

Dataset SHA-256: `5e49baed7ed8110fde29b188b0d8038d13e798731e52239dc0480613b0d59992`  
Split assignment SHA-256: `d418db71f6ab3c0177a4102cc7f270d1388cffd24e22e4fd23d9827a737a7364`  
Analysis plan SHA-256: `ca4c44de9864a4c8772fba0f48b4dd1def60f5f77927b4b6348813b0527a5c35`  
Scope: train-fitted, validation-assessed; test rows were not used.

## Incremental predictive contribution of structure

For each architecture and target, compare a workload/deployment-only calibrated logistic model with one adding service-count quantile group and a one-versus-multiple database indicator. Positive Brier difference means adding structure improved validation Brier; negative means it worsened. These are predictive comparisons, not causal estimates.

| Architecture | Outcome | Validation prevalence | Brier: workload only | Brier: + structure | Improvement from structure | AP: workload only | AP: + structure |
|---|---|---:|---:|---:|---:|---:|---:|
| event_driven | unhealthy | 0.5196 | 0.225569 | 0.225673 | -0.000103 | 0.6993 | 0.6989 |
| event_driven | severe | 0.0055 | 0.005470 | 0.005471 | -0.000001 | 0.0060 | 0.0058 |
| hybrid | unhealthy | 0.7227 | 0.184918 | 0.184930 | -0.000012 | 0.8431 | 0.8429 |
| hybrid | severe | 0.0058 | 0.005802 | 0.005803 | -0.000001 | 0.0074 | 0.0063 |
| microservices | unhealthy | 0.6531 | 0.209779 | 0.209819 | -0.000040 | 0.7914 | 0.7914 |
| microservices | severe | 0.0060 | 0.005924 | 0.005924 | +0.000000 | 0.0063 | 0.0065 |
| monolith | unhealthy | 0.1319 | 0.095340 | 0.095362 | -0.000022 | 0.4285 | 0.4283 |
| monolith | severe | 0.0064 | 0.006312 | 0.006313 | -0.000001 | 0.0062 | 0.0060 |
| serverless | unhealthy | 0.5922 | 0.207727 | 0.207681 | +0.000046 | 0.7821 | 0.7821 |
| serverless | severe | 0.0071 | 0.006911 | 0.006925 | -0.000014 | 0.0449 | 0.0456 |

Adding the structural groups made little difference to validation Brier/AP in most architecture-target pairs. This does not establish that structure has no association; it indicates little incremental prediction under this model and split.

## Adjusted service-count risk profiles

Within each architecture, service values are grouped using training-only quartile cutpoints (ties can reduce the number of groups). For each deployment, a common workload reference box is defined across service groups from training; the fitted model predicts risks over the same validation workload profiles while varying the service group and holding database group at one. Intervals are profile-sampling only and omit model-fitting uncertainty.

| Architecture | Target | Lowest supported profile risk | Highest supported profile risk | Range (percentage points) | Supported profile cells |
|---|---|---:|---:|---:|---:|
| event_driven | unhealthy | 0.501635 | 0.525901 | 2.427 | 12 |
| event_driven | severe | 0.004438 | 0.006432 | 0.199 | 5 |
| hybrid | unhealthy | 0.704508 | 0.735899 | 3.139 | 12 |
| hybrid | severe | 0.005604 | 0.006492 | 0.089 | 6 |
| microservices | unhealthy | 0.637143 | 0.651911 | 1.477 | 12 |
| microservices | severe | 0.005986 | 0.006081 | 0.010 | 5 |
| monolith | unhealthy | 0.097346 | 0.114408 | 1.706 | 9 |
| monolith | severe | 0.005404 | 0.007986 | 0.258 | 8 |
| serverless | unhealthy | 0.571781 | 0.600318 | 2.854 | 12 |
| serverless | severe | 0.005216 | 0.007113 | 0.190 | 5 |

The widest supported within-architecture service-group range for **unhealthy** predicted risk is 3.14 percentage points. This is below the provisional 5-point practical-change criterion. It is not a tested risk threshold; the validation profile intervals do not include model uncertainty and the test set has not confirmed it.

## Database-count contrast

Predicted risks compare one database with multiple databases at the training-defined middle service group, standardized over the same validation workload profiles where support allows. Monolith is constant at one database and has no database-count comparison.

| Architecture | Target | Deployment | One database risk | Multiple databases risk |
|---|---|---|---:|---:|
| event_driven | unhealthy | cloud | 0.506891 (0.500727–0.513059) | 0.501891 (0.495730–0.508056) |
| event_driven | severe | cloud | unsupported | unsupported |
| event_driven | unhealthy | hybrid | 0.501635 (0.495263–0.507907) | 0.496656 (0.490283–0.502935) |
| event_driven | severe | hybrid | unsupported | unsupported |
| event_driven | unhealthy | on_prem | 0.503649 (0.497784–0.509763) | 0.498651 (0.492783–0.504763) |
| event_driven | severe | on_prem | unsupported | unsupported |
| hybrid | unhealthy | cloud | 0.718629 (0.713922–0.723542) | 0.712548 (0.707791–0.717515) |
| hybrid | severe | cloud | unsupported | 0.005487 (0.005481–0.005494) |
| hybrid | unhealthy | hybrid | 0.731238 (0.726577–0.735975) | 0.725326 (0.720606–0.730125) |
| hybrid | severe | hybrid | unsupported | unsupported |
| hybrid | unhealthy | on_prem | 0.723843 (0.718998–0.728500) | 0.717830 (0.712922–0.722552) |
| hybrid | severe | on_prem | unsupported | 0.005474 (0.005466–0.005480) |
| microservices | unhealthy | cloud | 0.646471 (0.640852–0.652264) | 0.654728 (0.649170–0.660441) |
| microservices | severe | cloud | unsupported | unsupported |
| microservices | unhealthy | hybrid | 0.645318 (0.640001–0.650598) | 0.653607 (0.648349–0.658837) |
| microservices | severe | hybrid | unsupported | unsupported |
| microservices | unhealthy | on_prem | 0.643525 (0.637802–0.649084) | 0.651834 (0.646144–0.657325) |
| microservices | severe | on_prem | unsupported | unsupported |
| monolith | unhealthy | cloud | 0.114007 (0.109951–0.118198) | unsupported |
| monolith | severe | cloud | 0.007216 (0.007198–0.007235) | unsupported |
| monolith | unhealthy | hybrid | 0.100728 (0.097048–0.104749) | unsupported |
| monolith | severe | hybrid | unsupported | unsupported |
| monolith | unhealthy | on_prem | 0.114408 (0.110256–0.118614) | unsupported |
| monolith | severe | on_prem | 0.007986 (0.007966–0.008007) | unsupported |
| serverless | unhealthy | cloud | 0.600318 (0.592040–0.608390) | 0.602645 (0.594389–0.610706) |
| serverless | severe | cloud | unsupported | 0.007242 (0.007136–0.007346) |
| serverless | unhealthy | hybrid | 0.592848 (0.585353–0.600724) | 0.595170 (0.587699–0.603026) |
| serverless | severe | hybrid | unsupported | 0.007010 (0.006906–0.007114) |
| serverless | unhealthy | on_prem | 0.592648 (0.584379–0.600663) | 0.594984 (0.586728–0.602992) |
| serverless | severe | on_prem | unsupported | unsupported |

## Support and threshold finding

- Exact service-count-by-database cells and deployment-specific severe outcomes are often below the provisional minimum of 10 events. Unsupported profiles are withheld in `results/phase2_structural_results.json`; outage-only risk is not estimated.
- No structural threshold is claimed. The unhealthy adjusted service-group risk span is below five percentage points for every architecture, and database contrasts are small where supported. Severe-risk thresholds have no predeclared practical-change criterion and event support is sparse.
- Operational measures such as CPU, latency and error rate are post-deployment measurements and likely outcome proxies. They remain excluded from pre-deployment recommendation models; the perfect error-rate separator for severe labels remains unresolved against the dataset description.
- Results are conditional associations within a synthetic snapshot dataset without system IDs or timestamps; they are not causal effects or future prediction.

## Figure

- `figures/phase2_structural_profiles.png` — adjusted validation risks by service-count group and deployment.

## Reproduction

```bash
MPLCONFIGDIR=.mplconfig XDG_CACHE_HOME=.cache .venv/bin/python scripts/phase2_structural.py
MPLCONFIGDIR=.mplconfig XDG_CACHE_HOME=.cache .venv/bin/python scripts/phase2_structural_report.py
```

No test metrics were computed.
