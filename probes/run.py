"""Run one small script on a base branch and on pull requests merged into it.

CASE names a file in probes/cases. Its comment header says what to compare:
    # title: ...
    # refs: main | 1510 | 1512+1518
CASE "cross" runs the pairs of cross.txt.
CASE can also be name@1510 to compare main with those pull requests instead.
sets.json names groups of pull requests in merge order.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

UPSTREAM = "https://github.com/TorchIO-project/torchio.git"
BASES = {"main": os.environ["MAIN_SHA"], "v1": os.environ["V1_SHA"]}
CASE, _, WANTED = os.environ["CASE"].partition("@")
ROOT = Path.cwd()
PROBES = Path(__file__).resolve().parent
REPO = ROOT / "repo"
TREES = ROOT / "trees"
OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)
SHARED = ROOT / "shared"
SHARED.mkdir(exist_ok=True)
SETS = json.loads((PROBES / "sets.json").read_text(encoding="utf-8"))
HIDDEN = ("GITHUB_", "ACTIONS_", "RUNNER_", "INPUT_")
ENV = {k: v for k, v in os.environ.items() if not k.startswith(HIDDEN)}


def sh(args, cwd=REPO, env=None, timeout=1500, check=False):
    try:
        proc = subprocess.run(
            args,
            cwd=cwd,
            env=env or ENV,
            timeout=timeout,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        code, text = proc.returncode, proc.stdout.decode(errors="replace")
    except subprocess.TimeoutExpired as error:
        text = (error.stdout or b"").decode(errors="replace")
        code, text = 124, f"{text}\nTIMEOUT after {timeout} s"
    with open(OUT / "commands.log", "a", encoding="utf-8") as log:
        log.write(f"$ {' '.join(map(str, args))}\n{text[-6000:]}\n[exit {code}]\n")
    if check and code:
        raise RuntimeError(f"{' '.join(map(str, args))}: {text[-2000:]}")
    return code, text


def git(*args, cwd=REPO, check=True):
    return sh(["git", *args], cwd=cwd, check=check)


def expand(label):
    """A label is a set from sets.json or pull requests joined by "+"."""
    tokens = []
    for token in SETS.get(label, label.split("+")):
        tokens += expand(token) if token in SETS else [token]
    return tokens


def build_tree(label, base, tree=None):
    """Check out the base and merge the pull requests of `label` into it.

    "1549p" merges PR 1549 and then applies probes/patches/1549.patch, a change
    suggested here. Conflicts are taken from the hand-resolved files in
    probes/resolved; without one the tree is not built.
    "1549t" applies probes/patches/1549-tests.patch, suggested tests.
    "1549-02f6165" merges that commit of PR 1549 and not its newest one.
    """
    tree = tree or TREES / label
    git("worktree", "add", "-q", "--detach", str(tree), base)
    if label in BASES:
        return tree, "", []
    notes = []
    for token in expand(label):
        number, _, commit = token.rstrip("pt").partition("-")
        git("fetch", "-q", "origin", f"+refs/pull/{number}/head:refs/pr/{number}")
        message = f"Merge PR {number}"
        code, _ = git(
            "merge", "--no-ff", "-m", message, commit or f"refs/pr/{number}", cwd=tree, check=False
        )
        if code:
            _, text = git("diff", "--name-only", "--diff-filter=U", cwd=tree)
            conflicts = text.split()
            for name in conflicts:
                found = [
                    folder / name
                    for folder in (
                        PROBES / "resolved" / label / number,
                        PROBES / "resolved" / "any" / number,
                    )
                    if (folder / name).exists()
                ]
                if not found:
                    return None, f"PR {number} conflicts in {', '.join(conflicts)}", notes
                shutil.copy(found[0], tree / name)
                git("add", name, cwd=tree)
            git("commit", "-q", "--no-edit", cwd=tree)
            notes.append(f"PR {number}: conflict resolved by hand in {', '.join(conflicts)}")
        if token.endswith("t"):
            git("apply", "--index", str(PROBES / "patches" / f"{number}-tests.patch"), cwd=tree)
            git("commit", "-q", "-m", f"Suggested tests for PR {number}", cwd=tree)
            notes.append(f"PR {number}: suggested tests added")
        if token.endswith("p"):
            patch = PROBES / "patches" / label / f"{number}.patch"
            if not patch.exists():
                patch = PROBES / "patches" / f"{number}.patch"
            git("apply", "--index", str(patch), cwd=tree)
            git("commit", "-q", "-m", f"Suggested change to PR {number}", cwd=tree)
            _, stat = git("diff", "--stat", "HEAD~1", cwd=tree)
            notes.append(f"PR {number}: suggested change applied, {stat.strip().splitlines()[-1].strip()}")
    last = PROBES / "patches" / f"{label}.patch"
    if label in SETS and last.exists():
        git("apply", "--index", str(last), cwd=tree)
        git("commit", "-q", "-m", "Adapt tests to the merged result", cwd=tree)
        _, names = git("diff", "--name-only", "HEAD~1", cwd=tree)
        notes.append(f"adapted to the merged result: {', '.join(names.split())}")
    return tree, "", notes


def title_of(ref):
    if ref in BASES:
        return ref
    tokens = expand(ref)
    names = [
        f"PR {t.rstrip('pt').replace('-', ' at commit ')}"
        + (" with the suggested change" if t.endswith("p") else "")
        + (" with the suggested tests" if t.endswith("t") else "")
        for t in tokens
    ]
    listed = ", ".join(names)
    return f"{len(tokens)} pull requests together: {listed}" if ref in SETS else listed


def main():
    script = PROBES / "cases" / f"{CASE}.py"
    text = script.read_text(encoding="utf-8")
    meta = dict(re.findall(r"^# (title|refs|python|setup): (.+)$", text, re.M))
    refs = [ref.strip() for ref in meta["refs"].split("|")]
    if WANTED:
        refs = [refs[0], WANTED]
        meta["title"] += f" ({title_of(WANTED)})"
    base = "v1" if refs[0] == "v1" else "main"

    sh(["git", "clone", "-q", UPSTREAM, str(REPO)], cwd=ROOT, check=True)
    git("config", "user.name", "triage")
    git("config", "user.email", "triage@example.invalid")
    git("checkout", "-q", "--detach", BASES[base])
    version = meta.get("python", "3.13")
    if base == "main":
        sync = ["uv", "sync", "--locked", "--no-default-groups", "--group", "test"]
        sh([*sync, "--python", version], check=True)
    else:
        sh(["uv", "venv", "--python", version], check=True)
        sh(["uv", "pip", "install", "-e", ".", "pytest"], check=True)
    python = REPO / ".venv" / "bin" / "python"
    if "setup" in meta:
        sh(["uv", "pip", "install", *meta["setup"].split()], check=True)

    summary = [f"## {meta['title']}", ""]
    results = {}
    for ref in refs:
        tree, problem, notes = build_tree(ref, BASES[base])
        if tree is None:
            output = problem
        else:
            work = ROOT / "work" / ref
            work.mkdir(parents=True)
            shutil.copy(script, work / "probe.py")
            shutil.copy(PROBES / "common.py", work / "common.py")
            env = ENV | {
                "PYTHONPATH": str(tree / "src"),
                "REF": ref,
                "SHARED": str(SHARED),
                "PATCHES": str(PROBES / "patches"),
            }
            code, output = sh([str(python), "probe.py"], cwd=work, env=env)
            if code:
                output += f"\n[exit code {code}]"
        if notes:
            output = "\n".join(notes) + "\n" + output
        results[ref] = output
        (OUT / f"{ref}.txt").write_text(output, encoding="utf-8")
        name = title_of(ref)
        print(f"\n===== {name} =====\n{output}", flush=True)
        shown = output if len(output) < 60000 else output[:60000] + "\n[cut]"
        summary += [f"### {name}", "", "```", shown.rstrip(), "```", ""]
    summary += [
        "<details><summary>The script</summary>",
        "",
        "```python",
        text.rstrip(),
        "```",
        "",
        "</details>",
    ]
    (OUT / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    report = "\n".join(summary) + "\n"
    (OUT / "summary.md").write_text(report, encoding="utf-8")
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(report)


def cross():
    """Do the tests of one pull request pass with the source of another?"""
    sh(["git", "clone", "-q", UPSTREAM, str(REPO)], cwd=ROOT, check=True)
    git("config", "user.name", "triage")
    git("config", "user.email", "triage@example.invalid")
    git("checkout", "-q", "--detach", BASES["main"])
    sync = ["uv", "sync", "--locked", "--no-default-groups", "--group", "test"]
    sh([*sync, "--python", "3.13"], check=True)
    python = REPO / ".venv" / "bin" / "python"
    summary = ["## The tests of one pull request on the source of another", ""]
    lines = (PROBES / "cross.txt").read_text(encoding="utf-8").splitlines()
    pairs = [line.split("|") for line in lines if line.strip() and line[0] != "#"]
    for index, (tests_of, source) in enumerate(pairs):
        tests_of, source = tests_of.strip(), source.strip()
        ref = f"refs/pr/{tests_of}"
        tree, problem, notes = build_tree(source, BASES["main"], TREES / str(index))
        if tree is None:
            summary.append(f"- tests of PR {tests_of} on {title_of(source)}: {problem}")
            continue
        git("fetch", "-q", "origin", f"+refs/pull/{tests_of}/head:{ref}")
        _, text = git("diff", "--name-only", f"{BASES['main']}...{ref}", "--", "tests")
        files = [f for f in text.split() if f.endswith(".py")]
        git("checkout", "-q", ref, "--", *files, cwd=tree)
        xml = OUT / f"cross-{index}.xml"
        env = ENV | {"PYTHONPATH": str(tree / "src")}
        run = [str(python), "-m", "pytest", "-q", "-p", "no:sugar", f"--junitxml={xml}"]
        code, text = sh([*run, *files], cwd=tree, env=env)
        cases = list(ET.parse(xml).getroot().iter("testcase")) if xml.exists() else []
        failed = [
            f"{c.get('name')}: {(bad.get('message') or '').splitlines()[0][:140]}"
            for c in cases
            for bad in [c.find("failure") if c.find("failure") is not None else c.find("error")]
            if bad is not None
        ]
        summary.append(
            f"- tests of PR {tests_of} ({', '.join(files)}) on {title_of(source)}:"
            f" {len(cases)} run, **{len(failed)} fail** (exit code {code})"
        )
        summary += [f"  - `{name}`" for name in failed[:40]]
        print("\n".join(summary[-1 - len(failed[:40]):]), flush=True)
    report = "\n".join(summary) + "\n"
    (OUT / "summary.md").write_text(report, encoding="utf-8")
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(report)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cross() if CASE == "cross" else main()
