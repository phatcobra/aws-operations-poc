# Archived live-proof evidence

Each file here is a verbatim copy of the `live-evidence.json` document that
[`scripts/verify_live.py`](../../scripts/verify_live.py) printed in the
"Verify live failure, recovery, persistence, and logs" step of a successful
CD run. Nothing was edited or re-generated.

| File | CD run | Commit | Verified at (UTC) |
|---|---|---|---|
| [`live-evidence-run-35247841207-35f0c05.json`](live-evidence-run-35247841207-35f0c05.json) | [35247841207](https://github.com/phatcobra/aws-operations-poc/actions/runs/35247841207) | [`35f0c05`](https://github.com/phatcobra/aws-operations-poc/commit/35f0c05287e71d28e95416c415d7d29e4fc7aede) | 2026-09-17 16:39 |
| [`live-evidence-run-35281741892-65f0bd1.json`](live-evidence-run-35281741892-65f0bd1.json) | [35281741892](https://github.com/phatcobra/aws-operations-poc/actions/runs/35281741892) | [`65f0bd1`](https://github.com/phatcobra/aws-operations-poc/commit/65f0bd16ef85b9ce5f02987fcf0ee229dc6bc04b) | 2026-09-17 22:23 |

Commit `35f0c05` is the last change to the deployed infrastructure. The
`65f0bd1` run reported "No changes to deploy" for the stack and then re-ran
the full live proof against the already-deployed system.

## Why this archive exists

CD uploads the same file as a GitHub Actions artifact, but artifacts are kept
for only 30 days and these have expired. GitHub also deletes workflow-run logs
after its retention period. Copying the evidence into the repository keeps the
proof inspectable after both expire.

## What each file shows

- `deployment_identity`: the role assumed through GitHub OIDC (no stored keys).
- For each scenario (`normal`, `transient`, `permanent`): the Lambda's final
  response, the full DynamoDB attempt history read with a consistent read, and
  `cloudwatch_log_events`, the number of structured log events containing that
  `run_id` found when the verifier stopped polling. The verifier requires at
  least one; it does not assert an exact count.
- `result: "pass"`: every assertion in `verify_live.py` held.

`tests/test_archived_evidence.py` checks every file here against the
verifier's `EXPECTED` attempt sequences, so it runs in CI.
