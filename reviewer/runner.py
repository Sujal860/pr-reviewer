"""Step 5: the proof. The test must pass on base and fail on head, inside Docker."""
import posixpath
import subprocess
import tempfile
from pathlib import Path

from languages import BUILD_FAILED, LANGUAGES

REPEATS = 2  # run twice so a flaky test is not reported as a bug


def image_name(language):
    return f"pr-reviewer-{language}"


def export(commit, folder):
    """Copy the files of one commit into a folder, without the .git directory."""
    archive = subprocess.run(["git", "archive", commit], check=True, capture_output=True)
    subprocess.run(["tar", "-x", "-C", folder], input=archive.stdout, check=True)


def run_test(language, code_dir, test_dir, folder):
    script = ("mkdir -p /tmp/work && cp -r /code/. /tmp/work && cd /tmp/work || exit 90\n"
              + LANGUAGES[language].script(folder))
    command = [
        "docker", "run", "--rm",
        "--network", "none",                          # no internet
        "--read-only", "--tmpfs", "/tmp:rw,exec,size=1g",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--memory", "2g", "--cpus", "2", "--pids-limit", "256",
        "--user", "65534:65534",                      # "nobody", not root
        "-e", "HOME=/tmp", "-e", "GOCACHE=/tmp/gocache", "-e", "GOPROXY=off", "-e", "GOTOOLCHAIN=local",
        "-v", f"{code_dir}:/code:ro",
        "-v", f"{test_dir}:/tests:ro",
        image_name(language),
        "timeout", "-s", "KILL", "120", "bash", "-c", script,
    ]
    try:
        done = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=200)
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    return done.returncode, (done.stdout + done.stderr)[-4000:]


def judge(language, path, base_dir, head_dir, test_code):
    """Return (verdict, output). Verdicts: proven, bad_test, not_reproduced."""
    lang = LANGUAGES[language]
    folder = posixpath.dirname(path) or "."
    with tempfile.TemporaryDirectory() as tests:
        Path(tests).chmod(0o755)  # the "nobody" user must be able to read it
        Path(tests, lang.test_name).write_text(test_code)
        for attempt in range(REPEATS):
            for side, code_dir in (("base", base_dir), ("head", head_dir)):
                status, output = run_test(language, code_dir, tests, folder)
                print(f"--- {side}, run {attempt + 1}: exit {status}")
                for line in output.splitlines():
                    print("|", line)  # the prefix stops GitHub reading "::" lines as commands
                if side == "base" and not lang.passed(status, output):
                    return "bad_test", output
                if side == "head" and (status == BUILD_FAILED or not lang.failed(status, output)):
                    return "not_reproduced", output
    return "proven", ""
