"""Block 7: measure bugs caught, false alarms, tokens and time."""
import argparse
import difflib
import json
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reviewer"))

from analyze import analyze      # noqa: E402
from cases import CASES          # noqa: E402
from prepare import build        # noqa: E402
from review import check         # noqa: E402

FILES = {"python": "utils.py", "javascript": "utils.js", "java": "Utils.java",
         "c": "utils.c", "cpp": "utils.cpp", "go": "utils.go"}
RESULTS = HERE / "results.json"


def evaluate(case):
    name, language = FILES[case["language"]], case["language"]
    diff = "".join(difflib.unified_diff(
        case["before"].splitlines(True), case["after"].splitlines(True), f"a/{name}", f"b/{name}"))
    context = {"files": [{"path": name, "language": language, "diff": diff, "code": case["after"]}]}
    start = time.time()
    suspects, tokens = analyze(context)
    proven = False
    with tempfile.TemporaryDirectory() as base, tempfile.TemporaryDirectory() as head:
        for folder, source in ((base, case["before"]), (head, case["after"])):
            Path(folder).chmod(0o755)
            Path(folder, name).write_text(source)
        for suspect in suspects:
            finding, _, more = check(context, suspect, base, head)
            tokens += more
            if finding:
                proven = True
                break
    return {"language": language, "is_bug": case["is_bug"], "suspected": bool(suspects), "proven": proven,
            "tokens": tokens, "seconds": round(time.time() - start, 1)}


def summary(results):
    rows = list(results.values())
    bugs = [r for r in rows if r["is_bug"]]
    good = [r for r in rows if not r["is_bug"]]
    print(f"\nCases run:     {len(rows)}/{len(CASES)}")
    print(f"Bugs caught:   {sum(r['proven'] for r in bugs)}/{len(bugs)}")
    print(f"False alarms:  {sum(r['proven'] for r in good)}/{len(good)}")
    print(f"LLM-only alarms (no proof step): {sum(r['suspected'] for r in good)}/{len(good)}")
    print(f"Total tokens:  {sum(r['tokens'] for r in rows)}")
    if rows:
        print(f"Avg seconds:   {sum(r['seconds'] for r in rows) / len(rows):.1f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=len(CASES), help="new cases to run now")
    args = parser.parse_args()
    results = json.loads(RESULTS.read_text()) if RESULTS.exists() else {}
    todo = [c for c in CASES if c["name"] not in results][: args.limit]
    for language in sorted({c["language"] for c in todo}):
        build(language)
    for case in todo:
        print(f"== {case['name']}")
        results[case["name"]] = evaluate(case)
        RESULTS.write_text(json.dumps(results, indent=2))  # saved after each case
        time.sleep(5)
    summary(results)


if __name__ == "__main__":
    main()
