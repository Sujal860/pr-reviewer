# Learning guide

This is the finished project. Read it in this order.

| Step | Files |
|---|---|
| Plug-in workflow | `.github/workflows/review.yml`, `examples/pr-review.yml` |
| 1. Read the diff | `reviewer/diff.py` |
| 2. Build the sandbox | `reviewer/prepare.py` |
| 3. Find suspects | `reviewer/llm.py`, `reviewer/analyze.py` |
| 4. Write and repair tests | `reviewer/testgen.py` |
| 5. The proof | `reviewer/runner.py`, `reviewer/languages.py` |
| Run steps 3 to 5 | `reviewer/review.py` |
| 6. Post | `reviewer/post.py` |
| Measure and check | `eval/`, `tests/` |

## Ideas to understand

**Reusable workflow.** `on: workflow_call` lets another repository run this workflow. The `github` context still describes *their* repository, while `job.workflow_repository` and `job.workflow_sha` point to *this* one, so the job checks out both: theirs into `target`, ours into `tool`.

**Diff.** `merge-base` is where the branch split off. Only modified files count, because a new file has no old behaviour.

**Sandbox.** Dependencies are installed while there is network access, using the base commit only and without the API key. Tests then run with no network.

**Suspects.** Asking for up to three, with a checklist of bug types, finds more than asking for one. Proof keeps the extra guesses from becoming noise.

**Repair.** If a test fails on the old code, the test is wrong, so the model gets one retry. A test that passes on the new code is never rewritten, because that would be pushing for a failure.

**Language adapter.** Each language only says how to run a test and how to read pass and fail. A compile error is never counted as a bug.

**Two jobs.** The job with the API key cannot comment. The job that can comment has no key and runs no PR code.

## Questions to check yourself

1. Why must the test pass on the old code?
2. Why are dependencies read from the base commit and not the PR?
3. Why is a compile error on the new code not reported?
4. What would go wrong if the reviewer code came from the PR?
