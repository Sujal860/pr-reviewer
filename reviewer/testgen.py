"""Step 4: turn a suspected bug into a test, and repair it once if it is wrong."""
import json

from languages import LANGUAGES
from llm import as_data, ask

SCHEMA = {"type": "object", "properties": {"test_code": {"type": "string"}}, "required": ["test_code"]}
TASK = """Write one small {language} test file that exposes the suspected bug.
It must PASS on the old code and FAIL on the new code.
Rules:
- {hint}
- Use the real code under test; never copy it into the test.
- Only the standard library and the project's own dependencies.
- No network, files, sleeping or randomness.
"""
REPAIR = """Your previous test did not pass on the OLD code, so it is wrong. Fix it: the setup,
import or expected value. Do not weaken it so much that it no longer checks the suspected bug.
Previous test and its output:
<untrusted>
{previous}
</untrusted>
"""


def generate(context, suspect, language, previous=None):
    """Return (test code or None, tokens used). previous = (code, output) asks for a repair."""
    prompt = TASK.format(language=language, hint=LANGUAGES[language].hint)
    prompt += f"\nSuspected bug: {json.dumps(suspect)}\n{as_data(context)}"
    if previous:
        text = "\n---\n".join(previous).replace("</untrusted>", "")
        prompt += "\n" + REPAIR.format(previous=text)
    result, tokens = ask(prompt, SCHEMA)
    code = result["test_code"]
    return (code if 0 < len(code) <= 8000 else None), tokens
