"""Block 5: the proof. The test must pass on base and fail on head, inside Docker."""
import json
import os
import subprocess
import tempfile
from pathlib import Path

OUT = Path("out")
IMAGE = "pr-reviewer-sandbox"
REPEATS = 2  # run twice so a flaky test is not reported as a bug


def export(commit, folder):
    """Copy the files of one commit into a folder, without the .git directory."""
    archive = subprocess.run(["git", "archive", commit], check=True, capture_output=True)
    subprocess.run(["tar", "-x", "-C", folder], input=archive.stdout, check=True)


def run_test(code_dir, test_dir):
    command = [
        "docker", "run", "--rm",
        "--network", "none",                      # no internet
        "--read-only", "--tmpfs", "/tmp",         # cannot change the image
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--memory", "512m", "--cpus", "1", "--pids-limit", "128",
        "--user", "65534:65534",                  # "nobody", not root
        "-v", f"{code_dir}:/code:ro",
        "-v", f"{test_dir}:/tests:ro",
        "-w", "/tests",
        IMAGE,
        "timeout", "-s", "KILL", "60",            # stops infinite loops
        # -I: PR files cannot shadow pytest itself during startup.
        "python", "-I", "-B", "-m", "pytest", "-q", "--tb=short",
        "-p", "no:cacheprovider", "-c", "/dev/null", "--rootdir=/tests",
        "-o", "pythonpath=/code /code/src",
        "/tests/test_generated.py",
    ]
    done = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=180)
    return done.returncode, (done.stdout + done.stderr)[-4000:]


def judge(base_dir, head_dir, test_code):
    """Return (proven, reason)."""
    with tempfile.TemporaryDirectory() as tests:
        os.chmod(tests, 0o755)  # the "nobody" user must be able to read it
        Path(tests, "test_generated.py").write_text(test_code)
        for attempt in range(REPEATS):
            for label, folder in (("base", base_dir), ("head", head_dir)):
                status, output = run_test(folder, tests)
                print(f"--- {label}, run {attempt + 1}: exit {status}")
                for line in output.splitlines():
                    print("|", line)
                if label == "base" and (status != 0 or " passed" not in output or " skipped" in output):
                    return False, "test does not pass on base"
                if label == "head" and (status != 1 or " failed" not in output):
                    return False, "test does not fail on head"
                if label == "head" and ("ModuleNotFoundError" in output or "ImportError" in output):
                    return False, "head failed on an import, not on behaviour"
    return True, "passes on base, fails on head"


def main():
    context = json.loads((OUT / "context.json").read_text())
    analysis = json.loads((OUT / "analysis.json").read_text())
    test_file = OUT / "test_generated.py"
    proven, reason, code = False, "no test", ""
    if test_file.exists():
        code = test_file.read_text()
        with tempfile.TemporaryDirectory() as base, tempfile.TemporaryDirectory() as head:
            for commit, folder in ((context["base"], base), (context["head"], head)):
                os.chmod(folder, 0o755)
                export(commit, folder)
            proven, reason = judge(base, head, code)
    result = {
        "proven": proven, "reason": reason, "test_code": code,
        **{k: analysis[k] for k in ("file", "function", "explanation")},
    }
    (OUT / "result.json").write_text(json.dumps(result))
    print(f"Proven: {proven} ({reason})")


if __name__ == "__main__":
    main()
