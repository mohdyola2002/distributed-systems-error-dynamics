#!/usr/bin/env python3
"""Render validation-only structural risk report and figures."""

from __future__ import annotations

import json
import hashlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/phase2_structural_results.json"
REPORT = ROOT / "results/phase2_structural_report.md"
FIGURES = ROOT / "figures"
ARCHS = ["event_driven", "hybrid", "microservices", "monolith", "serverless"]
DEPLOYMENTS = ["cloud", "hybrid", "on_prem"]
TARGETS = ["unhealthy", "severe"]


def profile_means(data: dict, target: str, table: str = "service_bin_adjusted_risk") -> list[float]:
    values = []
    for d in data.get("by_deployment", {}).values():
        for est in d["targets"][target].get(table, {}).values():
            if isinstance(est, dict) and "mean" in est:
                values.append(est["mean"])
    return values


def main() -> None:
    data = json.loads(SOURCE.read_text())
    FIGURES.mkdir(exist_ok=True)
    fig, axes = plt.subplots(2, 5, figsize=(17, 7), sharex="row")
    colors = {"cloud": "#1463A5", "hybrid": "#D56A00", "on_prem": "#2C8B57"}
    for i, target in enumerate(TARGETS):
        for j, arch in enumerate(ARCHS):
            ax = axes[i, j]
            for deployment in DEPLOYMENTS:
                d = data["risk_profiles"][arch].get("by_deployment", {}).get(deployment)
                if not d:
                    continue
                vals = d["targets"][target]["service_bin_adjusted_risk"]
                xs, ys, low, high = [], [], [], []
                for k, bin_name in enumerate(sorted(vals)):
                    est = vals[bin_name]
                    if not isinstance(est, dict) or "mean" not in est:
                        continue
                    xs.append(k)
                    ys.append(est["mean"])
                    low.append(est["mean"]-est["lower_95"])
                    high.append(est["upper_95"]-est["mean"])
                if xs:
                    ax.errorbar(xs, ys, yerr=[low, high], marker="o", capsize=2,
                                color=colors[deployment], label=deployment, linewidth=1)
            ax.set_title(arch.replace("_", " "))
            ax.grid(axis="y", alpha=.25)
            if j == 0:
                ax.set_ylabel(f"{target.title()} risk")
            bin_count = len(data["cutpoints_num_services"][arch]) + 1
            ax.set_xticks(range(bin_count), [f"Q{x+1}" for x in range(bin_count)])
            if i == 1:
                ax.set_xlabel("Training-defined service-count group")
            if i == 0 and j == 0:
                ax.legend(fontsize=8)
    fig.suptitle("Within-architecture adjusted risks by service-count group\n95% intervals reflect validation-profile sampling only")
    fig.tight_layout()
    fig.savefig(FIGURES / "phase2_structural_profiles.png", dpi=180)
    plt.close(fig)

    lines = [
        "# Phase 2: Within-architecture structural risk analysis", "",
        f"Dataset SHA-256: `{data['dataset_sha256']}`  ",
        f"Split assignment SHA-256: `{data['split_assignment_sha256']}`  ",
        f"Analysis plan SHA-256: `{data['analysis_plan_sha256']}`  ",
        "Scope: train-fitted, validation-assessed; test rows were not used.", "",
        "## Incremental predictive contribution of structure", "",
        "For each architecture and target, compare a workload/deployment-only calibrated logistic model with one adding service-count quantile group and a one-versus-multiple database indicator. Positive Brier difference means adding structure improved validation Brier; negative means it worsened. These are predictive comparisons, not causal estimates.", "",
        "| Architecture | Outcome | Validation prevalence | Brier: workload only | Brier: + structure | Improvement from structure | AP: workload only | AP: + structure |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for arch in ARCHS:
        for target in TARGETS:
            d = data["models"][arch][target]
            b = d["candidates"]["workload_only"]
            s = d["candidates"]["workload_plus_structure"]
            lines.append(f"| {arch} | {target} | {d['validation_prevalence']:.4f} | {b['brier_score']:.6f} | {s['brier_score']:.6f} | {d['structural_incremental_brier']:+.6f} | {b['average_precision']:.4f} | {s['average_precision']:.4f} |")
    lines += [
        "", "Adding the structural groups made little difference to validation Brier/AP in most architecture-target pairs. This does not establish that structure has no association; it indicates little incremental prediction under this model and split.",
        "", "## Adjusted service-count risk profiles", "",
        "Within each architecture, service values are grouped using training-only quartile cutpoints (ties can reduce the number of groups). For each deployment, a common workload reference box is defined across service groups from training; the fitted model predicts risks over the same validation workload profiles while varying the service group and holding database group at one. Intervals are profile-sampling only and omit model-fitting uncertainty.", "",
        "| Architecture | Target | Lowest supported profile risk | Highest supported profile risk | Range (percentage points) | Supported profile cells |",
        "|---|---|---:|---:|---:|---:|",
    ]
    service_ranges = {}
    for arch in ARCHS:
        for target in TARGETS:
            vals = profile_means(data["risk_profiles"][arch], target)
            cells = sum(1 for dep in data["risk_profiles"][arch].get("by_deployment", {}).values()
                        for est in dep["targets"][target]["service_bin_adjusted_risk"].values()
                        if isinstance(est, dict) and "mean" in est)
            if vals:
                lo, hi = min(vals), max(vals)
                service_ranges[(arch, target)] = hi-lo
                lines.append(f"| {arch} | {target} | {lo:.6f} | {hi:.6f} | {(hi-lo)*100:.3f} | {cells} |")
            else:
                lines.append(f"| {arch} | {target} | — | — | — | 0 |")
    lines += ["", "The widest supported within-architecture service-group range for **unhealthy** predicted risk is " +
              f"{max(service_ranges[(a, 'unhealthy')] for a in ARCHS)*100:.2f} percentage points. This is below the provisional 5-point practical-change criterion. It is not a tested risk threshold; the validation profile intervals do not include model uncertainty and the test set has not confirmed it.",
              "", "## Database-count contrast", "",
              "Predicted risks compare one database with multiple databases at the training-defined middle service group, standardized over the same validation workload profiles where support allows. Monolith is constant at one database and has no database-count comparison.", "",
              "| Architecture | Target | Deployment | One database risk | Multiple databases risk |",
              "|---|---|---|---:|---:|"]
    for arch in ARCHS:
        for dep, d in data["risk_profiles"][arch].get("by_deployment", {}).items():
            for target in TARGETS:
                contrast = d["targets"][target]["database_contrast"]
                one, multiple = contrast.get("one", {}), contrast.get("multiple", {})
                def show(v: dict) -> str:
                    return f"{v['mean']:.6f} ({v['lower_95']:.6f}–{v['upper_95']:.6f})" if "mean" in v else "unsupported"
                lines.append(f"| {arch} | {target} | {dep} | {show(one)} | {show(multiple)} |")
    lines += ["", "## Support and threshold finding", "",
              "- Exact service-count-by-database cells and deployment-specific severe outcomes are often below the provisional minimum of 10 events. Unsupported profiles are withheld in `results/phase2_structural_results.json`; outage-only risk is not estimated.",
              "- No structural threshold is claimed. The unhealthy adjusted service-group risk span is below five percentage points for every architecture, and database contrasts are small where supported. Severe-risk thresholds have no predeclared practical-change criterion and event support is sparse.",
              "- Operational measures such as CPU, latency and error rate are post-deployment measurements and likely outcome proxies. They remain excluded from pre-deployment recommendation models; the perfect error-rate separator for severe labels remains unresolved against the dataset description.",
              "- Results are conditional associations within a synthetic snapshot dataset without system IDs or timestamps; they are not causal effects or future prediction.",
              "", "## Figure", "", "- `figures/phase2_structural_profiles.png` — adjusted validation risks by service-count group and deployment.",
              "", "## Reproduction", "", "```bash",
              "MPLCONFIGDIR=.mplconfig XDG_CACHE_HOME=.cache .venv/bin/python scripts/phase2_structural.py",
              "MPLCONFIGDIR=.mplconfig XDG_CACHE_HOME=.cache .venv/bin/python scripts/phase2_structural_report.py",
              "```", "", "No test metrics were computed.", ""]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    def file_sha(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {
        "run_id": "phase2-within-architecture-structural-validation-v1",
        "command": "MPLCONFIGDIR=.mplconfig XDG_CACHE_HOME=.cache .venv/bin/python scripts/phase2_structural.py",
        "render_command": "MPLCONFIGDIR=.mplconfig XDG_CACHE_HOME=.cache .venv/bin/python scripts/phase2_structural_report.py",
        "dataset_sha256": data["dataset_sha256"],
        "split_assignment_sha256": data["split_assignment_sha256"],
        "analysis_plan_file": "results/analysis_plan.json",
        "analysis_plan_sha256": data["analysis_plan_sha256"],
        "results_sha256": file_sha(SOURCE),
        "report_sha256": file_sha(REPORT),
        "versions": data["versions"],
        "test_status": "No test rows used; test evaluation remains sealed.",
        "cost_usd": 0,
        "deviations": [
            "Service quantile ties reduced monolith to three training-defined groups.",
            "Deployment-specific severe-event support was often below the provisional 10-event minimum; unsupported profile estimates were withheld."
        ],
        "limitations": [
            "Validation-profile intervals do not include model-fitting uncertainty.",
            "No structural threshold selected; held-out confirmation not performed.",
            "No time/system IDs; row-level split and bootstrap independence are unverified."
        ]
    }
    (ROOT / "results/experiment_manifest_structural.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    print(f"Wrote {REPORT.relative_to(ROOT)} and {FIGURES / 'phase2_structural_profiles.png'}")


if __name__ == "__main__":
    main()
