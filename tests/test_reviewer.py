"""Unit tests for the parts that must not be wrong. Run: python -m pytest tests"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reviewer"))

from languages import LANGUAGES, detect  # noqa: E402
from post import build_comment, clean    # noqa: E402


def test_detects_languages_and_skips_tests():
    assert detect("src/cart.py") == "python"
    assert detect("a/Main.java") == "java"
    assert detect("alloc.c") == "c"
    for path in ("tests/x.py", "test_x.py", "a_test.go", "a.spec.ts", "CartTest.java", "README.md"):
        assert detect(path) is None


def test_build_error_is_never_a_proven_bug():
    for language in LANGUAGES.values():
        assert not language.failed(90, "compile error")
        assert not language.passed(90, "compile error")


def test_model_text_cannot_mention_or_link():
    text = clean("@someone see [this](http://x.y) <img>")
    assert "@someone" not in text and "http://" not in text and "<img" not in text


def test_comment_fence_survives_backticks():
    bug = {"file": "a.py", "function": "f", "explanation": "e", "language": "python", "test_code": "x = '```'"}
    assert "````python" in build_comment({"proven": [bug]}, "abcdef123")
