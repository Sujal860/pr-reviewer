"""Step 6: post a comment only for a proven bug, and keep just one comment per PR."""
import json
import os
import re
import subprocess
from pathlib import Path

MARKER = "<!-- pr-reviewer -->"  # invisible on GitHub; lets us find our own comment


def clean(text, limit=800):
    """Model output is untrusted: no mentions, links, images or HTML."""
    text = " ".join(str(text).split())[:limit]
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    for char in "\\`*_[]":
        text = text.replace(char, "\\" + char)
    return text.replace("@", "@\u200b").replace("://", ":\u200b//")


def section(bug, head_sha):
    code = bug["test_code"]
    # The fence must be longer than any run of backticks inside the code.
    longest = max((len(m) for m in re.findall(r"`+", code)), default=0)
    fence = "`" * max(3, longest + 1)
    return [
        f"**Where:** {clean(bug['file'], 200)}, {clean(bug['function'], 100)}",
        "",
        clean(bug["explanation"]),
        "",
        f"This test passes before the change and fails at `{head_sha[:7]}`:",
        "",
        f"{fence}{bug['language']}",
        code.rstrip(),
        fence,
        "",
    ]


def build_comment(result, head_sha):
    count = len(result["proven"])
    lines = [MARKER, f"### {count} possible bug{'s' if count > 1 else ''}, shown by a failing test"]
    for bug in result["proven"]:
        lines += section(bug, head_sha)
    lines.append("_A behaviour change may be intended. If it is, ignore this._")
    return "\n".join(lines)


def api(method, path, body=None, extra=()):
    command = ["gh", "api", "-X", method, path, *extra]
    data = None
    if body is not None:
        command += ["--input", "-"]
        data = json.dumps({"body": body})
    return subprocess.run(command, input=data, check=True, capture_output=True, text=True).stdout


def find_comment(repo, number):
    query = (
        '.[] | select(.user.login == "github-actions[bot]" '
        f'and (.body | startswith("{MARKER}"))) | .id'
    )
    out = api("GET", f"repos/{repo}/issues/{number}/comments", extra=("--paginate", "--jq", query))
    return out.split()[0] if out.split() else None


def main():
    result = json.loads(Path(os.environ.get("REVIEW_OUT", "out"), "result.json").read_text())
    repo, number, head = os.environ["REPO"], os.environ["PR_NUMBER"], os.environ["HEAD_SHA"]
    existing = find_comment(repo, number)
    if result["proven"]:
        body = build_comment(result, head)
    elif existing and not result["incomplete"]:
        body = f"{MARKER}\nNo bug could be proven at `{head[:7]}`. The earlier report may be out of date."
    else:
        print("Nothing proven, staying quiet")
        return
    if existing:
        api("PATCH", f"repos/{repo}/issues/comments/{existing}", body)
    else:
        api("POST", f"repos/{repo}/issues/{number}/comments", body)
    print("Comment updated" if existing else "Comment posted")


if __name__ == "__main__":
    main()
