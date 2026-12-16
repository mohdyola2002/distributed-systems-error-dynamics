#!/usr/bin/env python3
"""Render the one-time frozen test evaluation without re-evaluating data."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/"results/phase2_test_results.json"
REPORT=ROOT/"results/phase2_test_report.md"
MANIFEST=ROOT/"results/experiment_manifest_test.json"
ARCHS=["event_driven","hybrid","microservices","serverless"]
TARGETS=["unhealthy","severe"]


def sha(path:Path)->str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main()->None:
    d=json.loads(RESULT.read_text())
    lines=["# Phase 2: One-time held-out test evaluation","",
           f"Dataset SHA-256: `{d['dataset_sha256']}`  ",
           f"Split assignment SHA-256: `{d['split_assignment_sha256']}`  ",
           f"Test plan SHA-256: `{d['test_plan_sha256']}`  ",
           f"Test population: {d['test_population']['total_test_rows']:,} rows overall; {d['test_population']['comparison_test_rows']:,} supported non-monolith rows for recommendation models.","",
           "Models and classification cutoffs were frozen from validation before this evaluation. Test outcomes were used only for final reporting; no model, feature, cutoff or threshold was changed afterward.","",
           "## Recommendation model performance","",
           "| Target | Frozen model | Events / n | Prevalence (95% Wilson) | AP (test prevalence baseline) | ROC-AUC (95% CI) | Brier (constant train-prevalence Brier; 95% CI) | Calibration intercept / slope | Frozen validation cutoff | Precision | Recall | F1 |","|---|---|---:|---|---|---|---|---|---:|---:|---:|---:|"]
    for target in TARGETS:
        x=d["recommendation_models"][target]
        ap=x["stratified_bootstrap_95"]["average_precision"]
        auc=x["stratified_bootstrap_95"]["roc_auc"]
        brier=x["stratified_bootstrap_95"]["brier_score"]
        cal=x["calibration_slope_intercept"]
        p=x["test_prevalence_wilson_95"]
        lines.append(f"| {target} | {x['selected_model']} | {x['test_events']} / {x['test_n']:,} | {x['test_prevalence']:.4f} ({p[0]:.4f}–{p[1]:.4f}) | {x['average_precision']:.4f} ({x['test_prevalence_average_precision_baseline']:.4f}; {ap['lower_95']:.4f}–{ap['upper_95']:.4f}) | {x['roc_auc']:.4f} ({auc['lower_95']:.4f}–{auc['upper_95']:.4f}) | {x['brier_score']:.6f} ({x['constant_training_prevalence_brier']:.6f}; {brier['lower_95']:.6f}–{brier['upper_95']:.6f}) | {cal['intercept']:.3f} / {cal['slope']:.3f} | {x['validation_cutoff']:.4f} | {x['precision_at_frozen_cutoff']:.3f} | {x['recall_at_frozen_cutoff']:.3f} | {x['f1_at_frozen_cutoff']:.3f} |")
    lines += ["","## Per-architecture test support and discrimination","",
              "These are evaluation summaries by candidate architecture, not comparative recommendations.","",
              "| Target | Architecture | Events / n | Prevalence | AP | ROC-AUC | Brier |","|---|---|---:|---:|---:|---:|---:|"]
    for target in TARGETS:
        for arch in ARCHS:
            x=d["recommendation_models"][target]["per_architecture"][arch]
            lines.append(f"| {target} | {arch} | {x['events']} / {x['n']:,} | {x['prevalence']:.4f} | {x['average_precision']:.4f} | {x['roc_auc']:.4f} | {x['brier_score']:.6f} |")
    lines += ["","## Structural model confirmation","",
              "On test, compare within-architecture workload/deployment-only models with models adding service-count group and database group. Positive Brier improvement means structure helped. The paired bootstrap interval is for the Brier difference (base minus structural). This is confirmatory reporting only; it does not authorize threshold or feature changes.","",
              "| Architecture | Target | Events / n | Brier: workload only | Brier: + structure | Difference (95% paired bootstrap) |","|---|---|---:|---:|---:|---|"]
    for arch in d["structural_confirmation"]:
        for target in TARGETS:
            x=d["structural_confirmation"][arch][target]
            diff=x["brier_improvement_from_structure"]
            ci=x["paired_bootstrap_95_difference"]
            lines.append(f"| {arch} | {target} | {x['events']} / {x['n']:,} | {x['models']['workload_only']['brier_score']:.6f} | {x['models']['workload_plus_structure']['brier_score']:.6f} | {diff:+.6f} ({ci[0]:+.6f}–{ci[1]:+.6f}) |")
    lines += ["","## Interpretation","",
              "- The unhealthy model's AP and Brier results are stronger than the rare severe model. Interpret both as classification of labels in this synthetic snapshot dataset, not future production failures.",
              "- Severe-event ROC-AUC and thresholded recall remain weak; the predicted severe risk differences are not a useful basis for architecture recommendations. The severe target's perfect 15% error-rate separator remains inconsistent with the user-provided nonlinear-label description.",
              "- Structural terms do not show stable incremental predictive value across architectures. Validation-adjusted service-group risk ranges stayed below the provisional five-point unhealthy threshold; held-out results do not support a meaningful structural threshold. No severe threshold was specified or claimed.",
              "- Monolith remains restricted to 1–4 services. There are no same-size alternatives in the data, so comparative recommendations at those sizes are unsupported; exclude monolith at 5+ services.",
              "- Bootstrap intervals assume independent test rows. The CSV contains no system IDs or timestamps, so dependence and future-prediction performance cannot be assessed.",
              "","## Reproduction","","```bash","MPLCONFIGDIR=.mplconfig XDG_CACHE_HOME=.cache .venv/bin/python scripts/phase2_final_evaluation.py",
              ".venv/bin/python scripts/phase2_render_test_report.py","```","",
              "The evaluation script was run once. Do not rerun against this test split for further tuning.",""]
    REPORT.write_text("\n".join(lines))
    manifest={"run_id":"phase2-final-test-evaluation-v1",
              "evaluation_command":"MPLCONFIGDIR=.mplconfig XDG_CACHE_HOME=.cache .venv/bin/python scripts/phase2_final_evaluation.py",
              "render_command":".venv/bin/python scripts/phase2_render_test_report.py",
              "test_plan_file":d["test_plan_file"],"test_plan_sha256":d["test_plan_sha256"],
              "dataset_sha256":d["dataset_sha256"],"split_assignment_sha256":d["split_assignment_sha256"],
              "results_sha256":sha(RESULT),"report_sha256":sha(REPORT),
              "versions":d["versions"],"test_used_once":True,"cost_usd":0,
              "reuse_policy":"No test-based tuning or reruns for model selection."}
    MANIFEST.write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print(f"Wrote {REPORT.relative_to(ROOT)} and {MANIFEST.relative_to(ROOT)}")


if __name__=="__main__":
    main()
