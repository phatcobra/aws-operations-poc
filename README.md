# Autonomous AWS Operations Lab

[![CI](https://github.com/phatcobra/aws-operations-poc/actions/workflows/ci.yml/badge.svg)](https://github.com/phatcobra/aws-operations-poc/actions/workflows/ci.yml)
[![CD](https://github.com/phatcobra/aws-operations-poc/actions/workflows/cd.yml/badge.svg)](https://github.com/phatcobra/aws-operations-poc/actions/workflows/cd.yml)

**Live page:** [phatcobra.github.io/aws-operations-poc](https://phatcobra.github.io/aws-operations-poc/) · **Evidence:** [`docs/evidence/`](docs/evidence/) · **Interview notes:** [`docs/PORTFOLIO.md`](docs/PORTFOLIO.md)

## Summary

**What it is:** A small, unattended AWS workload. It calls a public API every hour, retries failures up to a fixed limit, and records every attempt. The pipeline that deploys it also tests its failure behavior against the live system. The weather data doesn't matter. Operating the workload reliably is the point.

**How releases work.** Routine changes go through offline tests and CloudFormation linting. Explicit live releases use short-lived GitHub OIDC credentials. After each deploy, CD deliberately breaks the live workload in two ways. It then checks the result in DynamoDB and CloudWatch. If the system didn't recover or stop exactly as specified, the deployment fails.

### The three scenarios

| Scenario | What is injected | Required outcome | Verified on live AWS |
|---|---|---|---|
| **normal** | nothing | success on attempt 1 → `not_needed` | ✅ |
| **transient** | attempt 1 fails | attempt 2 succeeds → `recovered` | ✅ |
| **permanent** | every attempt fails | exactly 3 attempts, then stop → `exhausted` | ✅ |

The permanent case matters as much as the recovery case. It proves that retries are bounded and the system never retries forever.

### Verify it in about two minutes

1. **Read the archived live proof.** [`docs/evidence/`](docs/evidence/) holds verbatim `live-evidence.json` output from two successful CD runs on 2026-09-17: [35247841207](https://github.com/phatcobra/aws-operations-poc/actions/runs/35247841207) (commit `35f0c05`, the last infrastructure change) and [35281741892](https://github.com/phatcobra/aws-operations-poc/actions/runs/35281741892) (current `main` as of that date, `65f0bd1`). Each file shows the DynamoDB attempt sequence for every scenario and the OIDC role that ran the proof.
2. **Read the assertions.** [`scripts/verify_live.py`](scripts/verify_live.py) defines the expected sequences in `EXPECTED` and fails the deploy on any mismatch.
3. **Run the tests offline.** No AWS account is needed; see [Run locally](#run-locally).
4. **Open the live page.** It has an interactive simulation of the three scenarios and the last published evidence snapshot. Snapshots older than two hours are shown as *unknown*, never as green.

### Skills demonstrated

| Skill | Where to look |
|---|---|
| **Automation** | EventBridge hourly schedule → Lambda with no human in the loop ([`infra/template.yaml`](infra/template.yaml)); repeatable deploys ([`scripts/deploy.sh`](scripts/deploy.sh)) |
| **Monitoring / observability** | Structured JSON logs, CloudFormation-managed CloudWatch dashboard, heartbeat-staleness alarm, per-attempt DynamoDB records |
| **CI/CD** | GitHub Actions: offline tests + `cfn-lint` on every push; Pages after passing CI, manual AWS CD on `main` via GitHub OIDC with no stored AWS keys ([`.github/workflows/`](.github/workflows/)) |
| **Bounded recovery** | `MAX_ATTEMPTS=3`, exponential backoff, deterministic fault injection ([`src/app.py`](src/app.py)) |
| **Evidence** | Post-deploy acceptance test against live AWS; machine-readable proof; sanitized public status that fails closed ([`scripts/verify_live.py`](scripts/verify_live.py), [`scripts/publish_status.py`](scripts/publish_status.py)) |
| **Security & cost** | Project-scoped IAM, application stack creates no IAM resources, 128 MB Lambda, on-demand DynamoDB, 14-day log retention ([`docs/AWS_BOUNDARY.md`](docs/AWS_BOUNDARY.md)) |

### Relevance to AI operations

This project contains no ML model. It applies operating discipline that AI-backed services need. External APIs fail, so retries are capped and every attempt is logged. Deployments are accepted only after automated checks against the live system. Status reporting fails closed instead of guessing. Cost and permissions are constrained from the start. Every claim about behavior can be checked against a recorded artifact.

---

*Engineering detail follows.*

## Deployment record

The stack `aws-operations-poc-main` was deployed to `us-east-2` and verified by the CD live proof. The most recent recorded verification is from **2026-09-17**. This README does not claim anything about the stack's state after that date.

- CloudFormation stack: `aws-operations-poc-main`
- Operator UI: CloudWatch dashboard `aws-operations-poc-operations`
- Last infrastructure change: [`35f0c052`](https://github.com/phatcobra/aws-operations-poc/commit/35f0c05287e71d28e95416c415d7d29e4fc7aede), verified by [run 35247841207](https://github.com/phatcobra/aws-operations-poc/actions/runs/35247841207)
- Latest verified run: [run 35281741892](https://github.com/phatcobra/aws-operations-poc/actions/runs/35281741892) for `65f0bd1`. The stack was unchanged ("No changes to deploy"), and the full live proof ran again.
- Live verifier result: `pass` in both runs
- Deployment identity: `aws-operations-poc-github-deploy-role/GitHubActions`

CD uploaded `live-evidence.json` and the non-secret `oidc-claims.json` as a 30-day artifact. Those artifacts have expired. The verbatim evidence JSON is archived in [`docs/evidence/`](docs/evidence/), and [`tests/test_archived_evidence.py`](tests/test_archived_evidence.py) checks it against the verifier's contract.

## End-to-end path

```text
GitHub change
→ deterministic tests
→ CloudFormation validation
→ explicit live release request
→ GitHub OIDC authentication
→ AWS deployment
→ scheduled Lambda workload
→ public API call
→ CloudWatch logs + metrics + heartbeat alarm
→ CloudWatch operator dashboard
→ DynamoDB execution evidence
→ controlled failure
→ automatic bounded recovery
→ machine-readable live proof artifact
→ sanitized, read-only public status page
```

## Architecture

```mermaid
flowchart LR
    G[GitHub main] --> CI[GitHub Actions CI]
    G -->|approved dispatch| CD[GitHub Actions CD]
    CD --> OIDC[GitHub OIDC]
    OIDC --> CFN[CloudFormation]
    CFN --> L[Lambda: aws-operations-poc-worker]
    EB[EventBridge: hourly] --> L
    L --> API[Open-Meteo public API]
    L --> DDB[(DynamoDB: aws-operations-poc-runs)]
    L --> CW[CloudWatch Logs + Lambda metrics]
    CW --> H[Heartbeat staleness alarm]
    CW --> UI[CloudWatch operator dashboard]
    H --> UI
    CD -->|live proof| L
    DDB --> CD
    CW --> CD
    CD --> A[Evidence artifact]
    A --> PS[Public-site workflow]
    CW --> PS
    PS --> GP[GitHub Pages: static status + simulation]
```

## Resources

| Service | Resource | Purpose |
|---|---|---|
| Lambda | `aws-operations-poc-worker` | Python 3.12 workload and bounded recovery loop |
| EventBridge | `aws-operations-poc-schedule` | Hourly unattended execution |
| DynamoDB | `aws-operations-poc-runs` | Durable per-attempt evidence |
| CloudWatch Logs | `/aws/lambda/aws-operations-poc-worker` | Structured JSON operational logs |
| CloudWatch Metrics | Native Lambda metrics | Invocation/duration/platform health signals |
| CloudWatch Alarm | `aws-operations-poc-heartbeat-stale` | Detects two consecutive hourly periods with no invocation |
| CloudWatch Dashboard | `aws-operations-poc-operations` | Operator UI for health, latency, recent attempts, and recovery outcomes |
| CloudFormation | `aws-operations-poc-main` | Infrastructure as code and deployment boundary |

Outside AWS:

| Service | Purpose |
|---|---|
| GitHub Actions | CI, CD (OIDC deployment + live proof), public-site publishing |
| GitHub Pages | [Static public page](https://phatcobra.github.io/aws-operations-poc/): interactive simulation, recorded attempt evidence, engineering detail |

All AWS application resources use the `aws-operations-poc-` namespace.

## Reliability behavior

The Lambda uses a strict bounded attempt loop (`MAX_ATTEMPTS=3`) with exponential backoff (0.5 s, then 1 s). The handler catches every attempt failure and always returns a recorded outcome instead of raising.

| Scenario | Expected behavior |
|---|---|
| normal | API succeeds on attempt 1; `recovery_state=not_needed` |
| transient | attempt 1 fails deterministically; attempt 2 succeeds; `recovery_state=recovered` |
| permanent | exactly 3 failed attempts; final `recovery_state=exhausted` |

Fault injection is controlled per invocation (`fault_injection` in the event payload) and defaults to off for scheduled runs. Injected faults are raised before the weather request is made, so they never touch the external API.

The EventBridge target has `MaximumRetryAttempts: 0`, so EventBridge does not add retries on top of the function's own policy. See [Known limitations](#known-limitations) for Lambda's separate asynchronous-invocation retry setting.

The heartbeat alarm watches the native Lambda `Invocations` metric. If the function receives fewer than one invocation in each of two consecutive one-hour periods, the alarm enters `ALARM`. Missing data counts as breaching. No actions are attached; the alarm state itself is the staleness signal.

## Persisted evidence

Every attempt is written to DynamoDB and emitted as structured JSON:

```json
{
  "run_id": "...",
  "timestamp": "...",
  "trigger_type": "scheduled|manual|cd-live-proof",
  "attempt_number": 1,
  "external_request_result": "...",
  "status": "success|failure",
  "recovery_state": "not_needed|retrying|recovered|exhausted",
  "latency_ms": 12.3
}
```

`run_id + timestamp` is the DynamoDB key, so all attempts for one invocation are queryable as a group. A failed evidence write is logged (`evidence_write_failed`) and does not crash the run.

## Automated live proof

`scripts/verify_live.py` is the post-deployment acceptance test. It:

1. invokes the real Lambda in normal, transient, and permanent modes;
2. queries DynamoDB with a consistent read;
3. asserts the exact persisted attempt sequence and final response for each scenario;
4. polls CloudWatch Logs until at least one structured event for each `run_id` appears (up to 45 s), and records how many were found;
5. records the AWS assumed-role identity used for the proof;
6. writes and prints `live-evidence.json`.

GitHub Actions uploads that file as a 30-day artifact. The CD workflow also saves only the non-secret GitHub OIDC claims to `oidc-claims.json`, so trust-policy failures can be diagnosed without exposing the token.

A failed assertion fails the CD workflow. A successful CD run therefore proves deployed behavior, not just that the files exist.

`scripts/invoke_demo.sh` is the manual equivalent. It runs the same three scenarios from a terminal and prints the DynamoDB records.

## Operator dashboard

The native CloudWatch dashboard `aws-operations-poc-operations` is the operator UI. CloudFormation creates and updates it; nobody maintains it by hand. It shows:

- Lambda invocations, errors, and throttles;
- average Lambda duration;
- heartbeat/schedule health through the `aws-operations-poc-heartbeat-stale` alarm;
- the 25 most recent structured execution attempts (Logs Insights);
- focused `recovered` and `exhausted` outcomes.

Durable attempt history remains in DynamoDB.

## Observability

Operational state is visible through five complementary signals:

- `aws-operations-poc-operations`, the CloudWatch operator dashboard;
- structured CloudWatch Logs for run-level events and failure context;
- native Lambda CloudWatch metrics for invocation, duration, throttling, and platform-level errors;
- `aws-operations-poc-heartbeat-stale` for schedule staleness detection;
- DynamoDB attempt records for durable success/failure/recovery history.

The handler contains failures inside the bounded loop, so application-level failures do not appear in the Lambda `Errors` metric. Their authoritative outcome is the structured log/evidence contract.

## The public page

The static page at [phatcobra.github.io/aws-operations-poc](https://phatcobra.github.io/aws-operations-poc/) explains the system to nontechnical visitors and engineers alike. Visitors choose normal, transient, or permanent failure and follow a simulated request. Controls include play/pause, step, restart, and a keyboard-operable scrubber. Presentation mode adds talking points and manual advance. Selecting a component reveals its implementation and a source link.

Simulation and real evidence are kept separate:

- The opening status describes the last published check. It never makes an unqualified live-health claim.
- The interactive story is labeled as a simulation; no control invokes AWS.
- The evidence viewer filters hourly checks from deployment tests and shows the recorded attempt sequences.
- The latest hourly result stays in the bounded 12-run sample even after a burst of deployment tests.
- The deployment summary is validated from the exact CD run's downloaded evidence artifact. A URL alone is not proof.
- Missing, invalid, future-dated, or older-than-two-hour snapshots fail closed to *unknown*. Historical evidence remains readable.

After CI passes on main, GitHub Pages publishes the simulation with a dated, sanitized snapshot from the September deployment. The archive keeps its original timestamps and always reports current health as unknown.

After a successful manual AWS release, the live publisher checks out the release commit, reads that run’s proof artifact and queries the existing Lambda log group with a read-only session. It publishes only allowlisted fields. The owner can also request a manual snapshot. Without a proof artifact, the new snapshot reports verification as unknown. The next routine publication restores the dated archive.

## CI/CD

**CI** ([`ci.yml`](.github/workflows/ci.yml)) runs on every push and pull request without AWS credentials. It runs the Node public-page tests and the offline Python unit tests. It renders the deployable CloudFormation template from the tested Lambda source and lints it with `cfn-lint`. It also parse-checks the PowerShell admin bootstrap.

**AWS access check** ([`aws-preflight.yml`](.github/workflows/aws-preflight.yml)) tests the production role on relevant main changes or manual dispatch. Its restricted session can validate the rendered template and describe the existing stack. It cannot deploy or invoke the workload. On Dec 16, [run 49873875711](https://github.com/phatcobra/aws-operations-poc/actions/runs/49873875711) stopped at AWS authorization. Check the latest [access run](https://github.com/phatcobra/aws-operations-poc/actions/workflows/aws-preflight.yml) separately from historical deployment evidence.

**CD** ([`cd.yml`](.github/workflows/cd.yml)) requires manual dispatch on `main`, confirmation of potential costs, and the `production` environment. It repeats the tests, deploys through `scripts/deploy.sh`, runs the live proof, and uploads the evidence. It authenticates with GitHub OIDC as:

```text
arn:aws:iam::660838763909:role/aws-operations-poc-github-deploy-role
```

No AWS access keys are stored in GitHub. The role ARN is configuration, not a credential.

**Public site** ([`public-site.yml`](.github/workflows/public-site.yml)) runs after a successful CD run and publishes `site/` to GitHub Pages.

The observed OIDC claims for the verified deployment include:

```text
iss = https://token.actions.githubusercontent.com
aud = sts.amazonaws.com
sub = repo:phatcobra@69565195/aws-operations-poc@1372530555:environment:production
ref = refs/heads/main
```

The September deployment used that exact subject. See [`docs/AWS_BOUNDARY.md`](docs/AWS_BOUNDARY.md) for the trust policy and IAM boundary.

## Security model

- The application stack creates no IAM resources.
- Lambda uses a pre-provisioned runtime role.
- CloudFormation uses a pre-provisioned service role.
- GitHub uses short-lived OIDC credentials, not long-lived AWS keys.
- The GitHub deployment role is scoped to this project's stack and the exact resources the live proof uses.
- The CloudFormation role has project-scoped authority for the heartbeat alarm and operator dashboard.
- The `production` GitHub environment is restricted to `main`.
- The public weather API requires no secret or API key.
- The IAM roles and OIDC trust are created once by [`scripts/bootstrap_admin.ps1`](scripts/bootstrap_admin.ps1), run by a human admin, and are not managed by the application stack.

## Cost controls

- Lambda: 128 MB, hourly schedule, 20-second timeout ceiling.
- DynamoDB: `PAY_PER_REQUEST`.
- CloudWatch Logs: 14-day retention.
- Heartbeat uses the native Lambda invocation metric, so it does not create a custom metric.
- Dashboard widgets reuse native metrics and existing logs; no always-on UI compute is introduced.
- The public page is static GitHub Pages output.
- No NAT gateway, VPC, S3 deployment bucket, or always-on application compute.

## Known limitations

These are deliberate scope choices for a small POC, listed so a reviewer doesn't have to find them:

- **Lambda async retries are not explicitly configured.** EventBridge invokes Lambda asynchronously. The template sets EventBridge target retries to 0 but does not set `MaximumRetryAttempts` on the function's own asynchronous-invocation config. Lambda's default retries would therefore apply if the function itself errored, for example on a timeout. Handled failures can't trigger this, because the handler always returns. The loop's expected worst case is about 10.5 s (three requests with a 3 s socket timeout, plus 1.5 s of backoff), well inside the 20 s function timeout. The socket timeout applies to each network operation, though, not to the whole request, so this budget is not a hard guarantee.
- **The heartbeat counts all invocations.** Manual and CD live-proof invocations also count toward `Invocations`, so the alarm detects a stopped schedule only when no other invocations are happening.
- **The alarm has no actions.** It changes state on the dashboard but does not page anyone or trigger a repair.
- **Fixed environment.** Account, region, and role ARNs are hard-coded for this single deployment instead of parameterized for reuse.
- **Inline Lambda packaging.** The function is inlined into the template (`ZipFile`, 4096-character limit; currently about 3,970 characters). This keeps the tested file identical to the deployed one, but it caps how much the handler can grow without moving to S3 packaging.

## Run locally

Requires Python 3.12 and Node 22+. No AWS credentials are needed.

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt

python3 -m unittest discover -s tests -v   # handler, verifier, publisher, archived evidence
node --test tests/site.test.mjs            # public page model + DOM checks
python3 scripts/render_template.py         # inline src/app.py, enforce 4096-char limit
cfn-lint infra/template.rendered.yaml
```

The following need AWS credentials with the project roles described in [`docs/AWS_BOUNDARY.md`](docs/AWS_BOUNDARY.md):

```bash
bash scripts/deploy.sh                                   # tests, render, validate, create/update stack
python3 scripts/verify_live.py --output live-evidence.json
bash scripts/invoke_demo.sh                              # manual three-scenario demo
```

## Repository layout

```text
src/app.py               Lambda workload (inlined into the template at render time)
infra/template.yaml      CloudFormation: Lambda, schedule, table, logs, alarm, dashboard
tests/                   deterministic offline tests (Python unittest + node:test)
.github/workflows/       CI, CD + live proof, public-site publishing
scripts/
  render_template.py     inline src/app.py into the template
  deploy.sh              create/update the stack
  verify_live.py         post-deploy live acceptance proof
  invoke_demo.sh         manual three-scenario demo
  publish_status.py      sanitized public status snapshot
  bootstrap_admin.ps1    one-time human-admin IAM/OIDC bootstrap
site/                    static public page and its status contract
docs/
  PORTFOLIO.md           interview-oriented explanation and resume wording
  AWS_BOUNDARY.md        IAM, OIDC trust, and blast-radius boundary
  evidence/              archived live-proof JSON from successful CD runs
```
