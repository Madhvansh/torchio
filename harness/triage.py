"""Triage one upstream pull request.

PR is a pull request number, or "main" / "v1" for the unmodified branch.
"""

import json
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

UPSTREAM = "https://github.com/TorchIO-project/torchio.git"
PR = os.environ["PR"]
BASELINE = PR in ("main", "v1")
V1_PRS = {"1185", "1445", "1558"}
ON_V1 = PR == "v1" or PR in V1_PRS
BASE = os.environ["V1_SHA" if ON_V1 else "MAIN_SHA"]
TEST_ENV = "pytest" if ON_V1 else "test"
PYTHONS = ["3.10", "3.14"]
NEWEST = PYTHONS[-1]

ROOT = Path.cwd()
REPO = ROOT / "repo"
OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)

result = {"pr": PR, "base": BASE, "branch": "v1" if ON_V1 else "main"}


def clean_env(**extra):
    # Code from pull requests does not get the runner's workflow variables.
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("GITHUB_", "ACTIONS_", "RUNNER_", "INPUT_"))
    }
    env.update(extra)
    return env


def sh(args, cwd=REPO, log=None, timeout=1500, env=None):
    """Run a command, return (exit code, combined output)."""
    try:
        proc = subprocess.run(
            [str(a) for a in args],
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            env=env or clean_env(),
        )
        code, text = proc.returncode, proc.stdout.decode(errors="replace")
    except subprocess.TimeoutExpired as exc:
        code = 124
        text = (exc.stdout or b"").decode(errors="replace") + "\nTIMEOUT"
    if log:
        with open(OUT / log, "a", encoding="utf-8") as fh:
            fh.write(f"$ {' '.join(map(str, args))}\n{text}\n[exit {code}]\n")
    return code, text


def git(*args, cwd=REPO):
    code, text = sh(["git", *args], cwd=cwd)
    if code:
        raise RuntimeError(f"git {' '.join(args)} failed: {text}")
    return text.strip()


def save():
    (OUT / "result.json").write_text(json.dumps(result, indent=1), encoding="utf-8")


def uv_env(version, cwd):
    tag = cwd.name
    return clean_env(
        UV_PYTHON=version,
        UV_PROJECT_ENVIRONMENT=str(ROOT / f"dev-{tag}-{version}"),
    )


def tox(version, env_name, posargs=(), cwd=REPO, log=None, timeout=1500):
    """The command upstream's CI runs, with its own work directory."""
    if ON_V1:
        args = ["uvx", "--python", version, "--with", "tox-uv", "tox"]
    else:
        args = ["uv", "run", "--locked", "--only-group", "dev", "tox"]
    args += ["--workdir", ROOT / f"tox-{cwd.name}-{version}", "-e", env_name]
    if posargs:
        args += ["--", *posargs]
    return sh(args, cwd=cwd, log=log, timeout=timeout, env=uv_env(version, cwd))


def test_python(version, cwd=REPO):
    return ROOT / f"tox-{cwd.name}-{version}" / TEST_ENV / "bin" / "python"


def read_junit(path):
    data = {"ran": 0, "skipped": 0, "failed": [], "why": {}, "ids": []}
    if not path.exists():
        return {**data, "finished": False}
    for case in ET.parse(path).getroot().iter("testcase"):
        name = f"{case.get('classname')}::{case.get('name')}"
        data["ids"].append(name)
        data["ran"] += 1
        if case.find("skipped") is not None:
            data["skipped"] += 1
        for kind in ("failure", "error"):
            node = case.find(kind)
            if node is not None:
                data["failed"].append(name)
                data["why"][name] = (node.get("message") or "")[:300]
                break
    return {**data, "finished": True}


def run_suite(version, cwd=REPO, name="suite"):
    xml = OUT / f"{name}-{version}.xml"
    code, text = tox(
        version,
        TEST_ENV,
        ["-m", "not slow", f"--junitxml={xml}"],
        cwd=cwd,
        log=f"{name}-{version}.log",
    )
    data = read_junit(xml)
    data["exit"] = code
    if not data["ran"] or code not in (0, 1):
        data["tail"] = text[-3000:]
    return data


def brief(data):
    return {k: v for k, v in data.items() if k != "ids"}


def is_test_path(path):
    return path.startswith("tests/")


def main():
    sh(["git", "clone", "-q", UPSTREAM, str(REPO)], cwd=ROOT)
    git("config", "user.name", "triage")
    git("config", "user.email", "triage@example.invalid")
    git("checkout", "-q", "--detach", BASE)

    changed = []
    if BASELINE:
        result["merge"] = "baseline"
    else:
        git("fetch", "-q", "origin", f"refs/pull/{PR}/head:pr")
        result["head"] = git("rev-parse", "pr")
        merge_base = git("merge-base", BASE, "pr")
        result["behind"] = int(git("rev-list", "--count", f"{merge_base}..{BASE}"))
        names = git("diff", "--name-only", "--no-renames", f"{BASE}...pr")
        changed = [c for c in names.split("\n") if c]
        result["changed"] = changed
        code, _ = sh(["git", "merge", "--no-ff", "--no-edit", "pr"], log="merge.log")
        if code == 0:
            result["merge"] = "clean"
        else:
            conflicts = git("diff", "--name-only", "--diff-filter=U").split("\n")
            result["merge"] = "conflicts"
            result["conflicts"] = [c for c in conflicts if c]
            sh(["git", "merge", "--abort"])
            # Still worth knowing whether the branch works on its own.
            git("checkout", "-q", "--detach", "pr")
            result["tested"] = "the pull request's own head, not merged"
    save()

    tested = git("rev-parse", "HEAD")
    result["suite"] = {}
    ids = []
    for version in PYTHONS:
        data = run_suite(version)
        result["suite"][version] = brief(data)
        ids = data["ids"]
        save()

    # Do the pull request's tests fail against the base branch's source code?
    test_files = [c for c in changed if is_test_path(c)]
    source_files = [c for c in changed if c.startswith("src/")]
    result["test_files"] = test_files
    result["source_files"] = source_files
    python = test_python(NEWEST)
    if not BASELINE and result["merge"] == "clean" and python.exists():
        prove = ROOT / "prove"
        git("worktree", "add", "-q", "--detach", str(prove), BASE)
        env = clean_env(PYTHONPATH=str(prove / "src"))
        where = "import torchio; print(torchio.__file__)"
        _, used = sh([python, "-c", where], cwd=prove, env=env)
        result["prove_source"] = used.strip().splitlines()[-1] if used else ""
        run = [python, "-m", "pytest", "-p", "no:sugar", "-q"]
        if test_files and source_files:
            present = []
            for path in test_files:
                if (REPO / path).exists():
                    git("checkout", "-q", tested, "--", path, cwd=prove)
                    if path.endswith(".py") and Path(path).name.startswith("test_"):
                        present.append(path)
                else:
                    (prove / path).unlink(missing_ok=True)
            before = OUT / "before.xml"
            if present:
                # Which of these tests already exist on the base branch?
                old = ROOT / "old"
                git("worktree", "add", "-q", "--detach", str(old), BASE)
                on_base = [p for p in present if (old / p).exists()]
                known = set()
                if on_base:
                    env_old = clean_env(PYTHONPATH=str(old / "src"))
                    sh(
                        [*run, *on_base, f"--junitxml={before}"],
                        cwd=old,
                        env=env_old,
                        log="before.log",
                    )
                    known = set(read_junit(before)["ids"])
                xml = OUT / "prove.xml"
                code, _ = sh(
                    [*run, *present, f"--junitxml={xml}"],
                    cwd=prove,
                    env=env,
                    log="prove.log",
                )
                data = read_junit(xml)
                data["exit"] = code
                data["new_ids"] = sorted(set(data["ids"]) - known)
                data["new_failing"] = sorted(set(data["failed"]) - known)
                data["old_failing"] = sorted(set(data["failed"]) & known)
                result["prove"] = brief(data)
        save()

    # The same static checks as upstream's "Code quality" workflow.
    result["quality"] = {}
    for name in ("format", "lint", "types"):
        code, text = tox(NEWEST, name, log=f"{name}.log")
        result["quality"][name] = {"exit": code, "tail": text[-1800:] if code else ""}
    save()

    # Command-line smoke tests, as in upstream's CI.
    script = python.parent / ("tiohd" if ON_V1 else "torchio")
    if not ON_V1 and script.exists():
        code = 0
        for args in (["transform", "--help"], ["info", "--help"]):
            one, _ = sh([script, *args], log="cli.log")
            code = code or one
        result["cli"] = {"exit": code}

    # Documentation: snippets always, the site only when docs are touched.
    if not ON_V1:
        xml = OUT / "docs.xml"
        code, text = tox(
            NEWEST, "docs-test", [f"--junitxml={xml}"], log="docs-test.log"
        )
        data = read_junit(xml)
        data["exit"] = code
        result["docs_test"] = brief(data)
        if BASELINE or any(c.startswith("docs/") for c in changed):
            code, text = tox(NEWEST, "docs-build", log="docs-build.log")
            result["docs_build"] = {"exit": code, "tail": text[-1500:]}
        save()


def summary():
    lines = [f"## PR {PR}" if not BASELINE else f"## Baseline: {PR}"]
    lines.append(
        f"- base `{result['branch']}` at `{BASE[:9]}`,"
        f" head `{result.get('head', '-')[:9]}`,"
        f" {result.get('behind', 0)} commits behind"
    )
    merge = result.get("merge", "?")
    if result.get("conflicts"):
        merge += f" ({', '.join(result['conflicts'])})"
    lines.append(f"- merge: **{merge}**")
    if result.get("tested"):
        lines.append(f"- tested: {result['tested']}")
    for version, data in result.get("suite", {}).items():
        state = "pass" if data["exit"] == 0 and data["ran"] else "FAIL"
        lines.append(
            f"- full suite, Python {version}: **{state}**, {data['ran']} tests,"
            f" {data['skipped']} skipped, {len(data['failed'])} failing"
        )
        lines += [f"  - `{t}`: {data['why'].get(t, '')[:200]}" for t in data["failed"][:15]]
        if data.get("tail"):
            lines.append(f"```\n{data['tail'][-1500:]}\n```")
    if not BASELINE:
        prove = result.get("prove")
        if prove:
            lines.append(
                f"- its tests on the base branch's source: {len(prove['new_ids'])} new"
                f" tests, **{len(prove['new_failing'])} of them fail there**;"
                f" {len(prove['old_failing'])} changed tests fail there"
            )
            for t in (prove["new_failing"] + prove["old_failing"])[:25]:
                lines.append(f"  - `{t}`: {prove['why'].get(t, '')[:160]}")
            passing = sorted(set(prove["new_ids"]) - set(prove["new_failing"]))
            if passing:
                lines.append(f"  - new tests that pass without the change: {len(passing)}")
                lines += [f"    - `{t}`" for t in passing[:15]]
        else:
            lines.append("- its tests on the base branch's source: none to run")
    for name, data in result.get("quality", {}).items():
        lines.append(f"- {name}: {'pass' if data['exit'] == 0 else 'FAIL'}")
        if data["exit"]:
            lines.append(f"```\n{data['tail'][-900:]}\n```")
    if "cli" in result:
        lines.append(f"- CLI smoke tests: {'pass' if not result['cli']['exit'] else 'FAIL'}")
    if "docs_test" in result:
        data = result["docs_test"]
        state = "pass" if data["exit"] == 0 else "FAIL"
        lines.append(f"- docs snippets: {state}, {data['ran']} run")
        lines += [f"  - `{t}`: {data['why'].get(t, '')[:200]}" for t in data["failed"][:10]]
    if "docs_build" in result:
        state = "pass" if result["docs_build"]["exit"] == 0 else "FAIL"
        lines.append(f"- docs site build: {state}")
    if result.get("crash"):
        lines.append(f"- **harness error**: `{result['crash'][:500]}`")
    text = "\n".join(lines) + "\n"
    with open(os.environ.get("GITHUB_STEP_SUMMARY", OUT / "summary.md"), "a") as fh:
        fh.write(text)
    (OUT / "summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # report it, keep the partial result
        result["crash"] = repr(exc)
    save()
    summary()
    shutil.rmtree(REPO, ignore_errors=True)
    sys.exit(1 if result.get("crash") else 0)
