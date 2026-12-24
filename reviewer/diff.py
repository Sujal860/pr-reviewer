"""Step 1: collect what changed in the PR and save it to context.json."""
import json
import os
import subprocess
from pathlib import Path

from languages import detect

MAX_CHARS = 60_000  # keeps the prompt small enough for the free tier


def out_dir():
    folder = Path(os.environ.get("REVIEW_OUT", "out"))
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def git(*args):
    done = subprocess.run(["git", *args], check=True, capture_output=True)
    return done.stdout.decode("utf-8", errors="replace")


def changed(base, head, kind):
    names = git("diff", "--no-renames", "--name-only", f"--diff-filter={kind}", "-z", base, head)
    return [n for n in names.split("\0") if n]


def collect(base, head):
    merge_base = git("merge-base", base, head).strip()  # where the PR branched off
    files, used = [], 0
    for path in changed(merge_base, head, "A"):
        if detect(path):
            print(f"Skipping new file {path!r}: it has no earlier behaviour to compare with")
    for path in changed(merge_base, head, "M"):
        language = detect(path)
        if not language:
            print(f"Skipping {path!r}: test file or unsupported language")
            continue
        diff = git("diff", "--unified=10", merge_base, head, "--", path)
        # "git show" reads git's database, so a symlink cannot expose runner files.
        code = git("show", f"{head}:{path}")
        if used + len(diff) + len(code) > MAX_CHARS:
            print(f"Skipping {path!r}: too large")
            continue
        used += len(diff) + len(code)
        files.append({"path": path, "language": language, "diff": diff, "code": code})
    return {"base": merge_base, "head": head, "files": files}


def main():
    context = collect(os.environ["BASE_SHA"], os.environ["HEAD_SHA"])
    (out_dir() / "context.json").write_text(json.dumps(context))
    print(f"{len(context['files'])} changed source file(s)")
    for f in context["files"]:
        print(f"  {f['path']!r} ({f['language']})")


if __name__ == "__main__":
    main()
