"""Run one small script on a base branch and on pull requests merged into it.

CASE names a file in probes/cases. Its comment header says what to compare:
    # title: ...
    # refs: main | 1510 | 1512+1518
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

UPSTREAM = "https://github.com/TorchIO-project/torchio.git"
BASES = {"main": os.environ["MAIN_SHA"], "v1": os.environ["V1_SHA"]}
CASE = os.environ["CASE"]
ROOT = Path.cwd()
PROBES = Path(__file__).resolve().parent
REPO = ROOT / "repo"
TREES = ROOT / "trees"
OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)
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


def build_tree(label, base):
    """Check out the base and merge the pull requests of `label` into it."""
    tree = TREES / label
    git("worktree", "add", "-q", "--detach", str(tree), base)
    if label in BASES:
        return tree, ""
    for number in label.split("+"):
        git("fetch", "-q", "origin", f"+refs/pull/{number}/head:refs/pr/{number}")
        message = f"Merge PR {number}"
        code, _ = git(
            "merge", "--no-ff", "-m", message, f"refs/pr/{number}", cwd=tree, check=False
        )
        if code == 0:
            continue
        _, text = git("diff", "--name-only", "--diff-filter=U", cwd=tree)
        conflicts = text.split()
        resolved = PROBES / "resolved" / label / number
        for name in conflicts:
            if not (resolved / name).exists():
                return None, f"PR {number} conflicts in {', '.join(conflicts)}"
            shutil.copy(resolved / name, tree / name)
            git("add", name, cwd=tree)
        git("commit", "-q", "--no-edit", cwd=tree)
        print(f"{label}: PR {number} merged with a hand-resolved {conflicts}")
    return tree, ""


def main():
    script = PROBES / "cases" / f"{CASE}.py"
    text = script.read_text(encoding="utf-8")
    meta = dict(re.findall(r"^# (title|refs|python|setup): (.+)$", text, re.M))
    refs = [ref.strip() for ref in meta["refs"].split("|")]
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
        tree, problem = build_tree(ref, BASES[base])
        if tree is None:
            output = problem
        else:
            work = ROOT / "work" / ref
            work.mkdir(parents=True)
            shutil.copy(script, work / "probe.py")
            shutil.copy(PROBES / "common.py", work / "common.py")
            env = ENV | {"PYTHONPATH": str(tree / "src"), "REF": ref}
            code, output = sh([str(python), "probe.py"], cwd=work, env=env)
            if code:
                output += f"\n[exit code {code}]"
        results[ref] = output
        (OUT / f"{ref}.txt").write_text(output, encoding="utf-8")
        name = ref if ref in BASES else "PR " + " + PR ".join(ref.split("+"))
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


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
