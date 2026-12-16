"""Check archived live-proof evidence against the verifier's own contract.

docs/evidence/ holds verbatim copies of the live-evidence.json printed by
scripts/verify_live.py in successful CD runs (GitHub Actions artifacts expire
after 30 days). This test makes sure every archived file still matches the
exact attempt sequence the verifier asserts, so the archive cannot drift from
the contract it claims to evidence.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import verify_live  # noqa: E402

EVIDENCE_DIR = ROOT / "docs" / "evidence"


class ArchivedEvidenceTests(unittest.TestCase):
    def test_archive_is_not_empty(self):
        self.assertTrue(list(EVIDENCE_DIR.glob("live-evidence-*.json")))

    def test_each_archived_run_matches_verifier_contract(self):
        for path in sorted(EVIDENCE_DIR.glob("live-evidence-*.json")):
            with self.subTest(file=path.name):
                proof = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(proof["result"], "pass")
                self.assertEqual(set(proof["scenarios"]), set(verify_live.EXPECTED))
                for label, scenario in proof["scenarios"].items():
                    actual = [
                        (a["attempt_number"], a["status"], a["recovery_state"])
                        for a in scenario["persisted_attempts"]
                    ]
                    self.assertEqual(actual, verify_live.EXPECTED[label], label)
                    self.assertEqual(scenario["final_attempt"], actual[-1][0])
                    self.assertEqual(scenario["recovery_state"], actual[-1][2])
                    self.assertGreaterEqual(scenario["cloudwatch_log_events"], 1)


if __name__ == "__main__":
    unittest.main()
