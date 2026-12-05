"""Independent consumer contract and subprocess resource-boundary regression tests."""

import copy
import sys
import tempfile
import unittest
from pathlib import Path

from integration_market_data_projects import bounded_run, consume, digest, validate_result


class ConsumerTests(unittest.TestCase):
    def setUp(self):
        self.request = {
            "records": [{"source_id": "synthetic"}],
            "as_of": "2026-01-01T00:00:00Z",
            "knowledge_mode": "SYSTEM_KNOWN",
        }
        self.policy = {"principal": "researcher"}
        self.project = {
            "id": "MDP-04",
            "version": "0.1.0",
            "fixture_output_sha256": digest({"value": "100"}),
        }
        self.result = {
            "schema_version": "mdp-result-v1",
            "project_id": "MDP-04",
            "engine_version": "0.1.0",
            "input_sha256": digest(self.request),
            "policy_sha256": digest(self.policy),
            "output_sha256": digest({"value": "100"}),
            "run_id": digest(
                ["MDP-04", "0.1.0", digest(self.request), digest(self.policy), "researcher"]
            ),
            "generated_at": "2026-01-02T00:00:00Z",
            "as_of": self.request["as_of"],
            "knowledge_mode": "SYSTEM_KNOWN",
            "source_ids": ["synthetic"],
            "warnings": [],
            "data": {"value": "100"},
        }

    def test_valid_versioned_provenance(self):
        validate_result(self.result, self.project, self.request, self.policy)

    def test_fintech_version_requires_explicit_contract_mapping(self):
        result = {**self.result, "schema_version": "fintech-result-v1"}
        with self.assertRaises(ValueError):
            validate_result(result, self.project, self.request, self.policy)
        validate_result(
            result,
            {**self.project, "output_contract": "fintech-result-v1"},
            self.request,
            self.policy,
        )
        with self.assertRaises(ValueError):
            consume(Path.cwd(), {"schema_version": "fintech-project-registry-v1", "projects": []})

    def test_wrong_version_identity_policy_hash_oracle_and_time_fail(self):
        for field, value in [
            ("schema_version", "v99"),
            ("project_id", "MDP-01"),
            ("engine_version", "9.0.0"),
            ("input_sha256", "0" * 64),
            ("policy_sha256", "0" * 64),
            ("output_sha256", "0" * 64),
            ("run_id", "0" * 64),
            ("as_of", "2099-01-01T00:00:00Z"),
            ("knowledge_mode", "PUBLIC_HISTORY"),
            ("source_ids", ["private"]),
            ("data", {"value": "101"}),
        ]:
            with self.subTest(field=field):
                changed = copy.deepcopy(self.result)
                changed[field] = value
                with self.assertRaises(ValueError):
                    validate_result(changed, self.project, self.request, self.policy)

    def test_unknown_fields_and_invalid_registry_fail(self):
        with self.assertRaises(ValueError):
            validate_result({**self.result, "extra": True}, self.project, self.request, self.policy)
        with self.assertRaises(ValueError):
            consume(Path.cwd(), {"schema_version": "mdp-project-registry-v1", "projects": []})

    def test_real_process_drains_both_streams(self):
        status, output, error = bounded_run(
            [sys.executable, "-c", "import sys;print('output');print('error',file=sys.stderr)"],
            Path.cwd(),
        )
        self.assertEqual((status, output.strip(), error.strip()), (0, "output", "error"))

    def test_real_process_output_limit_and_deadline(self):
        with tempfile.TemporaryDirectory() as temporary:
            for program, options in [
                ("print('x'*10000)", {"max_output": 100}),
                ("import time;time.sleep(2)", {"timeout": 0.05}),
            ]:
                with self.subTest(program=program), self.assertRaises(ValueError):
                    bounded_run([sys.executable, "-c", program], Path(temporary), **options)


if __name__ == "__main__":
    unittest.main()
