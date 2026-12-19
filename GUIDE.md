# Learning guide

This is the finished project. The blocks below are the order to read it in, and each one says which files it covers.

| Block | Files |
|---|---|
| 1. Hello comment | the first version of `.github/workflows/pr-review.yml` |
| 2. Read the diff | `reviewer/diff.py` |
| 3. Ask Gemini | `reviewer/llm.py`, `reviewer/analyze.py`, `requirements.txt` |
| 4. Generate the test | `reviewer/testgen.py` |
| 5. The proof | `reviewer/runner.py`, `sandbox/Dockerfile` |
| 6. Post it | `reviewer/post.py`, the `comment` job in the workflow |
| 7. Evaluate | `eval/cases.py`, `eval/evaluate.py`, `.github/workflows/evaluate.yml` |
| 8. Present it | `README.md`, `DEMO.md` |

Testing tip: the reviewer runs its code from the PR's base branch, so the code must be on `main` before you open a test PR. Keep a `shop.py` on main to experiment with:

```python
def is_adult(age):
    return age >= 18
```

In a test PR, change `>=` to `>`.

Setup once: add the repository secret `GEMINI_API_KEY`.

---

## Block 1: hello comment
**Idea:** prove that a PR event can start a job and the job can write back.
**Alternatives:** `actions/github-script`, a GitHub App (needs a server).
**Test:** open a PR; a "hello" comment appears.
**Questions:** Why not `pull_request_target`? What does `synchronize` mean?

## Block 2: read the diff (`reviewer/diff.py`)
**Idea:** the model needs the change and the code around it.
- The workflow checks out the **base** commit with full history. The head commit is only read as data.
- `merge-base` is where your branch split off, so later commits on main don't show up as your changes.
- Only modified, non-test `.py` files count: a new file has no old behaviour.
- `git show` reads from git's database, so a symlink cannot expose runner files.
- The review job only has read permission.

**Alternatives:** GitHub's "list PR files" API (patches can be missing for large files).
**Test:** the Actions log lists `shop.py`.
**Questions:** Why merge-base and not the base tip? Why cap the size?

## Block 3: ask Gemini (`llm.py`, `analyze.py`, `requirements.txt`)
**Setup:** create a key in Google AI Studio and add it as the repository secret `GEMINI_API_KEY`.
**Idea:** a JSON schema makes the answer something code can read, not free text.
- `<untrusted>` tags and the system instruction reduce prompt injection. They do not remove it; the real protection is that the model can't run anything with privileges.
- The returned file name is checked against the files we sent.
- 429, 500 and 503 are retried with growing waits.

**Alternatives:** raw REST calls (no dependencies, more code).
**Test:** the log shows JSON with `has_bug: true`. A 404 means the model name is wrong: set the `GEMINI_MODEL` variable.
**Questions:** What does the schema guarantee, and what does it not? Why is valid JSON still untrusted?

## Block 4: generate the test (`testgen.py`)
**Idea:** turn an opinion into something that can be checked.
- `ast.parse` checks syntax **without running** the code.
- The test asserts the old behaviour, so it should pass before and fail after.

**Alternatives:** one call for analysis and test (saves quota, harder to debug); property tests with Hypothesis.
**Test:** the log shows a test file.
**Questions:** Why not execute the test here? Why forbid copying the function into the test?

## Block 5: the proof (`runner.py`, `sandbox/Dockerfile`)
**Idea:** the model can be wrong; running the test is the evidence.
- `git archive` exports the base and head files into two folders.
- Docker flags: no network, read-only, no capabilities, non-root, memory, CPU and process limits, timeout. The API key is never passed in.
- Exit code 0 means all passed, 1 means a test failed, other codes mean something broke.
- Each side runs twice to catch flaky tests.
- Import errors are rejected: a failure must be about behaviour.

**Alternatives:** a plain subprocess (unsafe), gVisor or a VM (stronger isolation).
**Test:** the log ends with `Proven: True`. A pure refactor gives `False`.
**Questions:** Why must it pass on base? What could hostile code do without `--network none`?

## Block 6: post it (`post.py`)
**Idea:** two jobs, split by privilege.

| Job | API key | Can comment | Runs PR code |
|---|---|---|---|
| review | yes | no | only inside Docker |
| comment | no | yes | no |

- `result.json` passes between them as an artifact.
- A hidden HTML marker finds the old comment, so it is updated, not duplicated.
- Model text is escaped so it can't ping people or add links.
- `concurrency` cancels the older run when you push again.

**Test:** one comment appears; push again and it is edited; fix the bug and it says it could not be proven.
**Questions:** Why two jobs? What breaks if you delete the marker?

## Block 7: evaluate (`eval/`, `evaluate.yml`)
**Run:** Actions tab > Evaluate > Run workflow. Start with `limit` 3.
**If the daily quota runs out:** download the `eval-results` artifact, commit `results.json` into `eval/`, and run again later. Finished cases are skipped.
- "Bugs caught" measures recall; "false alarms" measures noise.
- "LLM-only alarms" shows how often the model alone suspected a correct change, so you can see what the proof step adds.
- These are small, single-function cases, so results will look better than on real code. Say that when you present them.

**Questions:** Why can't you judge the tool by bugs caught alone? Why hide case names from the model?

## Block 8: present it (`README.md`, `docs/DEMO.md`)
Fill the evaluation table with your real numbers and record the demo.
**Questions:** What is your tool's biggest limitation? What would you build next?
