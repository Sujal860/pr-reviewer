"""Step 3: ask Gemini for the most likely bugs."""
from llm import as_data, ask

SCHEMA = {
    "type": "object",
    "properties": {"bugs": {"type": "array", "items": {
        "type": "object",
        "properties": {name: {"type": "string"} for name in ("file", "function", "explanation", "trigger_input")},
        "required": ["file", "function", "explanation", "trigger_input"],
    }}},
    "required": ["bugs"],
}
TASK = """List up to {limit} distinct bugs that this change introduces, most likely first:
behaviour that was correct before and is wrong now. Go through each changed line and consider:
boundaries and off-by-one; empty, zero, negative, null or very large input; wrong operator or
precedence; removed checks and error handling; changed defaults and return values; mutation of
arguments and shared state; ordering; type conversion and integer overflow; memory safety and
resource release. Ignore style and missing features. Do not invent bugs: an empty list is fine.
trigger_input is a concrete input where old and new code differ.
explanation is at most three plain sentences.
"""


def analyze(context, limit=3):
    """Return (list of suspects, tokens used)."""
    if not context["files"]:
        return [], 0
    result, tokens = ask(f"{TASK.format(limit=limit)}\n{as_data(context)}", SCHEMA)
    paths = {f["path"] for f in context["files"]}
    # Never trust model output blindly: each file must be one we actually sent.
    return [b for b in result["bugs"] if b["file"] in paths][:limit], tokens
