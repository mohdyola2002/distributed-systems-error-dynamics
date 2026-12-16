#!/usr/bin/env python3
"""Within-architecture structural associations using train/validation only."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import platform
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/raw/distributed_system_architecture_stress_dataset.csv"
ASSIGNMENTS = ROOT / "results/split_assignments.csv"
PLAN = ROOT / "results/analysis_plan.json"
OUT = ROOT / "results/phase2_structural_results.json"
REPORT = ROOT / "results/phase2_structural_report.md"
ARCHS = ["event_driven", "hybrid", "microservices", "monolith", "serverless"]
WORKLOAD = ["requests_per_second", "avg_payload_kb", "read_write_ratio", "peak_traffic_multiplier"]
TARGETS = {"unhealthy": lambda s: s != "healthy",
           "severe": lambda s: s in {"cascading_failure", "total_outage"}}
SEED = 42


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024*1024), b""):
            h.update(b)
    return h.hexdigest()


def q(values: np.ndarray, p: float) -> float:
    return float(np.quantile(values, p, method="linear"))


def wilson(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    p = k/n
    den = 1+z*z/n
    center = (p+z*z/(2*n))/den
    half = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [center-half, center+half]


def calibrate(model: Pipeline) -> CalibratedClassifierCV:
    return CalibratedClassifierCV(estimator=model, method="sigmoid",
        cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED), ensemble=False)


def make_pipeline(structural: bool) -> Pipeline:
    cat = ["deployment_type"]
    if structural:
        cat += ["service_bin", "database_group"]
    transforms = [("deployment", OneHotEncoder(handle_unknown="ignore", drop="first"), ["deployment_type"]),
                  ("workload", StandardScaler(), WORKLOAD)]
    if structural:
        transforms += [("structure", OneHotEncoder(handle_unknown="ignore", drop="first"), ["service_bin", "database_group"])]
    prep = ColumnTransformer(transforms)
    return Pipeline([("preprocess", prep),
                     ("model", LogisticRegression(alpha=1.0, solver="lbfgs", max_iter=1500,
                                                   class_weight=None, random_state=SEED))])


def profile_bootstrap(values: np.ndarray, reps: int = 1000) -> dict[str, float]:
    rng = np.random.default_rng(SEED)
    means = np.empty(reps)
    for i in range(reps):
        means[i] = values[rng.integers(0, len(values), size=len(values))].mean()
    return {"mean": float(values.mean()), "lower_95": float(np.quantile(means, .025)),
            "upper_95": float(np.quantile(means, .975))}


def main() -> None:
    plan = json.loads(PLAN.read_text())
    if sha256(DATA) != plan["dataset_sha256"]:
        raise SystemExit("Dataset hash does not match frozen analysis plan")
    assignment = pd.read_csv(ASSIGNMENTS)
    selected = assignment[assignment.split.isin(["train", "validation"])]["row_index"].astype(int).to_numpy()
    selected_set = set(selected)
    split_lookup = assignment.set_index("row_index")["split"]
    rows, indices = [], []
    with DATA.open("r", newline="", encoding="utf-8-sig") as stream:
        for idx, row in enumerate(csv.DictReader(stream)):
            if idx in selected_set:
                rows.append(row)
                indices.append(idx)
    df = pd.DataFrame(rows)
    df[WORKLOAD] = df[WORKLOAD].astype(float)
    df["num_services"] = df["num_services"].astype(int)
    df["num_databases"] = df["num_databases"].astype(int)
    df["split"] = [split_lookup.loc[i] for i in indices]
    # Use training-only cutpoints; assign right-closed structural quartiles.
    cutpoints = {}
    for arch in ARCHS:
        values = df.loc[(df.architecture_type == arch) & (df.split == "train"), "num_services"].to_numpy()
        _, edges = pd.qcut(values, q=4, retbins=True, duplicates="drop")
        cuts = [float(v) for v in edges[1:-1]]
        cutpoints[arch] = cuts
        df.loc[df.architecture_type == arch, "service_bin"] = pd.cut(
            df.loc[df.architecture_type == arch, "num_services"],
            bins=[-np.inf, *cuts, np.inf], labels=[f"Q{i+1}" for i in range(len(cuts)+1)],
            include_lowest=True, right=True).astype(str).to_numpy()
    df["database_group"] = np.where(df.num_databases == 1, "one", "multiple")

    results: dict[str, object] = {
        "dataset_sha256": plan["dataset_sha256"], "split_assignment_sha256": sha256(ASSIGNMENTS),
        "analysis_plan_sha256": sha256(PLAN), "cutpoints_num_services": cutpoints,
        "versions": {"python": platform.python_version(), "numpy": np.__version__,
                     "pandas": pd.__version__, "scikit_learn": sklearn.__version__},
        "rows": {}, "models": {}, "risk_profiles": {},
        "threshold_status": "No structural threshold selected. Validation profile intervals omit model-fitting uncertainty; test confirmation and severe-risk threshold criterion remain outstanding.",
    }
    fitted_structural = {}
    for arch in ARCHS:
        part = df[df.architecture_type == arch].copy()
        train, val = part[part.split == "train"].copy(), part[part.split == "validation"].copy()
        results["rows"][arch] = {"train": len(train), "validation": len(val), "test_used": 0}
        x_cols = ["deployment_type", *WORKLOAD, "service_bin", "database_group"]
        results["models"][arch] = {}
        for target, target_fn in TARGETS.items():
            ytr = train.system_state.map(target_fn).astype(int).to_numpy()
            yva = val.system_state.map(target_fn).astype(int).to_numpy()
            xtr, xva = train[x_cols], val[x_cols]
            val_prevalence = float(yva.mean())
            target_out = {"train_positive": int(ytr.sum()), "validation_positive": int(yva.sum()),
                          "validation_n": len(yva), "validation_prevalence": val_prevalence,
                          "candidates": {}}
            fitted = {}
            for name, structural in [("workload_only", False), ("workload_plus_structure", True)]:
                cols = ["deployment_type", *WORKLOAD] + (["service_bin", "database_group"] if structural else [])
                model = calibrate(make_pipeline(structural))
                model.fit(xtr[cols], ytr)
                prob = model.predict_proba(xva[cols])[:, 1]
                target_out["candidates"][name] = {
                    "average_precision": float(average_precision_score(yva, prob)),
                    "validation_prevalence_baseline": val_prevalence,
                    "roc_auc": float(roc_auc_score(yva, prob)),
                    "brier_score": float(brier_score_loss(yva, prob)),
                    "train_prevalence": float(ytr.mean()),
                }
                fitted[name] = model
                if structural:
                    fitted_structural[(arch, target)] = model
            target_out["structural_incremental_brier"] = (
                target_out["candidates"]["workload_only"]["brier_score"] -
                target_out["candidates"]["workload_plus_structure"]["brier_score"])
            results["models"][arch][target] = target_out

            # Raw validation rates by structural group with Wilson intervals.
            raw_groups = {}
            for col in ["service_bin", "database_group"]:
                raw_groups[col] = {}
                for level, group in val.groupby(col, observed=False):
                    positives = sum(target_fn(s) for s in group.system_state)
                    raw_groups[col][str(level)] = {"n": len(group), "events": int(positives),
                                                   "rate": positives/len(group),
                                                   "wilson_95": wilson(int(positives), len(group))}
            target_out["raw_validation_groups"] = raw_groups

    # Training support matrix for service-bin x database-group by architecture.
    for arch in ARCHS:
        train = df[(df.architecture_type == arch) & (df.split == "train")]
        support = {}
        for (deployment, sbin, dbgroup), group in train.groupby(["deployment_type", "service_bin", "database_group"], observed=True):
            support[f"{deployment}|{sbin}|{dbgroup}"] = {
                "n": len(group),
                "unhealthy_events": int(group.system_state.ne("healthy").sum()),
                "severe_events": int(group.system_state.isin(["cascading_failure", "total_outage"]).sum()),
            }
        results["risk_profiles"][arch] = {"training_group_support": support}
        for deployment in sorted(train.deployment_type.unique()):
            # Define common central workload intervals across structural service bins.
            bins = sorted(train.service_bin.unique())
            ranges = {}
            for feature in WORKLOAD:
                per_bin = []
                for sbin in bins:
                    vals = train.loc[(train.deployment_type == deployment) & (train.service_bin == sbin), feature].to_numpy()
                    if len(vals) == 0:
                        per_bin = []
                        break
                    per_bin.append([q(vals, .05), q(vals, .95)])
                ranges[feature] = ([max(v[0] for v in per_bin), min(v[1] for v in per_bin)]
                                   if per_bin and max(v[0] for v in per_bin) <= min(v[1] for v in per_bin) else None)
            if any(v is None for v in ranges.values()):
                continue
            val = df[(df.architecture_type == arch) & (df.split == "validation") &
                     (df.deployment_type == deployment)].copy()
            mask = np.ones(len(val), dtype=bool)
            for feature, (lo, hi) in ranges.items():
                mask &= val[feature].between(lo, hi).to_numpy()
            profiles = val.loc[mask, ["deployment_type", *WORKLOAD]].copy()
            if len(profiles) < 100:
                continue
            results["risk_profiles"][arch].setdefault("by_deployment", {})[deployment] = {
                "training_common_workload_intervals_across_service_bins": ranges,
                "validation_shared_profiles": len(profiles), "targets": {}}
            for target, target_fn in TARGETS.items():
                risk_groups = {}
                svc_model = fitted_structural[(arch, target)]
                # Standardize over identical workload profiles; vary only service quartile.
                for sbin in sorted(train.service_bin.unique()):
                    counts = support.get(f"{deployment}|{sbin}|one", {})
                    n = counts.get("n", 0)
                    events = counts.get("severe_events" if target == "severe" else "unhealthy_events", 0)
                    if n < 100 or events < 10 or n-events < 10:
                        risk_groups[sbin] = {"status": "unsupported", "n": n, "events": events}
                        continue
                    reference = profiles.copy()
                    reference["service_bin"] = sbin
                    reference["database_group"] = "one"
                    pred = svc_model.predict_proba(reference[["deployment_type", *WORKLOAD, "service_bin", "database_group"]])[:, 1]
                    risk_groups[sbin] = profile_bootstrap(pred)
                results["risk_profiles"][arch]["by_deployment"][deployment]["targets"][target] = {
                    "service_bin_adjusted_risk": risk_groups,
                    "database_contrast": {},
                    "interval_note": "Profile-sampling only; not model-fitting uncertainty. Service predictions hold database group at one.",
                }
                # Standardize db contrast at the middle service quartile; skip monolith/unsupported.
                middle_bin = sorted(train.service_bin.unique())[len(sorted(train.service_bin.unique()))//2]
                db_out = {}
                for db_group in ["one", "multiple"]:
                    ref = profiles.copy()
                    ref["service_bin"] = middle_bin
                    ref["database_group"] = db_group
                    counts = support.get(f"{deployment}|{middle_bin}|{db_group}", {})
                    n = counts.get("n", 0)
                    events = counts.get("severe_events" if target == "severe" else "unhealthy_events", 0)
                    if n >= 100 and events >= 10 and n-events >= 10:
                        prob = svc_model.predict_proba(ref[["deployment_type", *WORKLOAD, "service_bin", "database_group"]])[:, 1]
                        db_out[db_group] = profile_bootstrap(prob)
                    else:
                        db_out[db_group] = {"status": "unsupported", "n": n, "events": events}
                results["risk_profiles"][arch]["by_deployment"][deployment]["targets"][target]["database_contrast"] = db_out

    OUT.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
