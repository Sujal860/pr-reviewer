"""Block 4: turn the suspected bug into a pytest test."""
import ast
import json
from pathlib import Path

from llm import as_data, ask

OUT = Path("out")
SCHEMA = {
    "type": "object",
    "properties": {"test_code": {"type": "string"}},
    "required": ["test_code"],
}
TASK = """Write one small pytest file that exposes the suspected bug.
It must PASS on the old code and FAIL on the new code.
Rules:
- Assert the old behaviour with a plain assert (or pytest.raises).
- Import the real function; never copy its code into the test.
- The repository root and src/ are on sys.path, so shop/cart.py is "shop.cart".
- Only the standard library and pytest. No network, files, sleeping or randomness.
- Exactly one test function. Do not skip or xfail.
"""


def generate(context, analysis):
    """Return (test code or None, tokens used)."""
    if not analysis["has_bug"]:
        return None, 0
    suspicion = json.dumps({k: analysis[k] for k in ("file", "function", "explanation", "trigger_input")})
    result, tokens = ask(f"{TASK}\nSuspected bug: {suspicion}\n{as_data(context)}", SCHEMA)
    code = result["test_code"]
    try:
        ast.parse(code)  # parses without running it
    except (SyntaxError, ValueError):
        return None, tokens
    if len(code) > 5000 or "def test_" not in code:
        return None, tokens
    return code, tokens


def main():
    context = json.loads((OUT / "context.json").read_text())
    analysis = json.loads((OUT / "analysis.json").read_text())
    code, _ = generate(context, analysis)
    target = OUT / "test_generated.py"
    target.unlink(missing_ok=True)
    if code is None:
        print("No test generated")
        return
    target.write_text(code)
    for line in code.splitlines():
        print("|", line)  # the prefix stops GitHub reading "::" lines as commands


if __name__ == "__main__":
    main()
