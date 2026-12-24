# title: The suggested tests for 1518 and 1549, before and after the commits of 24 December
# refs: 1518-d036b97 | 1518 | 1549-02f6165 | 1549
import os
import subprocess
import sys
from pathlib import Path

tree = Path(os.environ["PYTHONPATH"]).parent
number = os.environ["REF"].partition("-")[0]
patch = Path(os.environ["PATCHES"]) / f"{number}-tests.patch"
subprocess.run(["git", "apply", str(patch)], cwd=tree, check=True)
new = [
    line.split("def ")[1].split("(")[0]
    for line in patch.read_text(encoding="utf-8").splitlines()
    if line.startswith("+    def test_")
]
files = {
    line.removeprefix("+++ b/")
    for line in patch.read_text(encoding="utf-8").splitlines()
    if line.startswith("+++ b/")
}
print("new tests:", ", ".join(sorted(set(new))), flush=True)
command = [sys.executable, "-m", "pytest", "-p", "no:sugar", "-q", "-rfE", "--tb=line"]
sys.stdout.flush()
subprocess.run([*command, *sorted(files)], cwd=tree)
