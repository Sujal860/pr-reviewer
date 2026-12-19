"""Block 3: ask Gemini whether the change introduced a logic bug."""
import json
from pathlib import Path

from llm import as_data, ask

OUT = Path("out")
SCHEMA = {
    "type": "object",
    "properties": {
        "has_bug": {"type": "boolean"},
        "file": {"type": "string"},
        "function": {"type": "string"},
        "explanation": {"type": "string"},
        "trigger_input": {"type": "string"},
    },
    "required": ["has_bug", "file", "function", "explanation", "trigger_input"],
}
TASK = """Find the single most likely LOGIC bug that this change introduces:
behaviour that was correct before and is wrong now. Ignore style, typing and
missing features. If you are not fairly sure, set has_bug to false.
trigger_input is a concrete input where old and new code behave differently.
explanation is at most three plain sentences.
"""


def analyze(context):
    none = {"has_bug": False, "file": "", "function": "", "explanation": "", "trigger_input": "", "tokens": 0}
    if not context["files"]:
        return none
    result, tokens = ask(f"{TASK}\n{as_data(context)}", SCHEMA)
    result["tokens"] = tokens
    # Never trust model output blindly: the file must be one we actually sent.
    if result["file"] not in [f["path"] for f in context["files"]]:
        result["has_bug"] = False
    return result


def main():
    context = json.loads((OUT / "context.json").read_text())
    result = analyze(context)
    (OUT / "analysis.json").write_text(json.dumps(result))
    print(json.dumps(result, indent=2))  # JSON escapes newlines, safe to log


if __name__ == "__main__":
    main()
