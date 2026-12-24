"""Find suspects, write a test for each, and keep only the ones that are proven."""
import json
import os
import tempfile
from pathlib import Path

from google.genai import errors

from analyze import analyze
from diff import out_dir
from runner import export, judge
from testgen import generate


def check(context, suspect, base_dir, head_dir):
    """Return (finding or None, reason, tokens)."""
    language = next(f["language"] for f in context["files"] if f["path"] == suspect["file"])
    code, tokens = generate(context, suspect, language)
    for attempt in (1, 2):
        if code is None:
            return None, "no usable test was generated", tokens
        verdict, output = judge(language, suspect["file"], base_dir, head_dir, code)
        if verdict == "proven":
            return {**suspect, "language": language, "test_code": code}, "proven", tokens
        # Only a test that is wrong on the OLD code is repaired. A test is never
        # rewritten just because the new code passed it.
        if verdict != "bad_test" or attempt == 2:
            break
        code, more = generate(context, suspect, language, previous=(code, output))
        tokens += more
    reason = "test did not pass on the old code" if verdict == "bad_test" else "test did not fail on the new code"
    return None, reason, tokens


def summarise(lines):
    print("\n".join(lines))
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a") as summary:
            summary.write("\n".join(lines) + "\n")


def main():
    context = json.loads((out_dir() / "context.json").read_text())
    limit = max(1, min(int(os.environ.get("MAX_BUGS") or 3), 5))
    suspects, _ = analyze(context, limit)
    proven, incomplete = [], False
    report = [f"Files reviewed: {len(context['files'])}. Suspected bugs: {len(suspects)}."]
    with tempfile.TemporaryDirectory() as base, tempfile.TemporaryDirectory() as head:
        for commit, folder in ((context["base"], base), (context["head"], head)):
            Path(folder).chmod(0o755)
            if suspects:
                export(commit, folder)
        for number, suspect in enumerate(suspects, 1):
            try:
                finding, reason, _ = check(context, suspect, base, head)
            except errors.APIError as error:  # e.g. quota: keep what is already proven
                report.append(f"Suspect {number}: stopped, Gemini returned {error.code}")
                incomplete = True
                break
            report.append(f"Suspect {number}: {reason}")
            if finding:
                proven.append(finding)
    result = {"proven": proven, "incomplete": incomplete}
    (out_dir() / "result.json").write_text(json.dumps(result))
    summarise(report + [f"Proven: {len(proven)}"])


if __name__ == "__main__":
    main()
