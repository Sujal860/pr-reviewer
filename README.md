# PR Reviewer

A GitHub Action that reviews pull requests and reports a bug only when it can show
a test that passes before the change and fails after it.

## Add it to any repository

1. Copy [`examples/pr-review.yml`](examples/pr-review.yml) to `.github/workflows/pr-review.yml` on the default branch.
2. Add the secret `GEMINI_API_KEY` (Settings > Secrets and variables > Actions).
3. Open a pull request that edits a source file.

No other files are copied. Optional settings, under the `uses:` line:

```yaml
    with:
      model: gemini-3.8-flash
      max-bugs: 3
```

## How it works

```mermaid
flowchart LR
  A[PR] --> B[Diff] --> C[Gemini: up to 3 suspects] --> D[Write a test]
  D --> E{Base passes?}
  E -- no --> F[Repair once] --> E
  E -- yes --> G{Head fails?}
  G -- yes --> H[Comment]
  G -- no --> I[Stay quiet]
```

## Languages

| Language | Dependencies installed in the sandbox |
|---|---|
| Python | root `requirements.txt` |
| JavaScript, TypeScript | `package.json` with `package-lock.json` |
| Java, Go | standard library only |
| C, C++ | standard library only; address and undefined-behaviour sanitizers on |

## Security

- Uses `pull_request`, never `pull_request_target`. Fork pull requests are skipped.
- Reviewer code comes from this repository, not from the pull request.
- Tests run in Docker with no network, no secrets and resource limits.
- Dependencies are read from the base commit only.
- The job that can comment has no API key and runs no PR code.

## Limitations

- Only modified files are reviewed. New and renamed files have no old behaviour.
- No Maven, Gradle or third-party Go modules. C/C++ that needs several source files linked will not build.
- TypeScript imports without the `.ts` extension, and JSX, do not run.
- A behaviour change may be intended.
- The caller workflow file is part of the reviewed repository, so use it where you trust who can push branches.
- Code under test shares a process with the test, so hostile code could fake a result.
- On the Gemini free tier, do not send code you need to keep private.

## Evaluation

Run the `Evaluate` workflow and fill in your numbers.

| Bugs caught | False alarms | Tokens | Avg time per case |
|---|---|---|---|
| _ | _ | _ | _ |
