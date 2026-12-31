"""Exercise the deployment boundary without credentials or a live stack."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github/workflows"


class WorkflowTests(unittest.TestCase):
    def test_pushes_cannot_trigger_live_cd(self):
        cd = yaml.load((WORKFLOWS / "cd.yml").read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(list(cd["on"]), ["workflow_dispatch"])
        self.assertEqual(cd["on"]["workflow_dispatch"]["inputs"]["confirm"]["default"], "false")
        self.assertIn("inputs.confirm", cd["jobs"]["test"]["if"])
        self.assertEqual(cd["jobs"]["deploy-and-prove"]["needs"], "test")
        self.assertNotIn("id-token", cd["permissions"])

    def test_access_check_can_only_validate_and_describe(self):
        job = yaml.safe_load((WORKFLOWS / "aws-preflight.yml").read_text())["jobs"]["preflight"]
        self.assertEqual(job["environment"], "production")
        config, = [s["with"] for s in job["steps"] if "configure-aws-credentials@" in s.get("uses", "")]
        statements = json.loads(config["inline-session-policy"])["Statement"]
        self.assertEqual(len(statements), 2)
        self.assertEqual({s["Action"] for s in statements},
                         {"cloudformation:ValidateTemplate", "cloudformation:DescribeStacks"})
        self.assertTrue(statements[1]["Resource"].endswith(":stack/aws-operations-poc-main/*"))

    def test_archived_site_never_claims_live_health(self):
        snapshot = json.loads((ROOT / "site/status.json").read_text())
        self.assertEqual(snapshot["status"], "unknown")
        self.assertEqual(snapshot["heartbeat"]["state"], "unknown")
        self.assertEqual(snapshot["proof"]["state"], "verified")
        self.assertTrue(snapshot["proof"]["url"].endswith("/35281741892"))
        self.assertNotIn("arn:aws:", json.dumps(snapshot))


@unittest.skipUnless(shutil.which("bash") and os.name == "posix", "Requires bash")
class DeployTests(unittest.TestCase):
    def simulate(self, status, code):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            for name, body in {
                "python3": "exit 0",
                "aws": """echo "$2" >> calls
if [ "$2" = describe-stacks ] && ! grep -q -- "-stack$" calls; then
  echo "$STATE"
  exit "$CODE"
fi
exit 0""",
            }.items():
                stub = work / name
                stub.write_text("#!/bin/sh\n" + body + "\n")
                stub.chmod(0o700)
            result = subprocess.run(
                [shutil.which("bash"), str(ROOT / "scripts/deploy.sh")],
                cwd=work, capture_output=True, text=True,
                env={"PATH": d + os.pathsep + os.defpath, "STATE": status, "CODE": str(code)},
            )
            return result.returncode, (work / "calls").read_text().splitlines()

    def test_deny_or_uncertain_state_never_mutates_stack(self):
        for state, code in [("AccessDenied", 254), ("timeout", 255),
                            ("ROLLBACK_COMPLETE", 0), ("UPDATE_IN_PROGRESS", 0)]:
            with self.subTest(state=state):
                rc, calls = self.simulate(state, code)
                self.assertNotEqual(rc, 0)
                self.assertEqual(calls, ["validate-template", "describe-stacks"])

    def test_create_requires_exact_missing_stack(self):
        rc, calls = self.simulate("(ValidationError) Stack with id aws-operations-poc-main does not exist", 254)
        self.assertEqual(rc, 0)
        self.assertEqual(calls[2], "create-stack")

    def test_existing_stack_is_updated(self):
        rc, calls = self.simulate("UPDATE_COMPLETE", 0)
        self.assertEqual(rc, 0)
        self.assertEqual(calls[2], "update-stack")
