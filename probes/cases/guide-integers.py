# title: The random transform in the custom transform guide: history after unbatch() and integer images
# refs: 1562 | 1562p
import re

from common import *

# The code is taken from the page itself.
page = Path(tio.__file__).resolve().parents[2] / "docs/how-to/custom-transform.md"
code = next(c for c in re.findall(r"```python\n(.*?)```", page.read_text(encoding="utf-8"), re.S) if "class Offset" in c)
space = {}
exec(code.split("\n\nsubjects = ")[0], space)
Offset = space["Offset"]

subjects = [tio.Subject(t1=tio.ScalarImage(torch.zeros(1, 4, 4, 4))) for _ in range(3)]
torch.manual_seed(0)
for index, subject in enumerate(Offset(0.5)(tio.SubjectsBatch.from_subjects(subjects)).unbatch()):
    added = round(subject.t1.data.mean().item(), 3)
    recorded = subject.applied_transforms[-1].params["offsets"]
    recorded = [round(v, 3) for v in (recorded if isinstance(recorded, list) else [recorded])]
    print(f"  subject {index}: {ok(recorded == [added])}, added {added}, its history says {recorded}")
image = torch.full((1, 4, 4, 4), 100, dtype=torch.int16)
changed = [Offset(0.5)(image).float().mean().item() for _ in range(5)]
print(f"  int16 image of 100, five runs: {ok(any(v != 100 for v in changed))}, {[round(v, 3) for v in changed]}")
