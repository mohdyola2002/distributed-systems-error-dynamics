#!/usr/bin/env python3
"""Create frozen row split and descriptive Phase 2 artifacts using Python stdlib."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import platform
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/raw/distributed_system_architecture_stress_dataset.csv"
PLAN = ROOT / "results/analysis_plan.json"
ASSIGNMENTS = ROOT / "results/split_assignments.csv"
SPLIT_MANIFEST = ROOT / "results/split_manifest.json"
BASELINE = ROOT / "results/phase2_baseline.json"
EDA = ROOT / "results/phase2_eda.md"
ARCHS = ["event_driven", "hybrid", "microservices", "monolith", "serverless"]
STATES = ["healthy", "degraded", "cascading_failure", "total_outage"]
NUMERIC = ["num_services", "num_databases", "requests_per_second", "avg_payload_kb",
           "read_write_ratio", "peak_traffic_multiplier", "cpu_utilization_percent",
           "memory_utilization_percent", "network_latency_ms", "packet_loss_percent",
           "avg_latency_ms", "p95_latency_ms", "error_rate_percent"]
WORKLOAD = ["requests_per_second", "avg_payload_kb", "read_write_ratio", "peak_traffic_multiplier"]


def qtile(values: list[float], p: float) -> float:
    values = sorted(values)
    pos = (len(values) - 1) * p
    lo, hi = math.floor(pos), math.ceil(pos)
    return values[lo] if lo == hi else values[lo] * (hi-pos) + values[hi] * (pos-lo)


def stats(values: list[float]) -> dict[str, float]:
    return {"min": min(values), "p25": qtile(values, .25), "median": qtile(values, .5),
            "p75": qtile(values, .75), "max": max(values)}


def wilson(successes: int, n: int, z: float = 1.959963984540054) -> dict[str, float]:
    p = successes / n
    den = 1 + z*z/n
    center = (p + z*z/(2*n)) / den
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / den
    return {"estimate": p, "lower_95": center-half, "upper_95": center+half}


def digest_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    file_hash = digest_file(DATA)
    if file_hash != plan["dataset_sha256"]:
        raise SystemExit(f"Dataset hash mismatch: {file_hash}")
    with DATA.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)
        fields = reader.fieldnames or []

    strata: dict[tuple[str, str], list[int]] = defaultdict(list)
    for idx, row in enumerate(rows):
        strata[(row["architecture_type"], row["system_state"])].append(idx)
    assignment: list[str | None] = [None] * len(rows)
    split_counts = defaultdict(Counter)
    for (architecture, state), indices in sorted(strata.items()):
        ordered = sorted(indices, key=lambda i: hashlib.sha256(f"42:{i}".encode()).digest())
        n_train = math.floor(.60 * len(ordered))
        n_validation = math.floor(.20 * len(ordered))
        for rank, idx in enumerate(ordered):
            label = "train" if rank < n_train else "validation" if rank < n_train + n_validation else "test"
            assignment[idx] = label
            split_counts[(architecture, state)][label] += 1

    with ASSIGNMENTS.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["row_index", "split", "architecture_type", "system_state"])
        for idx, row in enumerate(rows):
            writer.writerow([idx, assignment[idx], row["architecture_type"], row["system_state"]])
    assignment_hash = digest_file(ASSIGNMENTS)
    manifest = {
        "dataset_sha256": file_hash, "row_count": len(rows), "schema": fields,
        "plan_version": plan["plan_version"], "split_definition": plan["split"],
        "assignment_file": str(ASSIGNMENTS.relative_to(ROOT)),
        "assignment_file_sha256": assignment_hash,
        "split_counts_by_architecture_state": {
            f"{a}|{s}": {sp: split_counts[(a, s)][sp] for sp in ["train", "validation", "test"]}
            for a, s in sorted(strata)
        },
        "split_counts": dict(Counter(assignment)),
        "python_version": platform.python_version(),
        "test_status": "Assigned for final evaluation; no model metrics computed on test.",
    }
    SPLIT_MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    # Training-only prevalence baseline. Validation and test labels are not used here.
    train = [r for r, sp in zip(rows, assignment) if sp == "train"]
    train_counts = Counter(r["system_state"] for r in train)
    unhealthy = sum(s != "healthy" for s in [r["system_state"] for r in train])
    severe = sum(r["system_state"] in {"cascading_failure", "total_outage"} for r in train)
    baseline = {
        "dataset_sha256": file_hash, "split_manifest_sha256": digest_file(SPLIT_MANIFEST),
        "train_rows": len(train), "training_state_counts": {s: train_counts[s] for s in STATES},
        "unhealthy_prevalence_baseline": unhealthy / len(train),
        "severe_prevalence_baseline": severe / len(train),
        "unhealthy_prevalence_wilson_95": wilson(unhealthy, len(train)),
        "severe_prevalence_wilson_95": wilson(severe, len(train)),
        "evaluation_scope": "Training-split descriptive prevalence only; no model or validation/test metric.",
        "limitation": "A prevalence predictor ignores all features and does not estimate comparative architectural benefit."
    }
    BASELINE.write_text(json.dumps(baseline, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    # Descriptive EDA on training rows only to preserve a clean validation/test boundary.
    by_arch = defaultdict(list)
    cause_counts = Counter()
    for row, split in zip(rows, assignment):
        if split != "train":
            continue
        by_arch[row["architecture_type"]].append(row)
        cause_counts[(row["architecture_type"], row["system_state"], row["root_cause"])] += 1
    lines = ["# Phase 2: Training-split descriptive EDA", "",
             f"Dataset SHA-256: `{file_hash}`  ",
             "Scope: training split only; validation/test outcomes were not used for EDA or decisions.", "",
             "## Architecture and state counts (training)", "",
             "| Architecture | n | Healthy | Degraded | Cascading | Total outage | Unhealthy rate (95% Wilson) | Severe rate (95% Wilson) |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for a in ARCHS:
        group = by_arch[a]
        counts = Counter(r["system_state"] for r in group)
        n = len(group)
        u = wilson(n-counts["healthy"], n)
        s = wilson(counts["cascading_failure"]+counts["total_outage"], n)
        lines.append(f"| {a} | {n} | {counts['healthy']} | {counts['degraded']} | {counts['cascading_failure']} | {counts['total_outage']} | {u['estimate']:.4f} ({u['lower_95']:.4f}–{u['upper_95']:.4f}) | {s['estimate']:.4f} ({s['lower_95']:.4f}–{s['upper_95']:.4f}) |")
    lines += ["", "## Structural and workload summaries (training)", "",
              "Values are min / median / max; workload distributions are not structural size.", "",
              "| Architecture | Services | Databases | Requests/sec | Payload KB | Read/write | Peak multiplier |",
              "|---|---|---|---|---|---|---|"]
    for a in ARCHS:
        group = by_arch[a]
        def display(col: str) -> str:
            x = stats([float(r[col]) for r in group])
            return f"{x['min']:.2f} / {x['median']:.2f} / {x['max']:.2f}"
        lines.append("| " + " | ".join([a, display("num_services"), display("num_databases"),
                     display("requests_per_second"), display("avg_payload_kb"),
                     display("read_write_ratio"), display("peak_traffic_multiplier")]) + " |")
    lines += ["", "## Recorded root causes (training)", "",
              "Counts by architecture and state. Root cause is a recorded label, not verified causal attribution.", "",
              "| Architecture | State | Root cause | n |", "|---|---|---|---:|"]
    for (a, state, cause), count in sorted(cause_counts.items()):
        if cause != "none":
            lines.append(f"| {a} | {state} | {cause} | {count} |")
    lines += ["", "## Training prevalence baselines", "",
              f"- Unhealthy prevalence: {baseline['unhealthy_prevalence_baseline']:.6f}.",
              f"- Severe prevalence: {baseline['severe_prevalence_baseline']:.6f}.",
              "- These are reference rates only, not fitted models or architecture rankings.", "",
              "## Interpretation limits", "",
              "The user-provided data description calls rows snapshots, but the CSV has no timestamp or system/run identifier. This split is stratified by architecture and state at row level and cannot measure future prediction or prevent hidden scenario-level dependence. Architecture risks are conditional associations. Monolith is only observed at 1–4 services; because no other architecture occurs at those sizes, abstain from a comparative architecture recommendation there. Exclude monolith at 5+ services.", "",
              "The Phase 1 label audit found `error_rate_percent > 15` perfectly separates severe from non-severe rows. This is a target-proxy warning that must be resolved against generation rules before interpreting model performance.", ""]
    EDA.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"split_counts": manifest["split_counts"], "baseline": baseline,
                      "split_manifest": str(SPLIT_MANIFEST.relative_to(ROOT)),
                      "eda": str(EDA.relative_to(ROOT))}, indent=2))


if __name__ == "__main__":
    main()
