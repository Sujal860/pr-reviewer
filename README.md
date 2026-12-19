# PR Reviewer

A GitHub Action that reviews Python pull requests and reports a bug only when it
can show a test that passes before the change and fails after it.

## How it works

```mermaid
flowchart LR
  A[PR opened or updated] --> B[Collect diff]
  B --> C[Gemini: likely bug?]
  C --> D[Gemini: write test]
  D --> E{Passes on base,<br>fails on head?}
  E -- yes --> F[Comment with the test]
  E -- no --> G[Stay quiet]
```

## Setup

1. Copy `.github/`, `reviewer/`, `sandbox/`, `eval/` and `requirements.txt` into your repository's default branch.
2. Add the secret `GEMINI_API_KEY` (Settings > Secrets and variables > Actions).
3. Optional: add the variable `GEMINI_MODEL` (default `gemini-3.8-flash`).

## Security

- The `pull_request` trigger is used, never `pull_request_target`. Fork PRs are skipped.
- Reviewer code is checked out from the base commit.
- Generated tests run in Docker with no network, no secrets, a read-only filesystem and resource limits.
- The job that can comment has no API key and runs no PR code.
- Model output is escaped before it is posted.

## Limitations

- Only modified Python files; large files are skipped.
- Code under test can use only the standard library (add packages to `sandbox/Dockerfile`).
- A behaviour change may be intended.
- The workflow file itself comes from the PR, so this is meant for repositories where you trust who can push branches.
- Code under test runs in the same process as the test, so hostile code could fake a result.
- On the Gemini free tier, do not send code you need to keep private.

## Evaluation

Fill in after running the `Evaluate` workflow.

| Bugs caught | False alarms | Tokens | Avg time per case |
|---|---|---|---|
| _/20 | _/6 | _ | _ s |
