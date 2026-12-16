#!/usr/bin/env python3
"""Deterministic Phase 1 audit for the supplied architecture CSV (stdlib only)."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data/raw/distributed_system_architecture_stress_dataset.csv"
OUT_PATH = ROOT / "results/phase1_audit.json"
EXPECTED_COLUMNS = [
    "architecture_type", "deployment_type", "communication_type", "num_services",
    "num_databases", "requests_per_second", "avg_payload_kb", "read_write_ratio",
    "peak_traffic_multiplier", "cpu_utilization_percent", "memory_utilization_percent",
    "network_latency_ms", "packet_loss_percent", "avg_latency_ms", "p95_latency_ms",
    "error_rate_percent", "db_connection_pool_exhausted", "retry_storm_detected",
    "circuit_breaker_open", "system_state", "root_cause",
]
NUMERIC = [c for c in EXPECTED_COLUMNS if c not in {
    "architecture_type", "deployment_type", "communication_type", "system_state", "root_cause"
}]
WORKLOAD = ["requests_per_second", "avg_payload_kb", "read_write_ratio", "peak_traffic_multiplier"]
STATES = ["healthy", "degraded", "cascading_failure", "total_outage"]
ARCHS = ["event_driven", "hybrid", "microservices", "monolith", "serverless"]
DEPLOYMENTS = ["cloud", "on_prem", "hybrid"]


def quantile(values: list[float], p: float) -> float:
    xs = sorted(values)
    pos = (len(xs) - 1) * p
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return xs[lo]
    return xs[lo] * (hi - pos) + xs[hi] * (pos - lo)


def stats(values: list[float]) -> dict[str, float]:
    return {"min": min(values), "p05": quantile(values, .05), "median": quantile(values, .5),
            "p95": quantile(values, .95), "max": max(values)}


def main() -> None:
    digest = hashlib.sha256()
    with CSV_PATH.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    columns: list[str]
    rows: list[dict[str, str]] = []
    with CSV_PATH.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        for row in reader:
            rows.append(row)

    missing = {c: sum(r.get(c) in (None, "") for r in rows) for c in columns}
    exact_duplicates = len(rows) - len({tuple(r.get(c) for c in columns) for r in rows})
    design_fields = ["architecture_type", "deployment_type", "communication_type", "num_services",
                     "num_databases", *WORKLOAD]
    design_profiles = defaultdict(Counter)
    for row in rows:
        design_profiles[tuple(row[c] for c in design_fields)][row["system_state"]] += 1
    repeated_design_profiles = {"unique_profiles": len(design_profiles),
                                "profiles_repeated": sum(sum(v.values()) > 1 for v in design_profiles.values()),
                                "rows_in_repeated_profiles": sum(sum(v.values()) for v in design_profiles.values() if sum(v.values()) > 1),
                                "repeated_profiles_with_multiple_states": sum(len(v) > 1 for v in design_profiles.values() if sum(v.values()) > 1)}
    typed: list[dict[str, object]] = []
    invalid_numeric = Counter()
    for row in rows:
        out: dict[str, object] = dict(row)
        for c in NUMERIC:
            try:
                out[c] = float(row[c])
            except (ValueError, TypeError):
                invalid_numeric[c] += 1
                out[c] = None
        typed.append(out)

    cats = {c: dict(sorted(Counter(str(r[c]) for r in typed).items()))
            for c in ["architecture_type", "deployment_type", "communication_type", "system_state", "root_cause"]}
    by_arch = defaultdict(list)
    by_deploy_arch = defaultdict(list)
    state_counts = Counter()
    cause_state = Counter()
    flags_state = {c: Counter() for c in ["db_connection_pool_exhausted", "retry_storm_detected", "circuit_breaker_open"]}
    for r in typed:
        a = str(r["architecture_type"])
        by_arch[a].append(r)
        by_deploy_arch[(str(r["deployment_type"]), a)].append(r)
        state_counts[(a, str(r["system_state"]))] += 1
        cause_state[(str(r["root_cause"]), str(r["system_state"]))] += 1
        for flag in flags_state:
            flags_state[flag][(str(r[flag]), str(r["system_state"]))] += 1

    range_checks = {}
    for c, low, high in [("num_services", 1, None), ("num_databases", 1, None),
                         ("requests_per_second", 0, None), ("avg_payload_kb", 0, None),
                         ("read_write_ratio", 0, 1), ("peak_traffic_multiplier", 0, None),
                         ("cpu_utilization_percent", 0, 100), ("memory_utilization_percent", 0, 100),
                         ("network_latency_ms", 0, None), ("packet_loss_percent", 0, 100),
                         ("avg_latency_ms", 0, None), ("p95_latency_ms", 0, None),
                         ("error_rate_percent", 0, 100)]:
        vals = [float(r[c]) for r in typed]
        range_checks[c] = {"min": min(vals), "max": max(vals),
                           "outside_expected_broad_range": sum(v < low or (high is not None and v > high) for v in vals),
                           "non_integer_count": sum(not v.is_integer() for v in vals) if c in ["num_services", "num_databases"] else None}
    flag_values = {c: sorted({float(r[c]) for r in typed}) for c in flags_state}

    arch_state = {a: {s: state_counts[(a, s)] for s in STATES} for a in ARCHS}
    root_state = {cause: {s: cause_state[(cause, s)] for s in STATES} for cause in sorted(cats["root_cause"])}
    flag_state = {flag: {v: {s: flags_state[flag][(v, s)] for s in STATES}
                         for v in sorted({k[0] for k in flags_state[flag]})} for flag in flags_state}

    distributions = {}
    for a in ARCHS:
        group = by_arch[a]
        distributions[a] = {c: stats([float(r[c]) for r in group]) for c in NUMERIC}

    # A conservative shared workload box: per deployment, intersect each workload
    # variable's architecture-specific central 90% interval, then count rows that
    # fall inside all four intervals. This is a support diagnostic, not a model.
    shared_box = {}
    for d in DEPLOYMENTS:
        intervals = {}
        for c in WORKLOAD:
            arch_ranges = {}
            for a in ARCHS:
                group = by_deploy_arch[(d, a)]
                if group:
                    q = stats([float(r[c]) for r in group])
                    arch_ranges[a] = [q["p05"], q["p95"]]
            if len(arch_ranges) != len(ARCHS):
                intervals[c] = {"available_architectures": sorted(arch_ranges), "intersection": None}
                continue
            lower = max(v[0] for v in arch_ranges.values())
            upper = min(v[1] for v in arch_ranges.values())
            intervals[c] = {"by_architecture_p05_p95": arch_ranges,
                            "intersection": [lower, upper] if lower <= upper else None}
        feasible = all(v.get("intersection") is not None for v in intervals.values())
        counts = {}
        if feasible:
            bounds = {c: v["intersection"] for c, v in intervals.items()}
            for a in ARCHS:
                supported = [r for r in by_deploy_arch[(d, a)] if all(
                    bounds[c][0] <= float(r[c]) <= bounds[c][1] for c in WORKLOAD)]
                sc = Counter(str(r["system_state"]) for r in supported)
                counts[a] = {"n": len(supported), "states": {s: sc[s] for s in STATES},
                             "unhealthy": len(supported) - sc["healthy"],
                             "severe": sc["cascading_failure"] + sc["total_outage"]}
        shared_box[d] = {"intervals": intervals, "all_dimensions_overlap": feasible,
                         "joint_box_counts": counts}

    boundaries = {}
    for state in STATES:
        group = [r for r in typed if r["system_state"] == state]
        boundaries[state] = {c: {"min": min(float(r[c]) for r in group), "max": max(float(r[c]) for r in group)}
                             for c in ["avg_latency_ms", "p95_latency_ms", "error_rate_percent", "cpu_utilization_percent"]}

    rule_probes = {}
    probes = {
        "error_rate_gt_15": lambda r: float(r["error_rate_percent"]) > 15,
        "error_rate_gt_5": lambda r: float(r["error_rate_percent"]) > 5,
        "cpu_gt_90": lambda r: float(r["cpu_utilization_percent"]) > 90,
        "p95_gt_300": lambda r: float(r["p95_latency_ms"]) > 300,
        "circuit_breaker_open": lambda r: float(r["circuit_breaker_open"]) == 1,
        "retry_storm_detected": lambda r: float(r["retry_storm_detected"]) == 1,
        "dependency_root_cause": lambda r: r["root_cause"] == "service_dependency_failure",
    }
    for name, predicate in probes.items():
        table = Counter((str(r["system_state"]), predicate(r)) for r in typed)
        rule_probes[name] = {s: {str(v).lower(): table[(s, v)] for v in (False, True)} for s in STATES}

    severe = sum(arch_state[a][s] for a in ARCHS for s in ["cascading_failure", "total_outage"])
    unhealthy = len(rows) - sum(arch_state[a]["healthy"] for a in ARCHS)
    result = {
        "file": str(CSV_PATH.relative_to(ROOT)), "sha256": digest.hexdigest(),
        "bytes": CSV_PATH.stat().st_size, "rows": len(rows), "columns_count": len(columns),
        "columns": columns, "expected_columns_match_exactly": columns == EXPECTED_COLUMNS,
        "missing_by_column": missing, "exact_duplicate_rows": exact_duplicates,
        "invalid_numeric_by_column": dict(invalid_numeric), "category_counts": cats,
        "range_checks": range_checks, "binary_flag_values": flag_values,
        "repeated_exact_design_profiles": repeated_design_profiles,
        "architecture_by_state": arch_state, "unhealthy_count": unhealthy,
        "unhealthy_rate": unhealthy / len(rows), "severe_count": severe,
        "severe_rate": severe / len(rows), "root_cause_by_state": root_state,
        "flag_by_state": flag_state, "numeric_by_architecture": distributions,
        "label_boundary_ranges": boundaries, "label_rule_probes": rule_probes,
        "shared_workload_box_by_deployment": shared_box,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ["sha256", "bytes", "rows", "columns_count",
          "expected_columns_match_exactly", "missing_by_column", "exact_duplicate_rows",
          "invalid_numeric_by_column", "range_checks", "binary_flag_values",
          "repeated_exact_design_profiles", "unhealthy_count", "unhealthy_rate", "severe_count",
          "severe_rate", "shared_workload_box_by_deployment"]}, indent=2, sort_keys=True))
    print(f"Wrote {OUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
