"""Everything that differs between languages. To add a language, add one entry here.

Each script runs inside the sandbox, in a writable copy of the repository.
Exit code 90 means "did not compile".
"""
import posixpath
import re
import shlex
from dataclasses import dataclass
from typing import Callable

BUILD_FAILED = 90
PASS_MARK = "PR_REVIEWER_PASS"


@dataclass(frozen=True)
class Language:
    name: str
    extensions: tuple
    image: str                  # Docker base image (pinned)
    test_name: str              # file name of the generated test
    hint: str                   # tells the model how to write a test
    script: Callable            # folder of the changed file -> shell script
    passed: Callable            # (exit code, output) -> bool
    failed: Callable            # (exit code, output) -> bool


def _compiled_passed(status, out):
    lines = out.strip().splitlines()
    return status == 0 and bool(lines) and lines[-1].strip() == PASS_MARK


def _python(folder):
    return ("python -I -B -m pytest -q --tb=short -p no:cacheprovider -c /dev/null "
            "--rootdir=/tests -o 'pythonpath=/tmp/work /tmp/work/src' /tests/test_generated.py")


def _node(test_name):
    return lambda folder: (
        f"cp /tests/{test_name} ./{test_name}\n"
        "[ -d /deps/node_modules ] && [ ! -e node_modules ] && ln -s /deps/node_modules node_modules\n"
        f"node --test --test-reporter=tap ./{test_name}")


def _node_passed(status, out):
    return status == 0 and bool(re.search(r"^# pass [1-9]", out, re.M)) and "# skipped 0" in out


def _node_failed(status, out):
    setup_errors = ("ERR_MODULE_NOT_FOUND", "ERR_UNKNOWN_FILE_EXTENSION", "SyntaxError", "Cannot find module")
    return status == 1 and bool(re.search(r"^# fail [1-9]", out, re.M)) and not any(e in out for e in setup_errors)


def _go(folder):
    return (
        "[ -d /gocache ] && cp -r /gocache /tmp/gocache\n"
        "[ -f go.mod ] || go mod init example.com/review >/dev/null 2>&1\n"
        f"cd {shlex.quote(folder)} || exit {BUILD_FAILED}\n"
        "rm -f ./*_test.go\n"
        "cp /tests/zz_review_test.go .\n"
        f"go test -c -o /tmp/test.bin . || exit {BUILD_FAILED}\n"
        "/tmp/test.bin -test.v")


def _java(folder):
    roots = shlex.quote(f".:src:src/main/java:{folder}")
    return (f"javac -d /tmp/out -sourcepath {roots} /tests/PrReviewerTest.java || exit {BUILD_FAILED}\n"
            "java -ea -cp /tmp/out PrReviewerTest")


def _native(compiler, test_name):
    # The sanitizers catch out-of-bounds, use-after-free and integer overflow bugs.
    return lambda folder: (
        f"{compiler} -g -fsanitize=address,undefined -fno-sanitize-recover=all "
        f"-I. -I{shlex.quote(folder)} /tests/{test_name} -o /tmp/test.bin -lm -pthread || exit {BUILD_FAILED}\n"
        "ASAN_OPTIONS=detect_leaks=0 /tmp/test.bin")


def _native_failed(status, out):
    return status in (1, 134, 136, 139)  # error exit, abort/assert, divide by zero, segfault


_NATIVE_HINT = (
    "Write a complete program with main(). #include the changed source file by its path from the "
    "repository root (if it defines main, put '#define main original_main' before the include and "
    f"'#undef main' after). If wrong, return 1. If correct, print {PASS_MARK} as the last line and return 0."
)

LANGUAGES = {
    "python": Language(
        "python", (".py",), "python:3.13.18-slim", "test_generated.py",
        "One pytest function with a plain assert. The repository root and src/ are on sys.path.",
        _python,
        lambda s, o: s == 0 and " passed" in o and " skipped" not in o,
        lambda s, o: s == 1 and " failed" in o and "ModuleNotFoundError" not in o and "ImportError" not in o),
    "javascript": Language(
        "javascript", (".js", ".mjs", ".cjs"), "node:24.24.0-trixie-slim", "review_generated.test.mjs",
        "One test with node:test and node:assert/strict in an ES module at the repository root. "
        "Import with a relative path including the extension, e.g. './src/cart.js'.",
        _node("review_generated.test.mjs"), _node_passed, _node_failed),
    "typescript": Language(
        "typescript", (".ts", ".mts"), "node:24.24.0-trixie-slim", "review_generated.test.mts",
        "One test with node:test and node:assert/strict at the repository root. "
        "Import with a relative path including the .ts extension.",
        _node("review_generated.test.mts"), _node_passed, _node_failed),
    "java": Language(
        "java", (".java",), "eclipse-temurin:25.0.5.1_2-jdk-noble", "PrReviewerTest.java",
        "A class PrReviewerTest in the default package (import the class under test if it has a package), "
        "with main(). No JUnit. If wrong, throw AssertionError. If correct, print "
        f"{PASS_MARK} as the last line.",
        _java, _compiled_passed,
        lambda s, o: s == 1 and "Exception in thread" in o and "NoClassDefFoundError" not in o),
    "go": Language(
        "go", (".go",), "golang:1.26.12-trixie", "zz_review_test.go",
        "One Test function using the testing package, in the same package as the changed file.",
        _go,
        lambda s, o: s == 0 and "--- PASS" in o and "--- SKIP" not in o,
        lambda s, o: s not in (0, BUILD_FAILED) and ("--- FAIL" in o or "panic:" in o)),
    "c": Language(
        "c", (".c",), "gcc:15.3.0", "review_test.c", _NATIVE_HINT,
        _native("gcc -std=gnu17", "review_test.c"), _compiled_passed, _native_failed),
    "cpp": Language(
        "cpp", (".cpp", ".cc", ".cxx", ".hpp", ".h"), "gcc:15.3.0", "review_test.cpp", _NATIVE_HINT,
        _native("g++ -std=c++20", "review_test.cpp"), _compiled_passed, _native_failed),
}

SKIP_FOLDERS = {"test", "tests", "__tests__", "node_modules", "vendor", "dist", "build", "third_party"}


def detect(path):
    """Return the language name of a source file, or None for tests and unsupported files."""
    name = posixpath.basename(path)
    stem, ext = posixpath.splitext(name)
    if SKIP_FOLDERS.intersection(path.split("/")[:-1]):
        return None
    is_test = (name == "conftest.py" or stem.startswith("test_") or stem.endswith(("_test", ".test", ".spec"))
               or (ext == ".java" and stem.endswith(("Test", "Tests"))) or name.endswith(".d.ts"))
    if is_test:
        return None
    return next((lang.name for lang in LANGUAGES.values() if ext in lang.extensions), None)
