#!/usr/bin/env python3
"""Fit support-restricted recommendation models using train/validation only."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             f1_score, precision_recall_curve, precision_score, recall_score,
                             roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, PolynomialFeatures, StandardScaler
from sklearn.model_selection import StratifiedKFold

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/raw/distributed_system_architecture_stress_dataset.csv"
PLAN = ROOT / "results/analysis_plan.json"
ASSIGNMENTS = ROOT / "results/split_assignments.csv"
OUT = ROOT / "results/phase2_model_results.json"
FIG = ROOT / "figures/phase2_validation_calibration.png"
ARCHS = ["event_driven", "hybrid", "microservices", "serverless"]
CATEGORICAL = ["architecture_type", "deployment_type"]
WORKLOAD = ["requests_per_second", "avg_payload_kb", "read_write_ratio", "peak_traffic_multiplier"]
TARGETS = {
    "unhealthy": lambda s: s != "healthy",
    "severe": lambda s: s in {"cascading_failure", "total_outage"},
}
SEED = 42


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def qtile(values: np.ndarray, p: float) -> float:
    return float(np.quantile(values, p, method="linear"))


def wilson(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    p = k / n
    den = 1 + z*z/n
    center = (p + z*z/(2*n)) / den
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / den
    return [center-half, center+half]


def calibration_summary(y: np.ndarray, p: np.ndarray) -> dict[str, float | None]:
    eps = 1e-8
    z = np.log(np.clip(p, eps, 1-eps) / (1-np.clip(p, eps, 1-eps))).reshape(-1, 1)
    if len(np.unique(y)) < 2:
        return {"intercept": None, "slope": None}
    calibrator = LogisticRegression(alpha=1e-6, solver="lbfgs", max_iter=1000)
    calibrator.fit(z, y)
    return {"intercept": float(calibrator.intercept_[0]), "slope": float(calibrator.coef_[0, 0])}


def best_f1_threshold(y: np.ndarray, p: np.ndarray) -> dict[str, float | list[list[int]]]:
    precision, recall, thresholds = precision_recall_curve(y, p)
    if len(thresholds) == 0:
        threshold = 0.5
    else:
        f1s = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-15)
        best = np.flatnonzero(np.isclose(f1s, f1s.max()))
        threshold = float(thresholds[best[-1]])  # highest threshold breaks F1 ties
    pred = p >= threshold
    return {"threshold": threshold, "precision": float(precision_score(y, pred, zero_division=0)),
            "recall": float(recall_score(y, pred, zero_division=0)),
            "f1": float(f1_score(y, pred, zero_division=0)),
            "confusion_matrix_tn_fp_fn_tp": confusion_matrix(y, pred, labels=[0, 1]).tolist()}


def model_pipelines() -> dict[str, object]:
    categorical_transform = OneHotEncoder(handle_unknown="ignore", drop="first")
    logistic_preprocess = ColumnTransformer([
        ("cat", categorical_transform, CATEGORICAL),
        ("workload", StandardScaler(), WORKLOAD),
    ])
    logistic = Pipeline([
        ("preprocess", logistic_preprocess),
        ("pairwise", PolynomialFeatures(degree=2, interaction_only=True, include_bias=False)),
        ("model", LogisticRegression(alpha=1.0, solver="lbfgs", max_iter=2000,
                                      class_weight=None, random_state=SEED)),
    ])
    forest_preprocess = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ("workload", "passthrough", WORKLOAD),
    ])
    forest = Pipeline([
        ("preprocess", forest_preprocess),
        ("model", RandomForestClassifier(n_estimators=250, min_samples_leaf=50,
                                          max_features="sqrt", class_weight=None,
                                          random_state=SEED, n_jobs=1)),
    ])
    return {"logistic_interactions": logistic, "random_forest": forest}


def calibrated(estimator: object) -> CalibratedClassifierCV:
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    return CalibratedClassifierCV(estimator=estimator, method="sigmoid", cv=folds, ensemble=False)


def bootstrap_profile_means(predictions: dict[str, np.ndarray], reps: int = 1000) -> dict[str, object]:
    names = list(predictions)
    n = len(predictions[names[0]])
    rng = np.random.default_rng(SEED)
    draws = {name: np.empty(reps) for name in names}
    for b in range(reps):
        idx = rng.integers(0, n, size=n)
        for name in names:
            draws[name][b] = predictions[name][idx].mean()
    risks = {name: {"mean": float(predictions[name].mean()),
                    "lower_95": float(np.quantile(draws[name], .025)),
                    "upper_95": float(np.quantile(draws[name], .975))}
             for name in names}
    differences = {}
    for i, left in enumerate(names):
        for right in names[i+1:]:
            diff_draw = draws[left] - draws[right]
            key = f"{left}_minus_{right}"
            differences[key] = {"mean_difference": float(predictions[left].mean()-predictions[right].mean()),
                                "lower_95": float(np.quantile(diff_draw, .025)),
                                "upper_95": float(np.quantile(diff_draw, .975))}
    return {"candidate_risk_profile_bootstrap": risks,
            "paired_candidate_differences": differences}


def main() -> None:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    file_hash = digest(DATA)
    if file_hash != plan["dataset_sha256"]:
        raise SystemExit("Input dataset hash differs from the frozen plan")
    split_hash = digest(ASSIGNMENTS)
    assignments = pd.read_csv(ASSIGNMENTS)
    if len(assignments) != 200000:
        raise SystemExit("Unexpected assignment file length")

    train_idx = set(assignments.loc[assignments.split == "train", "row_index"].astype(int))
    val_idx = set(assignments.loc[assignments.split == "validation", "row_index"].astype(int))
    rows, retained_indices = [], []
    with DATA.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        for i, row in enumerate(reader):
            # Test rows are deliberately discarded before feature/target parsing.
            if i not in train_idx and i not in val_idx:
                continue
            retained_indices.append(i)
            rows.append(row)
    df = pd.DataFrame(rows)
    df[WORKLOAD] = df[WORKLOAD].astype(float)
    df["num_services"] = df["num_services"].astype(int)
    eligible_rows = (df.num_services >= 5) & df.architecture_type.isin(ARCHS)
    df = df.loc[eligible_rows].reset_index(drop=True)
    model_split = assignments.set_index("row_index").loc[
        np.asarray(retained_indices)[eligible_rows.to_numpy()], "split"].to_numpy()
    if len(model_split) != len(df):
        raise SystemExit("Training/validation row alignment failed")
    train_mask, val_mask = model_split == "train", model_split == "validation"
    x_columns = CATEGORICAL + WORKLOAD
    results: dict[str, object] = {
        "dataset_sha256": file_hash, "split_assignment_sha256": split_hash,
        "training_population": "Non-monolith architectures, services >=5, train/validation only.",
        "rows": {"train": int(train_mask.sum()), "validation": int(val_mask.sum()),
                 "test_used": 0},
        "models": {}, "selection": {}, "risk_profiles": {},
        "versions": {"python": platform.python_version(), "numpy": np.__version__,
                     "pandas": pd.__version__, "scikit_learn": sklearn.__version__,
                     "scipy": __import__("scipy").__version__,
                     "matplotlib": __import__("matplotlib").__version__},
        "test_status": "Untouched; no test predictions or metrics computed.",
    }
    fitted: dict[tuple[str, str], object] = {}
    model_candidates = model_pipelines()
    for target, fn in TARGETS.items():
        y_all = df.system_state.map(fn).astype(int).to_numpy()
        x_train, x_val = df.loc[train_mask, x_columns], df.loc[val_mask, x_columns]
        y_train, y_val = y_all[train_mask], y_all[val_mask]
        p_train = float(y_train.mean())
        p_val = float(y_val.mean())
        constant_brier = brier_score_loss(y_val, np.full(len(y_val), p_train))
        target_results = {"train_positive": int(y_train.sum()), "train_n": len(y_train),
                          "validation_positive": int(y_val.sum()), "validation_n": len(y_val),
                          "validation_prevalence": p_val, "constant_training_prevalence_brier": float(constant_brier),
                          "candidates": {}}
        for model_name, base in model_candidates.items():
            fit = calibrated(base)
            fit.fit(x_train, y_train)
            probs = fit.predict_proba(x_val)[:, 1]
            ap = float(average_precision_score(y_val, probs))
            brier = float(brier_score_loss(y_val, probs))
            roc = float(roc_auc_score(y_val, probs))
            metrics = {
                "average_precision": ap, "validation_prevalence_baseline": p_val,
                "roc_auc": roc, "brier_score": brier,
                "calibration_slope_intercept": calibration_summary(y_val, probs),
                "validation_max_f1_threshold": best_f1_threshold(y_val, probs),
                "beats_constant_prevalence_brier": brier < constant_brier,
                "average_precision_above_prevalence": ap > p_val,
                "calibration_curve_quantile_10": {
                    "fraction_positive": calibration_curve(y_val, probs, n_bins=10,
                        strategy="quantile")[0].tolist(),
                    "mean_predicted": calibration_curve(y_val, probs, n_bins=10,
                        strategy="quantile")[1].tolist(),
                },
            }
            target_results["candidates"][model_name] = metrics
            fitted[(target, model_name)] = fit
        eligible = [(name, m) for name, m in target_results["candidates"].items()
                    if m["beats_constant_prevalence_brier"] and m["average_precision_above_prevalence"]]
        if not eligible:
            target_results["selected_model"] = None
            target_results["selection_reason"] = "No candidate beats the validation prevalence baseline on both frozen criteria; abstain."
        else:
            # Lowest validation Brier wins; logistic is the exact-tie preference.
            eligible.sort(key=lambda item: (item[1]["brier_score"], item[0] != "logistic_interactions"))
            chosen = eligible[0][0]
            target_results["selected_model"] = chosen
            target_results["selection_reason"] = "Lowest validation Brier among candidates beating the constant-prevalence Brier and validation AP baseline."
        results["models"][target] = target_results

    # Training-only common support intervals and train event support.
    train_df = df.loc[train_mask].copy()
    val_df = df.loc[val_mask].copy()
    for deployment in sorted(train_df.deployment_type.unique()):
        intervals: dict[str, list[float] | None] = {}
        for feature in WORKLOAD:
            per_arch = []
            for arch in ARCHS:
                values = train_df.loc[(train_df.deployment_type == deployment) &
                                      (train_df.architecture_type == arch), feature].to_numpy()
                if len(values) == 0:
                    per_arch = []
                    break
                per_arch.append([qtile(values, .05), qtile(values, .95)])
            intervals[feature] = ([max(x[0] for x in per_arch), min(x[1] for x in per_arch)]
                                  if per_arch and max(x[0] for x in per_arch) <= min(x[1] for x in per_arch)
                                  else None)
        if any(v is None for v in intervals.values()):
            results["risk_profiles"][deployment] = {"eligible": False, "reason": "No common training central support box."}
            continue
        in_box_train = np.ones(len(train_df), dtype=bool)
        for feature, (lo, hi) in intervals.items():
            in_box_train &= train_df[feature].between(lo, hi).to_numpy()
        in_box_train &= train_df.deployment_type.eq(deployment).to_numpy()
        support_counts = {}
        support_ok = True
        for arch in ARCHS:
            arch_box = in_box_train & train_df.architecture_type.eq(arch).to_numpy()
            n = int(arch_box.sum())
            support_counts[arch] = {"n": n, "unhealthy_events": int(train_df.loc[arch_box, "system_state"].ne("healthy").sum()),
                                    "severe_events": int(train_df.loc[arch_box, "system_state"].isin(["cascading_failure", "total_outage"]).sum())}
            if n < 100 or support_counts[arch]["unhealthy_events"] < 10 or n-support_counts[arch]["unhealthy_events"] < 10 or support_counts[arch]["severe_events"] < 10 or n-support_counts[arch]["severe_events"] < 10:
                support_ok = False
        if not support_ok:
            results["risk_profiles"][deployment] = {"eligible": False, "reason": "Training support minimum not met.",
                                                     "intervals": intervals, "support_counts": support_counts}
            continue
        in_box_val = np.ones(len(val_df), dtype=bool)
        for feature, (lo, hi) in intervals.items():
            in_box_val &= val_df[feature].between(lo, hi).to_numpy()
        in_box_val &= val_df.deployment_type.eq(deployment).to_numpy()
        profiles = val_df.loc[in_box_val, x_columns].copy()
        if len(profiles) < 100:
            results["risk_profiles"][deployment] = {"eligible": False, "reason": "Fewer than 100 validation reference profiles.",
                                                     "intervals": intervals, "support_counts": support_counts}
            continue
        deployment_out = {"eligible": True, "training_intervals": intervals,
                          "training_support_counts": support_counts,
                          "validation_reference_profiles": len(profiles),
                          "intervals_note": "Four-dimensional marginal central-90% interval intersection by deployment, fit on training only.",
                          "profile_bootstrap_note": "Paired bootstrap over validation workload profiles only; model-fitting and generator uncertainty are not included.",
                          "targets": {}}
        for target in TARGETS:
            selected = results["models"][target]["selected_model"]
            if selected is None:
                deployment_out["targets"][target] = {"status": "abstain", "reason": "No selected model passed validation criteria."}
                continue
            per_arch_preds = {}
            for arch in ARCHS:
                candidates = profiles.copy()
                candidates["architecture_type"] = arch
                per_arch_preds[arch] = fitted[(target, selected)].predict_proba(candidates)[:, 1]
            risk_summary = bootstrap_profile_means(per_arch_preds)
            deployment_out["targets"][target] = {
                "selected_model": selected,
                **risk_summary,
                "ordering_by_validation_profile_mean": sorted(
                    ARCHS, key=lambda a: risk_summary["candidate_risk_profile_bootstrap"][a]["mean"]),
                "interpretation": "Exploratory conditional association estimates on a validation reference workload distribution; intervals reflect profile sampling only, not model or generator uncertainty. This is not a causal/future prediction or a finalized recommendation.",
            }
        results["risk_profiles"][deployment] = deployment_out

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUT.relative_to(ROOT)),
                      "rows": results["rows"],
                      "selected_models": {t: d["selected_model"] for t, d in results["models"].items()},
                      "validation_metrics": {t: {m: {"average_precision": v["average_precision"],
                                                    "prevalence": v["validation_prevalence_baseline"],
                                                    "brier": v["brier_score"]}
                                               for m, v in d["candidates"].items()}
                                             for t, d in results["models"].items()},
                      "risk_profile_eligibility": {d: v.get("eligible") for d, v in results["risk_profiles"].items()},
                      "test_status": results["test_status"]}, indent=2))


if __name__ == "__main__":
    main()
