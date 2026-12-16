#!/usr/bin/env python3
"""Render Phase 2 validation tables and figures from saved deterministic artifacts."""

from __future__ import annotations

import json
import hashlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
MODEL_FILE = ROOT / "results/phase2_model_results.json"
BASELINE_FILE = ROOT / "results/phase2_baseline.json"
REPORT = ROOT / "results/phase2_model_report.md"
FIG_DIR = ROOT / "figures"
ARCHS = ["event_driven", "hybrid", "microservices", "serverless"]
TARGETS = ["unhealthy", "severe"]


def main() -> None:
    model = json.loads(MODEL_FILE.read_text(encoding="utf-8"))
    baseline = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    FIG_DIR.mkdir(exist_ok=True)
    names = ["logistic_interactions", "random_forest"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
    for ax, target in zip(axes, TARGETS):
        candidates = model["models"][target]["candidates"]
        ax.plot([0, 1], [0, 1], "k--", lw=1, label="Ideal")
        for name in names:
            bins = candidates[name]["calibration_curve_quantile_10"]
            ax.plot(bins["mean_predicted"], bins["fraction_positive"], marker="o", label=name)
        ax.set_title(f"{target.title()} outcome")
        ax.set_xlabel("Mean predicted probability")
        ax.set_ylabel("Observed fraction positive")
        if target == "severe":
            max_bin = max(max(candidates[name]["calibration_curve_quantile_10"]["mean_predicted"] +
                              candidates[name]["calibration_curve_quantile_10"]["fraction_positive"])
                          for name in names)
            upper = min(1.0, max(.025, max_bin * 1.2))
        else:
            upper = 1.0
        ax.set_xlim(0, upper)
        ax.set_ylim(0, upper)
        ax.grid(alpha=.25)
        ax.legend(fontsize=8)
    fig.suptitle("Validation calibration (non-monolith architectures)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "phase2_validation_calibration.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(2, 3, figsize=(13, 7), sharey="row")
    deployments = sorted(model["risk_profiles"])
    for j, deployment in enumerate(deployments):
        for i, target in enumerate(TARGETS):
            ax = axes[i, j]
            data = model["risk_profiles"][deployment]
            estimates = data.get("targets", {}).get(target, {}).get("candidate_risk_profile_bootstrap")
            if estimates:
                means = [estimates[a]["mean"] for a in ARCHS]
                low = [means[k]-estimates[a]["lower_95"] for k, a in enumerate(ARCHS)]
                high = [estimates[a]["upper_95"]-means[k] for k, a in enumerate(ARCHS)]
                ax.errorbar(range(len(ARCHS)), means, yerr=[low, high], fmt="o", capsize=3)
            ax.set_xticks(range(len(ARCHS)), [a.replace("_", "\n") for a in ARCHS], fontsize=8)
            ax.set_title(deployment if i == 0 else "")
            ax.grid(axis="y", alpha=.25)
            if j == 0:
                ax.set_ylabel(f"{target.title()} conditional risk")
    fig.suptitle("Validation-profile conditional risks; intervals cover profile sampling only")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "phase2_conditional_risks.png", dpi=180)
    plt.close(fig)

    lines = [
        "# Phase 2: Validation-only recommendation model results", "",
        f"Dataset SHA-256: `{model['dataset_sha256']}`  ",
        f"Split assignment SHA-256: `{model['split_assignment_sha256']}`  ",
        f"Software: Python {model['versions']['python']}, NumPy {model['versions']['numpy']}, pandas {model['versions']['pandas']}, SciPy {model['versions']['scipy']}, scikit-learn {model['versions']['scikit_learn']}, Matplotlib {model['versions']['matplotlib']}", "",
        "**Evaluation boundary:** model fitting and calibration use training rows only; reported model metrics and risk profiles use validation rows. Test rows were not parsed into features or predicted. No final recommendation is made from validation alone.", "",
        "## Model comparison", "",
        "All models use non-monolith rows with at least five services. Inputs are candidate architecture, deployment type, requests/sec, payload, read/write ratio and peak multiplier. Outcome proxies, root cause and service/database counts are excluded; service count is an eligibility gate. Probabilities are sigmoid calibrated using five-fold stratified CV within training. No class weighting or resampling was used.", "",
        "| Outcome | Model | AP (prevalence baseline) | ROC-AUC | Brier (constant train-prevalence Brier) | Calibration intercept / slope | Validation max-F1 threshold (F1; precision; recall) |",
        "|---|---|---:|---:|---:|---|---|",
    ]
    for target in TARGETS:
        d = model["models"][target]
        for name, m in d["candidates"].items():
            cal = m["calibration_slope_intercept"]
            threshold = m["validation_max_f1_threshold"]
            lines.append(f"| {target} | {name} | {m['average_precision']:.6f} ({m['validation_prevalence_baseline']:.6f}) | {m['roc_auc']:.4f} | {m['brier_score']:.6f} ({d['constant_training_prevalence_brier']:.6f}) | {cal['intercept']:.3f} / {cal['slope']:.3f} | {threshold['threshold']:.4f} ({threshold['f1']:.3f}; {threshold['precision']:.3f}; {threshold['recall']:.3f}) |")
    lines.append("")
    for target in TARGETS:
        d = model["models"][target]
        lines.append(f"Frozen validation selection for **{target}**: `{d['selected_model']}`. {d['selection_reason']}")
        lines.append("")
    lines += [
        "The max-F1 cutoff is a classification metric threshold only; it is not a system-risk or operational trigger. Average precision for severe events is only modestly above the rare-event prevalence baseline and ROC-AUC is weak. The selected severe model improves Brier score over a constant-prevalence predictor only slightly; do not interpret it as a useful severe-risk recommender without stronger evidence.", "",
        "## Conditional risks among non-monolith candidates", "",
        "For each deployment category, all candidates are scored on the same validation workload profiles inside a four-feature central support box estimated from training. Values are standardized over these reference profiles. Intervals are paired bootstrap intervals over validation profile sampling only; they exclude model fitting, row dependence and generator uncertainty. Predicted ordering is exploratory and not a final architecture recommendation.", "",
        "| Deployment | Outcome | Candidate | Mean predicted risk | Profile-only 95% interval |",
        "|---|---|---|---:|---:|",
    ]
    for deployment in deployments:
        data = model["risk_profiles"][deployment]
        for target in TARGETS:
            estimates = data.get("targets", {}).get(target, {}).get("candidate_risk_profile_bootstrap")
            if not estimates:
                continue
            for arch in ARCHS:
                v = estimates[arch]
                lines.append(f"| {deployment} | {target} | {arch} | {v['mean']:.6f} | {v['lower_95']:.6f}–{v['upper_95']:.6f} |")
    lines += [
        "", "## Feasibility and interpretation", "",
        "- The comparison model excludes monolith because it has no service-count overlap with alternatives. Per the frozen gate, monolith is observed only at 1–4 services; at those sizes the data provide no competing architecture, so abstain from comparative ranking. Exclude monolith at 5+ services.",
        "- Training support in each deployment-specific workload box exceeded the provisional 100-row and 10-event/non-event minimum for each non-monolith candidate and both targets. The validation profile counts were: " + "; ".join(f"{d}={model['risk_profiles'][d].get('validation_reference_profiles')}" for d in deployments) + ".",
        "- The severe target has a 15% error-rate perfect separator in the source rows, while the input policy excludes error rate. That label-rule discrepancy remains unresolved and limits interpretation of even feature-clean models.",
        "- The dataset is synthetic and has no timestamps or system IDs. These are conditional associations for this generated snapshot benchmark, not future prediction, causal effects or production recommendations.",
        "- The 5 percentage-point threshold criterion applies only to unhealthy risk changes; severe-risk threshold criteria remain unspecified. No structural/operational threshold was selected in this model step.",
        "",
        "## Figures", "",
        "- `figures/phase2_validation_calibration.png` — validation calibration curves.",
        "- `figures/phase2_conditional_risks.png` — validation-profile risk estimates with profile-sampling intervals.",
        "",
        "## Reproduction", "",
        "```bash", "MPLCONFIGDIR=.mplconfig .venv/bin/python scripts/phase2_models.py",
        ".venv/bin/python scripts/phase2_render_report.py", "```", "",
        "No test metrics were computed. The test set remains sealed pending completion of model/threshold review.", "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    def file_sha(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {
        "run_id": "phase2-recommendation-validation-v1",
        "command": "MPLCONFIGDIR=.mplconfig .venv/bin/python scripts/phase2_models.py",
        "render_command": ".venv/bin/python scripts/phase2_render_report.py",
        "dataset_sha256": model["dataset_sha256"],
        "split_assignment_sha256": model["split_assignment_sha256"],
        "analysis_plan_file": "results/analysis_plan_recommendation_v1.json",
        "analysis_plan_sha256": file_sha(ROOT / "results/analysis_plan_recommendation_v1.json"),
        "results_sha256": file_sha(MODEL_FILE),
        "report_sha256": file_sha(REPORT),
        "versions": model["versions"],
        "run_population": model["rows"],
        "selected_models_by_target": {t: d["selected_model"] for t, d in model["models"].items()},
        "test_policy": model["test_status"],
        "cost_usd": 0,
        "errors_and_deviations": [
            "Initial model attempt found a row-split alignment bug; corrected by carrying CSV row indices into retained train/validation rows.",
            "Second attempt found that scikit-learn 1.10 removed the penalty argument; removed it and retained default L2 penalty.",
            "A first successful pass emitted a C deprecation warning; changed to alpha=1.0, the documented equivalent regularization parameter, and reran."
        ],
        "limitations": [
            "Validation-only model selection and conditional estimates; no test predictions or metrics.",
            "Dataset has no time or system IDs; split and intervals are row-level.",
            "Validation risk-profile bootstrap omits model fitting and generator uncertainty.",
            "Label-rule discrepancy for the severe outcome remains unresolved."
        ]
    }
    (ROOT / "results/experiment_manifest_phase2.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {REPORT.relative_to(ROOT)} and figures under {FIG_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
