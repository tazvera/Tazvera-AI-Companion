# AI Agent QA and Security Reports

This repository now has a dedicated GitHub Actions workflow:
`.github/workflows/ai-agent-reports.yml`.

## When it runs

- Every pull request targeting `main`
- Every push to `main`
- Manually through **Actions → Tazvera AI Agent Reports → Run workflow**

## Where reports appear

Open the repository's **Actions** tab and select the **Tazvera AI Agent Reports** run.

- The run summary contains separate **QA Agent Report** and **Security Agent Report** sections.
- The `tazvera-ai-qa-report` artifact contains the full pytest log and JUnit XML.
- The `tazvera-ai-security-report` artifact contains Bandit and pip-audit JSON output.
- Artifacts are retained for 14 days.

## What the checks do

### QA Agent
Runs the repository's full pytest suite and creates a machine-readable JUnit report. The pipeline uses `pipefail` so a failing pytest command cannot be hidden by `tee`.

### Security Agent
Runs Bandit against Python source (excluding tests and generated/virtual-environment directories) and audits the pinned project dependency inputs in `requirements-dev.txt`. A failed scan fails the Security Agent job; report upload still runs so diagnostic output can be retained.

## Scope and limitations

These are automated QA and security scanner jobs. They are not autonomous LLM agents and do not assign work to Claude, Sarvam, Gemini, Grok, or Codex. No external AI API keys are required or used.

This workflow does not currently send Slack messages, persist reports in the application database, or display them in the web dashboard. GitHub Actions is the report location for this first implementation.

The workflow has read-only repository permissions. It does not merge pull requests, push to `main`, deploy, or access wallet/chain systems. A green scan is not a complete security audit and must not be represented as one.
