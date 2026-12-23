"""Merge a group of pull requests and run upstream's own checks on the result.

CASE is "label@step+step". Labels are those of probes/run.py. Steps:
    lock    refresh uv.lock after the merge
    newest  move every locked package to its newest release
    suite   the test suite on Python 3.13
    nomonai the test suite on Python 3.14 without the tests of the MONAI adapter
    full    the test suite on 3.10 and 3.14, format, lint, types, docs
    prek    the pre-commit hooks on all files
"""

import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

LABEL, _, STEPS = os.environ["CASE"].partition("@")
os.environ["CASE"] = "suite"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import run  # noqa: E402

ROOT, OUT, REPO, ENV = run.ROOT, run.OUT, run.REPO, run.ENV
TREE = ROOT / "tree"
ON_V1 = LABEL.rstrip("p") in ("v1", "v1set", "1445", "1558")
result = {"label": LABEL, "steps": STEPS}


def tox(version, name, posargs=()):
    env = ENV | {
        "UV_PYTHON": version,
        "UV_PROJECT_ENVIRONMENT": str(ROOT / f"dev-{version}"),
    }
    args = ["uv", "run", "--locked", "--only-group", "dev", "tox"]
    if ON_V1:
        args = ["uvx", "--python", version, "--with", "tox-uv", "tox"]
    args += ["--workdir", str(ROOT / f"tox-{version}"), "-e", name]
    return run.sh([*args, *(["--", *posargs] if posargs else [])], cwd=TREE, env=env, timeout=1700)


def suite(version):
    xml = OUT / f"suite-{version}.xml"
    name = "pytest" if ON_V1 else "test"
    extra = ["--ignore=tests/test_monai_adapter.py"] if "nomonai" in STEPS else []
    options = ["-m", "not slow", f"--junitxml={xml.as_posix()}", *extra]
    code, text = tox(version, name, options)
    (OUT / f"suite-{version}.log").write_text(text, encoding="utf-8")
    cases = list(ET.parse(xml).getroot().iter("testcase")) if xml.exists() else []
    failed = {}
    for case in cases:
        for kind in ("failure", "error"):
            node = case.find(kind)
            if node is not None:
                message = (node.get("message") or "").splitlines() or [""]
                failed[f"{case.get('classname')}::{case.get('name')}"] = message[0][:220]
    data = {
        "exit": code,
        "run": len(cases),
        "skipped": sum(c.find("skipped") is not None for c in cases),
        "failed": failed,
    }
    if code and not failed:
        data["tail"] = text[-2500:]
    return data


def check(version, name, posargs=()):
    code, text = tox(version, name, posargs)
    (OUT / f"{name}.log").write_text(text, encoding="utf-8")
    return {"exit": code, "tail": text[-1800:] if code else ""}


def main():
    run.sh(["git", "clone", "-q", run.UPSTREAM, str(REPO)], cwd=ROOT, check=True)
    run.git("config", "user.name", "triage")
    run.git("config", "user.email", "triage@example.invalid")
    base = "v1" if ON_V1 else "main"
    label = LABEL if LABEL not in ("main", "v1") else base
    tree, problem, notes = run.build_tree(label, run.BASES[base], TREE)
    result["notes"] = notes
    if tree is None:
        result["problem"] = problem
        return
    _, stat = run.git("diff", "--shortstat", run.BASES[base], cwd=TREE)
    result["changes"] = stat.strip()
    steps = STEPS.split("+")
    if "lock" in steps or "newest" in steps:
        args = ["uv", "lock"] + (["--upgrade"] if "newest" in steps else [])
        code, text = run.sh(args, cwd=TREE)
        result["lock"] = {"exit": code, "tail": text[-3500:]}
    result["suite"] = {}
    versions = ["3.10", "3.14"] if "full" in steps else ["3.13"] if "suite" in steps else []
    versions = ["3.14"] if "nomonai" in steps else versions
    for version in versions:
        result["suite"][version] = suite(version)
        save()
    if "full" in steps:
        names = ["format", "lint", "types"] + (["docs-test", "docs-build"] if base == "main" else [])
        result["checks"] = {}
        for name in names:
            result["checks"][name] = check("3.14", name)
            save()
    if "prek" in steps:
        code, text = tox("3.13", "prek")
        (OUT / "prek.log").write_text(text, encoding="utf-8")
        _, changed = run.git("diff", "--name-only", cwd=TREE)
        result["prek"] = {"exit": code, "tail": text[-3500:], "files it changes": changed.split()}


def save():
    (OUT / "result.json").write_text(json.dumps(result, indent=1), encoding="utf-8")


def summary():
    lines = [f"## {run.title_of(LABEL)}", "", f"Steps: {STEPS}. {result.get('changes', '')}"]
    lines += [f"- {note}" for note in result.get("notes", [])]
    if "problem" in result:
        lines.append(f"- **not tested:** {result['problem']}")
    if "lock" in result:
        lines += [f"- uv lock: exit code {result['lock']['exit']}", "", "```", result["lock"]["tail"], "```", ""]
    for version, data in result.get("suite", {}).items():
        state = "pass" if data["exit"] == 0 and data["run"] else "FAIL"
        lines.append(
            f"- test suite, Python {version}: **{state}**, {data['run']} run,"
            f" {data['skipped']} skipped, {len(data['failed'])} failing"
        )
        lines += [f"  - `{k}`: {v}" for k, v in list(data["failed"].items())[:30]]
        if data.get("tail"):
            lines += ["", "```", data["tail"], "```", ""]
    for name, data in result.get("checks", {}).items():
        lines.append(f"- {name}: {'pass' if data['exit'] == 0 else 'FAIL'}")
        if data["exit"]:
            lines += ["", "```", data["tail"][-1200:], "```", ""]
    if "prek" in result:
        lines += [
            f"- pre-commit hooks: exit code {result['prek']['exit']}, files changed: {len(result['prek']['files it changes'])}",
            *[f"  - {name}" for name in result["prek"]["files it changes"]],
            "",
            "```",
            result["prek"]["tail"],
            "```",
        ]
    if "crash" in result:
        lines.append(f"- **script error**: {result['crash'][:800]}")
    text = "\n".join(lines) + "\n"
    (OUT / "summary.md").write_text(text, encoding="utf-8")
    print(text)
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(text)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except Exception as error:  # noqa: BLE001
        result["crash"] = repr(error)
    save()
    summary()
    sys.exit(1 if "crash" in result else 0)
