# title: Motion(axes=(0,)) with the seed of an older run: the same result as on main?
# refs: main | 1485 | 1485p
import os

from common import *

batch = tio.SubjectsBatch.from_subjects(
    [tio.Subject(t1=tio.ScalarImage(smooth_image((16, 16, 16), seed=i))) for i in range(3)]
)
options = {} if os.environ["REF"] == "main" else {"axes": (0,)}
torch.manual_seed(0)
out = tio.Motion(degrees=(-10, 10), translation=(-5, 5), **options)(batch).images["t1"].data
path = Path(os.environ["SHARED"]) / "motion-seed.pt"
if os.environ["REF"] == "main":
    torch.save(out, path)
    print("saved")
else:
    before = torch.load(path)
    print("\nsame as on main, subject by subject:", [torch.allclose(a, b, atol=1e-2) for a, b in zip(out, before)])
