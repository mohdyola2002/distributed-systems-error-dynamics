import unittest

from scripts.phase3_agent_workflow import (
    EvidenceTool,
    NumericClaim,
    ROLE_ALLOWLISTS,
    RunState,
    build_evidence_registry,
    run_workflow,
    validate_findings,
    Finding,
)


class Phase3WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = build_evidence_registry()

    def test_workflow_is_deterministic_and_evidence_linked(self):
        first = run_workflow()
        second = run_workflow()
        self.assertEqual(first, second)
        self.assertEqual(first["execution_mode"], "deterministic_offline_role_pipeline_no_llm")
        self.assertEqual(first["status"], "completed")
        self.assertTrue(all(f["evidence_ids"] for f in first["findings"]))
        self.assertTrue(all(eid in first["evidence_registry"] for f in first["findings"] for eid in f["evidence_ids"]))

    def test_roles_cannot_read_unallowlisted_evidence(self):
        state = RunState()
        tool = EvidenceTool(self.registry, ROLE_ALLOWLISTS["workload"], state)
        with self.assertRaises(PermissionError):
            tool.get("E05_SEVERE_TEST_MODEL")

    def test_evidence_tool_call_budget_is_enforced(self):
        state = RunState()
        tool = EvidenceTool(self.registry, {"E01_DATASET_AUDIT"}, state)
        for _ in range(5):
            tool.get("E01_DATASET_AUDIT")
        with self.assertRaises(RuntimeError):
            tool.get("E01_DATASET_AUDIT")

    def test_validator_rejects_uncited_findings(self):
        finding = Finding("F_BAD", "workload", "Unsupported.", "descriptive", (), "review")
        with self.assertRaises(ValueError):
            validate_findings([finding], self.registry)

    def test_validator_checks_numeric_claim_against_artifact_value(self):
        evidence = self.registry["E01_DATASET_AUDIT"]
        valid = Finding("F_NUM", "workload", "200000 rows.", "descriptive", (evidence.evidence_id,), "report",
                        (NumericClaim("rows", 200000, evidence.evidence_id, ("rows",)),))
        validate_findings([valid], self.registry)
        invalid = Finding("F_NUM_BAD", "workload", "200001 rows.", "descriptive", (evidence.evidence_id,), "report",
                          (NumericClaim("rows", 200001, evidence.evidence_id, ("rows",)),))
        with self.assertRaises(ValueError):
            validate_findings([invalid], self.registry)

    def test_validator_rejects_unsupported_best_architecture_claim(self):
        finding = Finding("F_BAD", "recommendation", "Pick one.", "recommendation", ("E05_SEVERE_TEST_MODEL",), "recommend")
        with self.assertRaises(ValueError):
            validate_findings([finding], self.registry)

    def test_recommendation_and_threshold_nodes_abstain(self):
        findings = {item["role"]: item for item in run_workflow()["findings"]}
        self.assertEqual(findings["recommendation"]["decision"], "abstain")
        self.assertEqual(findings["threshold"]["decision"], "report_no_threshold")


if __name__ == "__main__":
    unittest.main()
