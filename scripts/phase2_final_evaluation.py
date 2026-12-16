#!/usr/bin/env python3
"""One-time held-out evaluation under the frozen Phase 2 test plan."""

from __future__ import annotations

import hashlib
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.metrics import (average_precision_score, brier_score_loss,
                             confusion_matrix, precision_score, recall_score,
                             f1_score, roc_auc_score)

from phase2_models import (ARCHS as RECOMMENDER_ARCHS, TARGETS as REC_TARGETS,
                           WORKLOAD, calibration_summary, calibrated, model_pipelines)
from phase2_structural import (ARCHS as STRUCT_ARCHS, TARGETS as STRUCT_TARGETS,
                               calibrate as structural_calibrate,
                               make_pipeline as structural_pipeline)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/raw/distributed_system_architecture_stress_dataset.csv"
ASSIGNMENTS = ROOT / "results/split_assignments.csv"
LOCK = ROOT / "results/analysis_plan_test_lock.json"
MODEL_VALIDATION = ROOT / "results/phase2_model_results.json"
STRUCTURAL_VALIDATION = ROOT / "results/phase2_structural_results.json"
OUT = ROOT / "results/phase2_test_results.json"
REPORT = ROOT / "results/phase2_test_report.md"
SEED = 42


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bootstrap_metrics(y: np.ndarray, p: np.ndarray, reps: int = 1000) -> dict[str, dict[str, float]]:
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    rng = np.random.default_rng(SEED)
    vals = {"average_precision": np.empty(reps), "roc_auc": np.empty(reps), "brier_score": np.empty(reps)}
    for i in range(reps):
        idx = np.concatenate([rng.choice(pos, len(pos), replace=True),
                              rng.choice(neg, len(neg), replace=True)])
        yy, pp = y[idx], p[idx]
        vals["average_precision"][i] = average_precision_score(yy, pp)
        vals["roc_auc"][i] = roc_auc_score(yy, pp)
        vals["brier_score"][i] = brier_score_loss(yy, pp)
    return {k: {"lower_95": float(np.quantile(v, .025)), "upper_95": float(np.quantile(v, .975))}
            for k, v in vals.items()}


def wilson(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    p = k/n
    den = 1+z*z/n
    center = (p+z*z/(2*n))/den
    half = z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [float(center-half), float(center+half)]


def main() -> None:
    lock = json.loads(LOCK.read_text())
    if sha(DATA) != lock["dataset_sha256"]:
        raise SystemExit("Dataset checksum mismatch against test lock")
    assignments = pd.read_csv(ASSIGNMENTS)
    if sha(ASSIGNMENTS) != lock["frozen_test_evaluation"]["split_assignment_sha256"]:
        raise SystemExit("Split assignment checksum mismatch")
    # One-time final evaluation: train and test are explicitly separated by frozen row assignments.
    df = pd.read_csv(DATA)
    df["row_index"] = np.arange(len(df))
    df = df.merge(assignments[["row_index", "split"]], on="row_index", validate="one_to_one")
    train = df[df.split == "train"].copy()
    test = df[df.split == "test"].copy()
    validation_result = json.loads(MODEL_VALIDATION.read_text())
    structural_result = json.loads(STRUCTURAL_VALIDATION.read_text())
    x_cols = ["architecture_type", "deployment_type", *WORKLOAD]
    candidate_train = train[(train.num_services >= 5) & train.architecture_type.isin(RECOMMENDER_ARCHS)]
    candidate_test = test[(test.num_services >= 5) & test.architecture_type.isin(RECOMMENDER_ARCHS)]
    results: dict[str, object] = {
        "dataset_sha256": sha(DATA), "split_assignment_sha256": sha(ASSIGNMENTS),
        "test_plan_sha256": sha(LOCK), "test_plan_file": str(LOCK.relative_to(ROOT)),
        "versions": {"python": platform.python_version(), "numpy": np.__version__,
                     "pandas": pd.__version__, "scipy": scipy.__version__,
                     "scikit_learn": sklearn.__version__},
        "recommendation_models": {}, "structural_confirmation": {},
        "test_population": {"total_test_rows": len(test), "comparison_test_rows": len(candidate_test),
                            "train_rows": len(train), "test_used_once": True},
        "policy": "No tuning, model choice, cutoff selection or threshold change using test results.",
    }
    candidates = model_pipelines()
    selected_names = lock["frozen_test_evaluation"]["selected_recommendation_models"]
    frozen_thresholds = lock["frozen_test_evaluation"]["validation_classification_cutoffs"]
    for target, target_fn in REC_TARGETS.items():
        model_name = selected_names[target]
        fit = calibrated(candidates[model_name])
        y_train = candidate_train.system_state.map(target_fn).astype(int).to_numpy()
        y_test = candidate_test.system_state.map(target_fn).astype(int).to_numpy()
        fit.fit(candidate_train[x_cols], y_train)
        p_test = fit.predict_proba(candidate_test[x_cols])[:, 1]
        train_prev = float(y_train.mean())
        test_prev = float(y_test.mean())
        cutoff = float(frozen_thresholds[target])
        predicted = p_test >= cutoff
        baseline_brier = float(brier_score_loss(y_test, np.full(len(y_test), train_prev)))
        out = {
            "selected_model": model_name,
            "validation_cutoff": cutoff,
            "cutoff_type": "Validation maximum-F1 classifier cutoff; not operational threshold.",
            "train_n": len(y_train), "train_events": int(y_train.sum()), "train_prevalence": train_prev,
            "test_n": len(y_test), "test_events": int(y_test.sum()), "test_prevalence": test_prev,
            "test_prevalence_wilson_95": wilson(int(y_test.sum()), len(y_test)),
            "average_precision": float(average_precision_score(y_test, p_test)),
            "test_prevalence_average_precision_baseline": test_prev,
            "roc_auc": float(roc_auc_score(y_test, p_test)),
            "brier_score": float(brier_score_loss(y_test, p_test)),
            "constant_training_prevalence_brier": baseline_brier,
            "calibration_slope_intercept": calibration_summary(y_test, p_test),
            "precision_at_frozen_cutoff": float(precision_score(y_test, predicted, zero_division=0)),
            "recall_at_frozen_cutoff": float(recall_score(y_test, predicted, zero_division=0)),
            "f1_at_frozen_cutoff": float(f1_score(y_test, predicted, zero_division=0)),
            "confusion_matrix_tn_fp_fn_tp": confusion_matrix(y_test, predicted, labels=[0,1]).tolist(),
            "stratified_bootstrap_95": bootstrap_metrics(y_test, p_test),
            "per_architecture": {},
        }
        for arch in RECOMMENDER_ARCHS:
            mask = candidate_test.architecture_type.eq(arch).to_numpy()
            yy, pp = y_test[mask], p_test[mask]
            out["per_architecture"][arch] = {"n": len(yy), "events": int(yy.sum()),
                "prevalence": float(yy.mean()), "prevalence_wilson_95": wilson(int(yy.sum()),len(yy)),
                "average_precision": float(average_precision_score(yy,pp)),
                "roc_auc": float(roc_auc_score(yy,pp)), "brier_score": float(brier_score_loss(yy,pp))}
        results["recommendation_models"][target] = out

    cutpoints = structural_result["cutpoints_num_services"]
    for arch in STRUCT_ARCHS:
        tr, te = train[train.architecture_type == arch].copy(), test[test.architecture_type == arch].copy()
        cuts = cutpoints[arch]
        labels = [f"Q{i+1}" for i in range(len(cuts)+1)]
        tr["service_bin"] = pd.cut(tr.num_services.astype(float), bins=[-np.inf,*cuts,np.inf],
                                   labels=labels, include_lowest=True, right=True).astype(str)
        te["service_bin"] = pd.cut(te.num_services.astype(float), bins=[-np.inf,*cuts,np.inf],
                                   labels=labels, include_lowest=True, right=True).astype(str)
        tr["database_group"] = np.where(tr.num_databases == 1, "one", "multiple")
        te["database_group"] = np.where(te.num_databases == 1, "one", "multiple")
        results["structural_confirmation"][arch] = {}
        for target, target_fn in STRUCT_TARGETS.items():
            ytr = tr.system_state.map(target_fn).astype(int).to_numpy()
            yte = te.system_state.map(target_fn).astype(int).to_numpy()
            pair = {}
            probs = {}
            cols = ["deployment_type", *WORKLOAD, "service_bin", "database_group"]
            for name, structural in [("workload_only", False), ("workload_plus_structure", True)]:
                use_cols = ["deployment_type", *WORKLOAD] + (["service_bin", "database_group"] if structural else [])
                model = structural_calibrate(structural_pipeline(structural))
                model.fit(tr[cols] if structural else tr[use_cols], ytr)
                prob = model.predict_proba(te[cols] if structural else te[use_cols])[:,1]
                probs[name] = prob
                pair[name] = {"average_precision":float(average_precision_score(yte,prob)),
                    "test_prevalence_baseline":float(yte.mean()),"roc_auc":float(roc_auc_score(yte,prob)),
                    "brier_score":float(brier_score_loss(yte,prob))}
            diff = (yte-probs["workload_only"])**2 - (yte-probs["workload_plus_structure"])**2
            rng=np.random.default_rng(SEED)
            draws=np.empty(1000)
            for b in range(len(draws)):
                ix=rng.integers(0,len(diff),size=len(diff))
                draws[b]=diff[ix].mean()
            results["structural_confirmation"][arch][target]={"n":len(yte),"events":int(yte.sum()),
                "models":pair,"brier_improvement_from_structure":float(diff.mean()),
                "paired_bootstrap_95_difference":[float(np.quantile(draws,.025)),float(np.quantile(draws,.975))]}

    OUT.write_text(json.dumps(results,indent=2,sort_keys=True)+"\n")
    print(json.dumps({"output":str(OUT.relative_to(ROOT)),
        "test_rows":results["test_population"],
        "recommendation_summary":{t:{"model":d["selected_model"],"ap":d["average_precision"],
                                      "prevalence":d["test_prevalence"],"brier":d["brier_score"]}
                                   for t,d in results["recommendation_models"].items()},
        "test_used_once":True},indent=2))


if __name__=="__main__":
    main()
