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
from runner import judge         # noqa: E402
from testgen import generate     # noqa: E402

RESULTS = HERE / "results.json"


def evaluate(case):
    diff = "".join(difflib.unified_diff(
        case["before"].splitlines(True), case["after"].splitlines(True), "a/utils.py", "b/utils.py"))
    context = {"files": [{"path": "utils.py", "diff": diff, "code": case["after"]}]}
    start = time.time()
    analysis = analyze(context)
    code, test_tokens = generate(context, analysis)
    proven = False
    if code:
        with tempfile.TemporaryDirectory() as base, tempfile.TemporaryDirectory() as head:
            for folder, source in ((base, case["before"]), (head, case["after"])):
                Path(folder).chmod(0o755)
                Path(folder, "utils.py").write_text(source)
            proven, _ = judge(base, head, code)
    return {"is_bug": case["is_bug"], "suspected": analysis["has_bug"], "proven": proven,
            "tokens": analysis["tokens"] + test_tokens, "seconds": round(time.time() - start, 1)}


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
    for case in todo:
        print(f"== {case['name']}")
        results[case["name"]] = evaluate(case)
        RESULTS.write_text(json.dumps(results, indent=2))  # saved after each case
        time.sleep(5)
    summary(results)


if __name__ == "__main__":
    main()
