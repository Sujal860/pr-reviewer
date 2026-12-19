"""Block 2: collect what changed in the PR and save it to out/context.json."""
import json
import os
import subprocess
from pathlib import Path

MAX_CHARS = 40_000  # keeps the prompt small enough for the free tier
OUT = Path("out")


def git(*args):
    done = subprocess.run(["git", *args], check=True, capture_output=True)
    return done.stdout.decode("utf-8", errors="replace")


def is_source(path):
    name = Path(path).name
    is_test = name.startswith("test_") or name.endswith("_test.py") or name == "conftest.py"
    return path.endswith(".py") and not is_test and "tests" not in Path(path).parts


def collect(base, head):
    # The merge base is where the PR branched off, so we see only the PR's own changes.
    merge_base = git("merge-base", base, head).strip()
    # Only modified files: a brand new file has no "before" behaviour to compare with.
    names = git("diff", "--name-only", "--diff-filter=M", "-z", merge_base, head).split("\0")
    files, used = [], 0
    for path in filter(is_source, filter(None, names)):
        diff = git("diff", "--unified=10", merge_base, head, "--", path)
        # "git show" reads from git's database, so a symlink in the PR cannot
        # trick us into reading a file from the runner.
        code = git("show", f"{head}:{path}")
        size = len(diff) + len(code)
        if used + size > MAX_CHARS:
            print(f"Skipping {path!r}: too large")
            continue
        used += size
        files.append({"path": path, "diff": diff, "code": code})
    return {"base": merge_base, "head": head, "files": files}


def main():
    context = collect(os.environ["BASE_SHA"], os.environ["HEAD_SHA"])
    OUT.mkdir(exist_ok=True)
    (OUT / "context.json").write_text(json.dumps(context))
    print(f"{len(context['files'])} changed source file(s)")
    for f in context["files"]:
        print(repr(f["path"]))


if __name__ == "__main__":
    main()
