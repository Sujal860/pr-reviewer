"""Step 2: build the sandbox images. Runs without the API key.

Dependencies come from the BASE commit only, so a pull request cannot make
this step (which has network access) install anything new.
"""
import json
import subprocess
import tempfile
from pathlib import Path

from languages import LANGUAGES
from runner import image_name


def base_file(commit, path):
    done = subprocess.run(["git", "show", f"{commit}:{path}"], capture_output=True)
    return done.stdout if done.returncode == 0 else None


def build(language, commit=None):
    image = LANGUAGES[language].image
    plain, extra, files = [f"FROM {image}"], [], {}
    if language == "python":
        plain.append("RUN pip install --no-cache-dir pytest==9.2.0")
        reqs = commit and base_file(commit, "requirements.txt")
        if reqs:
            files["requirements.txt"] = reqs
            extra = ["COPY requirements.txt /deps/", "RUN pip install --no-cache-dir -r /deps/requirements.txt pytest==9.2.0"]
    elif language in ("javascript", "typescript") and commit:
        package, lock = base_file(commit, "package.json"), base_file(commit, "package-lock.json")
        if package and lock:
            files.update({"package.json": package, "package-lock.json": lock})
            extra = ["WORKDIR /deps", "COPY package.json package-lock.json ./", "RUN npm ci --ignore-scripts"]
    elif language == "go":
        plain.append("RUN GOCACHE=/gocache go build std && chmod -R a+rX /gocache")

    for lines in ([plain + extra, plain] if extra else [plain]):
        with tempfile.TemporaryDirectory() as context:
            for name, data in files.items():
                Path(context, name).write_bytes(data)
            Path(context, "Dockerfile").write_text("\n".join(lines) + "\n")
            done = subprocess.run(["docker", "build", "--quiet", "-t", image_name(language), context])
        if done.returncode == 0:
            return
        print(f"Warning: could not build the {language} image with dependencies")
    raise SystemExit(f"Could not build the {language} sandbox image")


def main():
    from diff import out_dir
    context = json.loads((out_dir() / "context.json").read_text())
    for language in sorted({f["language"] for f in context["files"]}):
        print(f"Preparing {language}")
        build(language, context["base"])


if __name__ == "__main__":
    main()
