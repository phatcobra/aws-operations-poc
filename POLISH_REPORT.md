# Polish report — `polish-resume-ready`

Goal: make this repo resume-ready as the lead project for AI-operations and cloud-operations applications. No system behavior or verified deployment evidence was changed, and no claims, metrics, or results were invented.

## 1. Audit

**Scope:** every tracked file was read (README, `docs/`, `src/app.py`, `infra/template.yaml`, all scripts, all three workflows, `site/`, all tests). Docs were checked claim by claim against the code. Live GitHub state was checked with `gh`: workflow runs, the cited run and its artifacts and logs, the Pages config, and the live `status.json`. AWS state could **not** be checked, because no AWS session was available locally.

### Test results — before changes

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests -v` (system Python, no deps) | **3 errors**: `ModuleNotFoundError: boto3`. This is an environment issue, not a code defect. |
| Same, after `pip install -r requirements-dev.txt cfn-lint` in a venv | **33/33 pass** |
| `node --test tests/site.test.mjs` (Node 24) | **17/17 pass** |
| `python3 scripts/render_template.py` | OK, 3969/4096 chars |
| `cfn-lint infra/template.rendered.yaml` | clean (exit 0) |
| GitHub Actions on `main` | last 15 runs (CI, CD, Public site) all `success` |

### Findings

| # | Finding | Severity |
|---|---|---|
| A1 | The README said the proof artifact "contains `live-evidence.json`…", but the artifacts of both proof runs have **expired** (30-day retention; runs from 2026-09-17). A reviewer clicking through finds nothing to download. Run logs still held the JSON, but GitHub's log retention was about to lapse too. | High |
| A2 | Present-tense "is deployed and verified" could not be verified today. The latest recorded verification is 2026-09-17. | Medium |
| A3 | The README cited only run 35247841207 (commit `35f0c05`). A later successful CD run, 35281741892 for current `main` (`65f0bd1`), also passed the full live proof. `git log` confirms `35f0c05` is the last infra/src change. | Low (omission) |
| A4 | Docs claimed that EventBridge `MaximumRetryAttempts: 0` "makes the maximum number of attempts deterministic". Lambda's own async-invocation retries are **not** configured in the template (no `EventInvokeConfig`). The public site already states this caveat; the README and PORTFOLIO did not. | Medium (overstated claim) |
| A5 | The README said the evidence includes "matching CloudWatch log-event counts". `verify_live.py` actually requires ≥1 event and records however many it found (normal = 1 in one run, 2 in the other). | Low (overstated claim) |
| A6 | The live GitHub Pages URL appeared nowhere in the README. The reviewer's most clickable artifact was hidden. | Medium |
| A7 | "Run locally" omitted the Node tests, didn't say `cfn-lint` isn't in `requirements-dev.txt`, and didn't say the Python tests need `boto3`. Following it literally fails `cfn-lint`. | Medium |
| A8 | GitHub Pages was listed in the "AWS resources" table under the name "Built to recover", with no URL. | Low |
| A9 | The `scripts/invoke_demo.sh` header said the deploy identity "intentionally does NOT have" invoke/query rights and pointed to `AWS_BOUNDARY.md`. That doc (and `bootstrap_admin.ps1`) shows the GitHub CD role *does* have exactly those grants. | Low (stale comment) |
| A10 | The architecture diagram omitted the public-site workflow, and CD was drawn as downstream of CI (they are independent workflows). | Low |
| A11 | The README didn't mention the CI PowerShell parse-check, the `bootstrap_admin.ps1` role, or `invoke_demo.sh`. | Low |
| A12 | The top of the README led with a long deployment-ID block. What the project is, what it proves, how to verify it, and the skills it shows weren't scannable in 30 s. | Polish |

No dead files were found. Every tracked file is referenced by a workflow, a test, or the docs. `infra/template.rendered.yaml` is correctly gitignored.

## 2. Fixes

| Finding | Fix |
|---|---|
| A1 | Added `docs/evidence/` with **verbatim** `live-evidence.json` copies extracted from the logs of runs 35247841207 and 35281741892 (log prefixes stripped, content otherwise unchanged), plus a provenance README. Added `tests/test_archived_evidence.py`, which checks every archived file against `verify_live.EXPECTED`, so CI guards the archive. Docs now say that the artifacts expired and point to the archive. |
| A2 | README and `AWS_BOUNDARY.md` now say the stack "was deployed… most recent recorded verification 2026-09-17" and explicitly make no claim about its state after that date. |
| A3 | Added run 35281741892 / `65f0bd1` as the latest verified run, noting that the stack was unchanged ("No changes to deploy", confirmed from the run log). The original `35f0c05` record is unchanged. |
| A4 | Reworded the reliability section and the PORTFOLIO talking point. Added a **Known limitations** section stating the gap and the fix (`MaximumRetryAttempts: 0` on the function's event-invoke config). The template was **not** changed (see §5). |
| A5 | The "Automated live proof" steps now say "polls until at least one event… records how many were found". The evidence README says the same. |
| A6 | The live page is linked on line 6 of the README, in "Verify it", in the resources table, and in the public-page section. |
| A7 | Rewrote "Run locally" with a venv, `pip install -r requirements-dev.txt cfn-lint`, the Node test, and a separate block for commands that need AWS credentials. |
| A8 | Split the resources table into AWS resources and "Outside AWS" (GitHub Actions, GitHub Pages with URL). |
| A9 | Corrected the comment in `invoke_demo.sh` (comment-only; script logic untouched). |
| A10 | The Mermaid diagram now shows CI and CD as separate workflows triggered by `main`, plus the evidence artifact → public-site workflow → GitHub Pages path. |
| A11 | The CI/CD section now covers all three workflows and the PowerShell parse-check. The security model names the bootstrap script, and the repo layout lists every script with a one-line purpose. |

## 3. Polish (resume audience)

The README top now answers, within one screen:

- **What it is / what it proves:** two short paragraphs.
- **The three scenarios:** a table showing what is injected, the required outcome, and that it was verified live.
- **Verify it in ~2 minutes:** four steps (archived evidence, assertions, offline tests, live page).
- **Skills demonstrated:** automation, monitoring/observability, CI/CD, bounded recovery, evidence, and security/cost, each linked to the file that shows it.
- **Relevance to AI operations:** an honest framing. It states that there is **no ML model**, then names the transferable practices (bounded retries around unreliable external APIs, live acceptance gating, fail-closed status, cost/IAM limits, audit trail).

Everything below a horizontal rule is the original engineering detail, corrected and reorganized. It adds a **Known limitations** section, written for reviewers who prefer candor to discovering gaps themselves.

`docs/PORTFOLIO.md`: updated proof links, corrected the EventBridge talking point, added an "AI-operations framing" resume blurb and an AI-ops interview question. The existing resume bullets were kept as they were (they were accurate).

## 4. Test results — after changes

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests` (venv with dev deps) | **35/35 pass** (33 original + 2 new archived-evidence tests) |
| `node --test tests/site.test.mjs` | **17/17 pass** |
| `python3 scripts/render_template.py` | OK, 3969/4096 chars (unchanged — `src/app.py` untouched) |
| `cfn-lint infra/template.rendered.yaml` | clean |
| `bash -n scripts/invoke_demo.sh` | OK |
| README/docs relative links | all resolve |

## 5. Deliberately left alone

- **System behavior:** `src/app.py`, `infra/template.yaml`, `deploy.sh`, `verify_live.py`, `publish_status.py`, the workflows, and `site/` are unchanged. Setting Lambda async `MaximumRetryAttempts: 0` would close gap A4, but it is a deployed-behavior change that needs a CD run and new evidence, so it is documented instead.
- **Verified evidence:** the `35f0c05` / run 35247841207 record is unchanged. The archive copies logged output verbatim.
- **Hard-coded account ID / role ARNs:** already public in the repo and needed by the workflows. Parameterizing them is listed as a known limitation, not changed.
- **No LICENSE added:** choosing a license is the owner's decision. Consider adding one (for example MIT) so reviewers know reuse terms.
- **GitHub repo settings:** not changed, because that is outward-facing. Suggestions: set the repo *Website* to `https://phatcobra.github.io/aws-operations-poc/` and add topics (`aws`, `lambda`, `cloudformation`, `github-actions`, `oidc`, `observability`, `sre`, `reliability`).
- **Public page staleness:** the live `status.json` dates from 2026-09-17, so the page correctly shows *unknown*. Refreshing it needs a CD run on `main` (or a manual dispatch of "Public site" with AWS access). That is the owner's call, because it touches production. A fresh CD run would also renew the 30-day artifact and add new evidence worth archiving.
- **`POLISH_PROMPT.md`:** an untracked working file. It was not committed.
- **Rendered template:** generated for testing, deleted afterwards, and not committed (gitignored).
