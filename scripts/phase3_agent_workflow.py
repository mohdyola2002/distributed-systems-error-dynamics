#!/usr/bin/env python3
"""Offline, evidence-bound orchestration prototype for Day 3.

This is deliberately not an LLM simulation. Specialist nodes are deterministic
Python functions over a read-only evidence registry. A live model adapter is
not configured; the API boundary is documented for future approved evaluation.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MAX_CALLS_PER_ROLE = 5
MAX_TOTAL_CALLS = 24
RUN_ID = "phase3-offline-evidence-workflow-v1"


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    source_path: str
    source_sha256: str
    split: str
    method: str
    value: Any
    limitations: tuple[str, ...]


@dataclass(frozen=True)
class Finding:
    finding_id: str
    role: str
    statement: str
    finding_type: str
    evidence_ids: tuple[str, ...]
    decision: str
    quantitative_claims: tuple["NumericClaim", ...] = ()


@dataclass(frozen=True)
class NumericClaim:
    metric: str
    value: float
    evidence_id: str
    value_path: tuple[str, ...]


@dataclass
class RunState:
    run_id: str = RUN_ID
    status: str = "running"
    retry_count: int = 0
    tool_calls: int = 0
    findings: list[Finding] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _read_json(relpath: str) -> tuple[dict[str, Any], str]:
    path = ROOT / relpath
    payload = path.read_bytes()
    return json.loads(payload), hashlib.sha256(payload).hexdigest()


def build_evidence_registry() -> dict[str, Evidence]:
    audit, audit_hash = _read_json("results/phase1_audit.json")
    structural, structural_hash = _read_json("results/phase2_structural_results.json")
    operational, operational_hash = _read_json("results/phase2_operational_profiles.json")
    test, test_hash = _read_json("results/phase2_test_results.json")

    label_probe = audit["label_rule_probes"]["error_rate_gt_15"]
    severe_states = {"cascading_failure", "total_outage"}
    severe_true = sum(int(label_probe[s]["true"]) for s in severe_states)
    severe_false = sum(int(label_probe[s]["false"]) for s in severe_states)
    nonsevere_true = sum(int(label_probe[s]["true"]) for s in label_probe if s not in severe_states)
    nonsevere_false = sum(int(label_probe[s]["false"]) for s in label_probe if s not in severe_states)

    cloud_box = audit["shared_workload_box_by_deployment"]["cloud"]
    box_support = cloud_box["joint_box_counts"]

    risk_spans: dict[str, float] = {}
    for architecture, profile in structural["risk_profiles"].items():
        values: list[float] = []
        for deployment in profile["by_deployment"].values():
            target = deployment.get("targets", {}).get("unhealthy", {})
            for rate in target.get("service_bin_adjusted_risk", {}).values():
                if isinstance(rate, dict) and isinstance(rate.get("mean"), (int, float)):
                    values.append(float(rate["mean"]))
        risk_spans[architecture] = round((max(values) - min(values)) * 100, 3) if values else 0.0

    structural_test = {}
    for architecture, results in test["structural_confirmation"].items():
        unhealthy = results["unhealthy"]
        structural_test[architecture] = {
            "events": unhealthy["events"],
            "n": unhealthy["n"],
            "brier_improvement_from_structure": unhealthy["brier_improvement_from_structure"],
            "paired_bootstrap_95_difference": unhealthy["paired_bootstrap_95_difference"],
        }

    records: list[tuple[str, str, str, Any, tuple[str, ...]]] = [
        ("E01_DATASET_AUDIT", "results/phase1_audit.json", "all rows; descriptive audit", {
            "rows": audit["rows"], "columns": audit["columns_count"], "sha256": audit["sha256"],
            "missing_cells": sum(int(x) for x in audit["missing_by_column"].values()),
            "duplicate_rows": audit["exact_duplicate_rows"],
        }, ("Synthetic provenance and generator code were user-described but not independently verified.",)),
        ("E02_SEVERE_LABEL_PROXY", "results/phase1_audit.json", "all rows; cross-tab label-rule probe", {
            "error_rate_gt_15": {"severe_true": severe_true, "severe_false": severe_false,
                                 "nonsevere_true": nonsevere_true, "nonsevere_false": nonsevere_false},
        }, ("This is a source-data label association, not proof of the generator's implementation.",)),
        ("E03_CLOUD_COMMON_SUPPORT", "results/phase1_audit.json", "all rows; central workload support box", {
            "deployment": "cloud", "architecture_counts": box_support,
        }, ("Support counts do not establish exchangeability or causal comparability.",)),
        ("E04_UNHEALTHY_TEST_MODEL", "results/phase2_test_results.json", "one-time held-out test; non-monolith candidates", {
            "model": test["recommendation_models"]["unhealthy"]["selected_model"],
            "n": test["recommendation_models"]["unhealthy"]["test_n"],
            "events": test["recommendation_models"]["unhealthy"]["test_events"],
            "prevalence": test["recommendation_models"]["unhealthy"]["test_prevalence"],
            "average_precision": test["recommendation_models"]["unhealthy"]["average_precision"],
            "prevalence_ap_baseline": test["recommendation_models"]["unhealthy"]["test_prevalence_average_precision_baseline"],
            "roc_auc": test["recommendation_models"]["unhealthy"]["roc_auc"],
            "brier": test["recommendation_models"]["unhealthy"]["brier_score"],
            "constant_brier": test["recommendation_models"]["unhealthy"]["constant_training_prevalence_brier"],
        }, ("Classifies synthetic snapshot labels; lacks temporal and system grouping.", "Not a causal architecture contrast.")),
        ("E05_SEVERE_TEST_MODEL", "results/phase2_test_results.json", "one-time held-out test; non-monolith candidates", {
            "model": test["recommendation_models"]["severe"]["selected_model"],
            "n": test["recommendation_models"]["severe"]["test_n"],
            "events": test["recommendation_models"]["severe"]["test_events"],
            "prevalence": test["recommendation_models"]["severe"]["test_prevalence"],
            "average_precision": test["recommendation_models"]["severe"]["average_precision"],
            "prevalence_ap_baseline": test["recommendation_models"]["severe"]["test_prevalence_average_precision_baseline"],
            "roc_auc": test["recommendation_models"]["severe"]["roc_auc"],
            "roc_auc_ci": test["recommendation_models"]["severe"]["stratified_bootstrap_95"]["roc_auc"],
            "brier": test["recommendation_models"]["severe"]["brier_score"],
            "constant_brier": test["recommendation_models"]["severe"]["constant_training_prevalence_brier"],
        }, ("Rare synthetic event; event count is limited.", "The test split is final-reporting only and cannot be reused for tuning.")),
        ("E06_STRUCTURAL_VALIDATION", "results/phase2_structural_results.json", "validation profiles; within architecture", {
            "unhealthy_service_group_risk_span_percentage_points": risk_spans,
            "threshold_status": structural["threshold_status"],
        }, ("Profile intervals omit model-fitting uncertainty.", "Adjusted associations are not causal effects.")),
        ("E07_STRUCTURAL_TEST", "results/phase2_test_results.json", "one-time held-out test; within architecture", structural_test,
         ("Paired row bootstrap assumes independent rows.", "Do not select features or thresholds using this result.")),
        ("E08_ROOT_CAUSE_SCOPE", "results/phase2_operational_profiles.json", "training split only; descriptive profiles", {
            "scope": operational["scope"], "architecture_categories": sorted(operational["root_causes_by_architecture_state"]),
        }, ("Recorded labels are unverified diagnoses and can encode the outcome.", "No causal root-cause claim.")),
        ("E09_RECOMMENDATION_FEATURE_POLICY", "results/analysis_plan.json", "frozen before test evaluation", {
            "predictors": ["deployment_type", "requests_per_second", "avg_payload_kb", "read_write_ratio", "peak_traffic_multiplier"],
            "excluded": ["operational metrics", "outcome flags", "system_state", "root_cause"],
            "size_gate": "monolith 1-4 only; non-monolith 5-59 only; abstain from comparative ranking at 1-4",
        }, ("Non-monolith only for comparative recommendation because size support is disjoint.",)),
        ("E10_SPLIT_AND_LIMITS", "results/phase2_test_results.json", "frozen split final evaluation", {
            "test_used_once": test["test_population"]["test_used_once"],
            "split_assignment_sha256": test["split_assignment_sha256"],
            "total_test_rows": test["test_population"]["total_test_rows"],
            "comparison_test_rows": test["test_population"]["comparison_test_rows"],
            "policy": test["policy"],
        }, ("No system ID or timestamp; cannot estimate future-system generalization.",)),
    ]
    registry: dict[str, Evidence] = {}
    for evidence_id, path, split, value, limitations in records:
        source_hash = {
            "results/phase1_audit.json": audit_hash,
            "results/phase2_structural_results.json": structural_hash,
            "results/phase2_operational_profiles.json": operational_hash,
            "results/phase2_test_results.json": test_hash,
            "results/analysis_plan.json": _read_json("results/analysis_plan.json")[1],
        }[path]
        method = "deterministic extraction from frozen project artifact"
        registry[evidence_id] = Evidence(evidence_id, path, source_hash, split, method, value, limitations)
    return registry


class EvidenceTool:
    """Read-only tool exposing only evidence IDs allowlisted for a role."""

    def __init__(self, registry: dict[str, Evidence], allowed_ids: set[str], state: RunState):
        self.registry = registry
        self.allowed_ids = allowed_ids
        self.state = state
        self.calls = 0

    def get(self, evidence_id: str) -> Evidence:
        if evidence_id not in self.allowed_ids:
            raise PermissionError(f"Evidence ID is not allowlisted for this role: {evidence_id}")
        if self.calls >= MAX_CALLS_PER_ROLE or self.state.tool_calls >= MAX_TOTAL_CALLS:
            raise RuntimeError("Evidence tool call budget exceeded")
        self.calls += 1
        self.state.tool_calls += 1
        return self.registry[evidence_id]


ROLE_ALLOWLISTS: dict[str, set[str]] = {
    "workload": {"E01_DATASET_AUDIT", "E03_CLOUD_COMMON_SUPPORT", "E09_RECOMMENDATION_FEATURE_POLICY"},
    "structural": {"E06_STRUCTURAL_VALIDATION", "E07_STRUCTURAL_TEST", "E09_RECOMMENDATION_FEATURE_POLICY"},
    "reliability": {"E04_UNHEALTHY_TEST_MODEL", "E05_SEVERE_TEST_MODEL", "E10_SPLIT_AND_LIMITS"},
    "root_cause": {"E02_SEVERE_LABEL_PROXY", "E08_ROOT_CAUSE_SCOPE"},
    "threshold": {"E02_SEVERE_LABEL_PROXY", "E05_SEVERE_TEST_MODEL", "E06_STRUCTURAL_VALIDATION", "E07_STRUCTURAL_TEST"},
    "recommendation": {"E03_CLOUD_COMMON_SUPPORT", "E04_UNHEALTHY_TEST_MODEL", "E05_SEVERE_TEST_MODEL", "E09_RECOMMENDATION_FEATURE_POLICY", "E10_SPLIT_AND_LIMITS"},
}


def _finding(fid: str, role: str, text: str, kind: str, ids: tuple[str, ...], decision: str,
             claims: tuple[NumericClaim, ...] = ()) -> Finding:
    return Finding(fid, role, text, kind, ids, decision, claims)


def run_role(role: str, tool: EvidenceTool) -> Finding:
    if role == "workload":
        audit = tool.get("E01_DATASET_AUDIT")
        support = tool.get("E03_CLOUD_COMMON_SUPPORT")
        policy = tool.get("E09_RECOMMENDATION_FEATURE_POLICY")
        return _finding("F_WORKLOAD", role,
            f"The audit covers {audit.value['rows']:,} rows; cloud common-support counts exist for all five architectures. Apply the frozen size gate: {policy.value['size_gate']}.",
            "descriptive_support", (audit.evidence_id, support.evidence_id, policy.evidence_id), "restrict_to_supported_profiles",
            (NumericClaim("dataset_rows", float(audit.value["rows"]), audit.evidence_id, ("rows",)),))
    if role == "structural":
        validation = tool.get("E06_STRUCTURAL_VALIDATION")
        test = tool.get("E07_STRUCTURAL_TEST")
        spans = validation.value["unhealthy_service_group_risk_span_percentage_points"]
        max_arch, max_span = max(spans.items(), key=lambda item: item[1])
        return _finding("F_STRUCTURAL", role,
            f"Validation service-group unhealthy-risk spans were all below five points (largest {max_span:.3f} points for {max_arch}); held-out structural Brier changes are small or inconsistent.",
            "within_architecture_association", (validation.evidence_id, test.evidence_id), "no_structural_threshold",
            (NumericClaim("largest_unhealthy_service_group_span_pp", float(max_span), validation.evidence_id,
                          ("unhealthy_service_group_risk_span_percentage_points", max_arch)),))
    if role == "reliability":
        unhealthy = tool.get("E04_UNHEALTHY_TEST_MODEL")
        severe = tool.get("E05_SEVERE_TEST_MODEL")
        limits = tool.get("E10_SPLIT_AND_LIMITS")
        u, s = unhealthy.value, severe.value
        return _finding("F_RELIABILITY", role,
            f"Held-out unhealthy AP was {u['average_precision']:.3f} vs prevalence {u['prevalence']:.3f}; severe AP was {s['average_precision']:.3f} vs prevalence {s['prevalence']:.4f}, with ROC-AUC {s['roc_auc']:.3f}.",
            "heldout_classification", (unhealthy.evidence_id, severe.evidence_id, limits.evidence_id), "severe_model_not_recommendation_grade",
            (NumericClaim("unhealthy_average_precision", float(u["average_precision"]), unhealthy.evidence_id, ("average_precision",)),
             NumericClaim("unhealthy_prevalence", float(u["prevalence"]), unhealthy.evidence_id, ("prevalence",)),
             NumericClaim("severe_average_precision", float(s["average_precision"]), severe.evidence_id, ("average_precision",)),
             NumericClaim("severe_prevalence", float(s["prevalence"]), severe.evidence_id, ("prevalence",)),
             NumericClaim("severe_roc_auc", float(s["roc_auc"]), severe.evidence_id, ("roc_auc",))))
    if role == "root_cause":
        proxy = tool.get("E02_SEVERE_LABEL_PROXY")
        causes = tool.get("E08_ROOT_CAUSE_SCOPE")
        counts = proxy.value["error_rate_gt_15"]
        return _finding("F_ROOT_CAUSE", role,
            f"The >15% error-rate probe separates severe labels exactly in the audited rows ({counts['severe_true']} severe above the rule; {counts['severe_false']} severe below; {counts['nonsevere_true']} non-severe above). Recorded causes remain descriptive only.",
            "label_validity_and_description", (proxy.evidence_id, causes.evidence_id), "request_generator_rules_before_diagnosis_claim",
            (NumericClaim("severe_above_error_rule", float(counts["severe_true"]), proxy.evidence_id, ("error_rate_gt_15", "severe_true")),
             NumericClaim("severe_below_error_rule", float(counts["severe_false"]), proxy.evidence_id, ("error_rate_gt_15", "severe_false")),
             NumericClaim("nonsevere_above_error_rule", float(counts["nonsevere_true"]), proxy.evidence_id, ("error_rate_gt_15", "nonsevere_true"))))
    if role == "threshold":
        proxy = tool.get("E02_SEVERE_LABEL_PROXY")
        severe = tool.get("E05_SEVERE_TEST_MODEL")
        structural = tool.get("E06_STRUCTURAL_VALIDATION")
        heldout_structure = tool.get("E07_STRUCTURAL_TEST")
        return _finding("F_THRESHOLD", role,
            "No meaningful structural or operational risk threshold is supported: service-group ranges do not reach the provisional five-point unhealthy criterion, severe discrimination is weak, and the label rule is unresolved.",
            "threshold_assessment", (proxy.evidence_id, severe.evidence_id, structural.evidence_id, heldout_structure.evidence_id), "report_no_threshold")
    if role == "recommendation":
        support = tool.get("E03_CLOUD_COMMON_SUPPORT")
        unhealthy = tool.get("E04_UNHEALTHY_TEST_MODEL")
        severe = tool.get("E05_SEVERE_TEST_MODEL")
        policy = tool.get("E09_RECOMMENDATION_FEATURE_POLICY")
        limits = tool.get("E10_SPLIT_AND_LIMITS")
        return _finding("F_RECOMMENDATION", role,
            "Do not issue a best-architecture ranking from this benchmark. The unhealthy model classifies synthetic labels, severe-risk discrimination is weak, and cost/maintainability plus temporal and system-level evidence are absent. Abstain outside the frozen size and workload support gates.",
            "recommendation_abstention", (support.evidence_id, unhealthy.evidence_id, severe.evidence_id, policy.evidence_id, limits.evidence_id), "abstain")
    raise KeyError(f"Unknown role: {role}")


def validate_findings(findings: list[Finding], registry: dict[str, Evidence]) -> None:
    seen: set[str] = set()
    for finding in findings:
        if finding.finding_id in seen:
            raise ValueError(f"Duplicate finding ID: {finding.finding_id}")
        seen.add(finding.finding_id)
        if not finding.evidence_ids:
            raise ValueError(f"Finding has no evidence: {finding.finding_id}")
        missing = set(finding.evidence_ids) - registry.keys()
        if missing:
            raise ValueError(f"Finding cites unknown evidence: {sorted(missing)}")
        if finding.role == "recommendation" and finding.decision == "recommend":
            raise ValueError("Unvalidated architecture recommendation cannot be emitted")
        if finding.role == "threshold" and finding.decision not in {"report_no_threshold", "candidate_requires_review"}:
            raise ValueError("Threshold node must report null or an explicitly reviewed candidate")
        if finding.role == "root_cause" and "causal" in finding.statement.lower():
            raise ValueError("Recorded-cause profiles cannot claim causality")
        for claim in finding.quantitative_claims:
            if claim.evidence_id not in finding.evidence_ids:
                raise ValueError(f"Numeric claim is not linked by the finding: {claim.metric}")
            source: Any = registry[claim.evidence_id].value
            for component in claim.value_path:
                source = source[component]
            if not isinstance(source, (int, float)) or not math.isclose(float(source), claim.value, rel_tol=0, abs_tol=1e-12):
                raise ValueError(f"Numeric claim does not match evidence: {claim.metric}")


def run_workflow() -> dict[str, Any]:
    registry = build_evidence_registry()
    state = RunState()
    roles = ["workload", "structural", "reliability", "root_cause", "threshold", "recommendation"]
    for role in roles:
        tool = EvidenceTool(registry, ROLE_ALLOWLISTS[role], state)
        state.findings.append(run_role(role, tool))
    validate_findings(state.findings, registry)
    state.status = "completed"
    manifest = {
        "run_id": state.run_id,
        "execution_mode": "deterministic_offline_role_pipeline_no_llm",
        "status": state.status,
        "roles": roles,
        "tool_policy": {"read_only": True, "allowlisted_evidence_ids": {k: sorted(v) for k, v in ROLE_ALLOWLISTS.items()},
                        "max_calls_per_role": MAX_CALLS_PER_ROLE, "max_calls_total": MAX_TOTAL_CALLS,
                        "retry_count": state.retry_count, "actual_calls": state.tool_calls},
        "evidence_registry": {k: asdict(v) for k, v in registry.items()},
        "findings": [asdict(f) for f in state.findings],
        "warnings": ["No LLM or LangGraph runtime was used; roles are deterministic Python nodes.",
                     "No live single-agent or multi-agent model comparison was run; provider and budget were not approved.",
                     "The held-out test split was read only from its frozen final-result JSON; it was not re-evaluated or tuned."],
        "cost_usd": 0,
    }
    return manifest


def write_outputs() -> dict[str, Any]:
    result = run_workflow()
    output = ROOT / "results/phase3_agent_workflow.json"
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    summary = {
        "run_id": result["run_id"], "workflow_sha256": digest,
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "command": ".venv/bin/python scripts/phase3_agent_workflow.py",
        "execution_mode": result["execution_mode"], "status": result["status"],
        "role_count": len(result["roles"]), "finding_count": len(result["findings"]),
        "tool_calls": result["tool_policy"]["actual_calls"], "cost_usd": result["cost_usd"],
        "api_comparison": "not_run_provider_and_budget_not_approved",
        "test_split_reused": False,
        "python_version": __import__("sys").version.split()[0],
        "source_hashes": {record["source_path"]: record["source_sha256"]
                          for record in result["evidence_registry"].values()},
        "verification_command": ".venv/bin/python -m unittest discover -s tests -v",
    }
    eval_path = ROOT / "results/phase3_workflow_evaluation.json"
    eval_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(write_outputs(), indent=2, sort_keys=True))
