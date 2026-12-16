# Portfolio explanation

## 30-second version

I built an AWS system that checks the weather every hour without me. If a request fails, it retries within a three-attempt limit and records what happened. The public website lets someone explore those outcomes safely, then inspect real recorded results and the code. Behind it are Lambda, EventBridge, DynamoDB, CloudWatch, CloudFormation, and an OIDC-authenticated GitHub Actions pipeline that verifies all three scenarios against the deployed system.

## Verified deployment

Production proof comes from successful GitHub Actions CD runs on 2026-09-17:

- last infrastructure change, commit `35f0c05287e71d28e95416c415d7d29e4fc7aede`: https://github.com/phatcobra/aws-operations-poc/actions/runs/35247841207
- latest verified run, commit `65f0bd1` (stack unchanged; full live proof re-run): https://github.com/phatcobra/aws-operations-poc/actions/runs/35281741892
- result: `pass` in both
- deployment identity: `aws-operations-poc-github-deploy-role/GitHubActions`
- dashboard: `aws-operations-poc-operations`
- verbatim evidence JSON: [`docs/evidence/`](evidence/) (the 30-day Actions artifacts have expired)

The live proof verified:

```text
normal    → attempt 1 success → not_needed
transient → attempt 1 failure → attempt 2 success → recovered
permanent → attempts 1-3 failure → exhausted → STOP
```

## What an interviewer can verify

- Infrastructure is defined in CloudFormation.
- CI runs deterministic offline tests and `cfn-lint`.
- AWS authentication is GitHub OIDC, not stored AWS access keys.
- The runtime is scheduled and unattended.
- CloudWatch provides a native operator dashboard rather than relying only on logs.
- Heartbeat staleness is monitored with a native Lambda metric alarm.
- Failures are intentional and deterministic.
- Retry count is strictly bounded.
- Every attempt is durable evidence, not just console output.
- CD performs a live acceptance test after deployment.
- Cost and IAM scope are deliberately constrained.

## Failure demonstration

Normal:

```text
attempt 1 → success → not_needed
```

Transient:

```text
attempt 1 → failure → retrying
attempt 2 → success → recovered
```

Permanent:

```text
attempt 1 → failure → retrying
attempt 2 → failure → retrying
attempt 3 → failure → exhausted
STOP
```

The permanent scenario is as important as the successful recovery: it proves the system does not retry forever.

## Operator experience

The CloudWatch dashboard `aws-operations-poc-operations` is the operational UI for the project. It shows Lambda health, duration, heartbeat/schedule health, recent structured execution attempts, and focused recovery outcomes. Because it is defined in CloudFormation, the UI is reproducible and deployed through the same CI/CD path as the workload.

The `site/` experience uses progressive disclosure: a plain-language introduction, a controllable three-scenario simulation, selectable real attempt records, and engineering disclosures with source links. Presentation mode adds talking points and manual stepping. Simulation, historic deployment tests, ordinary hourly runs, and snapshot freshness are explicitly distinguished. There are no raw logs or mutation controls.

The public-site workflow publishes a sanitized log snapshot after successful CD/live proof, with owner-started refresh available. Proof is read from the exact deployment artifact, not inferred from a URL. The browser marks old or missing snapshots unknown rather than retaining a misleading green state.

## Skills demonstrated

AWS Lambda, EventBridge, DynamoDB, CloudWatch Dashboards, CloudWatch Logs and Metrics, CloudFormation, IAM/OIDC, Python, Git/GitHub, GitHub Actions CI/CD, structured logging, deterministic testing, failure injection, bounded retry/backoff, operational evidence, cost control, and least-privilege design.

## Resume bullet

Built and deployed an AWS operations lab using Python, Lambda, EventBridge, DynamoDB, CloudWatch, CloudFormation, and GitHub Actions; implemented OIDC-based CI/CD, a CloudFormation-managed operator dashboard, deterministic failure injection, bounded automatic recovery, structured observability, and automated live post-deployment evidence verification.

## Shorter resume bullet

Built an event-driven AWS workload with GitHub OIDC CI/CD, CloudFormation, CloudWatch monitoring/dashboarding, deterministic failure injection, bounded recovery, and auditable runtime evidence.

## AI-operations framing (for AI / AI-ops roles)

Built and ran an unattended AWS workload with bounded automatic recovery, a post-deploy acceptance test run against live AWS, and status reporting that fails closed. Every outcome is backed by a machine-readable evidence trail. These operating practices carry over directly to running AI/LLM-backed services.

## Interview talking points

**Why weather data?**  The domain is intentionally simple and public. The project is about operating a reliable AWS workload, not building a complex data product.

**Why DynamoDB evidence if CloudWatch already logs?**  Logs are operational telemetry; DynamoDB provides a durable queryable attempt history grouped by `run_id`. The two evidence paths make recovery behavior independently inspectable.

**Why no platform retry on EventBridge?**  The Lambda owns a single bounded retry policy. Disabling EventBridge target retries prevents EventBridge from multiplying it. The honest caveat: Lambda's own async-invocation retries are left at their default. They can apply only if the function itself errors (for example, a timeout), because the handler catches every attempt failure and returns. The README's "Known limitations" section covers this; the next step would be setting `MaximumRetryAttempts: 0` on the function's event-invoke config.

**How is deployment authenticated?**  GitHub requests a short-lived OIDC token and assumes one AWS role scoped to this repository/environment. No static AWS access key is stored in GitHub.

**How do you prove it works?**  The CD pipeline invokes the deployed function in three modes and asserts the exact DynamoDB sequence. It confirms that CloudWatch events for each run arrived, then uploads a JSON evidence artifact tied to the commit SHA. Copies of that evidence are archived in `docs/evidence/` and checked by a unit test.

**Why have both a CloudWatch dashboard and a public page?** They serve different audiences. CloudWatch is the operator interface inside AWS. The public experience explains the system interactively, lets visitors inspect sanitized evidence, and reveals technical depth as requested. Its interactions stay in the browser; it adds no second AWS workload.

**How is cost controlled?**  The workload runs hourly at 128 MB, and DynamoDB is on-demand. Logs expire after 14 days, and the dashboard reuses existing CloudWatch telemetry. The public page is static, and the design avoids always-on application compute and network infrastructure.

**How does this relate to AI operations?**  There is no model in this project, and I wouldn't claim otherwise. The relevant part is the operating discipline that AI-backed services need. External calls fail, so retries are bounded and every attempt is recorded. Deployments are accepted only after automated checks against the live system. Status reporting fails closed rather than showing a stale green. Cost and permissions are constrained by design.
