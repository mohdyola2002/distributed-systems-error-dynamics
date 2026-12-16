# Decision register
| ID | Decision | Status / rationale |
|---|---|---|
| D01 | Replace log-analysis topic with architecture recommendation and risk analysis | User requested revised direction |
| D02 | Use supplied distributed-system CSV | Provisional pending full audit |
| D03 | Two primary outcomes; cause profiling supporting | Proposed scope, confirm with user |
| D04 | Workload-based cross-architecture comparisons; structural analysis within architecture | Verified disjoint service ranges |
| D05 | Separate unhealthy and severe targets | Verified class distribution |
| D06 | Exclude postdeployment variables from recommendation | Leakage and availability concerns |
| D07 | No forced thresholds or rankings; support and uncertainty gates | Methodological safeguard |
| D08 | Six agents plus orchestrator, LangGraph, deterministic tools | Proposed implementation |
| D09 | Logistic/RF baselines, fixed split, calibration, bootstrap | Provisional protocol; freeze after audit |
| D10 | Three-day core; dashboard optional | Proposed timebox |
| D11 | API provider/budget unresolved; user supplied CC BY-SA 4.0 licence claim | Licence is user-provided; confirm source-card terms and attribution before redistribution. API choice/budget still requires decision. |
| D12 | Phase 1 audit completed on supplied CSV; source/generator evidence remains incomplete | 2026-12-16; CSV SHA-256 matches handover, counts and joint workload support reproduced; synthetic provenance/licence described by user; label proxies found; generation and temporal semantics need verification. Phase 2 waits for user review/approval. |
| D13 | Restrict architecture candidates to observed feasible structural sizes | 2026-12-16; user confirmed monolith only at 1–4 services and other architectures at 5–59; there is no same-size comparator for monolith, so abstain for comparative recommendation at 1–4 and exclude monolith at 5+; impacts recommendation eligibility and support checks |
| D14 | Treat dataset as synthetic system-informed benchmark under user-stated CC BY-SA 4.0 | 2026-12-16; user supplied dataset description; no production-data claims; source card/generator not independently verified; described nonlinear label semantics conflict with observed perfect severe/error-rate separation and require reconciliation |
| D15 | Freeze Phase 2 split and feature policy before modeling | 2026-12-16; `results/analysis_plan.json`; seed 42, deterministic SHA-256 row ordering within architecture/state strata, 60/20/20 train/validation/test; row-level limitation due missing IDs/time; recommendation uses architecture/deployment/workload only, with size as eligibility gate; test assigned but unopened |
| D16 | Use pinned top-level scientific dependencies; retain stdlib audit path when package-index access fails | 2026-12-16; NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.10.0, Matplotlib 3.11.2 recorded in `requirements-phase2.txt`; install failed on DNS resolution; no package installed; model implementation awaits available environment |

For each new decision record date, alternatives, evidence, rationale, owner and impact. Never silently change research scope.
