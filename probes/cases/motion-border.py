# title: Motion and Affine at the border of the image, and the default of Motion
# refs: main | 1507 | 1566+1507
import os

from common import *
from torchio.transforms.intensity import motion

flat = torch.full((1, 1, 8, 8, 8), 100.0)
moved = motion._apply_rigid_transform(flat, torch.zeros(1, 3), torch.tensor([[0.25, 0.0, 0.0]]))
affine = tio.Affine(translation=(0.25, 0, 0))(tio.ScalarImage(flat[0]))
print("\nAn image of 100 everywhere, moved by a quarter of a voxel along the first axis:")
print("   first two planes, Motion step:", [round(v, 1) for v in moved[0, 0, :2, 4, 4].tolist()], " last two:", [round(v, 1) for v in moved[0, 0, -2:, 4, 4].tolist()])
print("   first two planes, Affine:     ", [round(v, 1) for v in affine.data[0, :2, 4, 4].tolist()], " last two:", [round(v, 1) for v in affine.data[0, -2:, 4, 4].tolist()])
print(f"   darkest voxel of the whole image: Motion step {moved.min():.1f}, Affine {affine.data.min():.1f}")
image = tio.ScalarImage(smooth_image((16, 16, 16)))
runs = [tio.Motion()(image).data for _ in range(3)]
print("   Motion() without arguments gives the same result three times:", all(torch.equal(runs[0], r) for r in runs))
if os.environ["REF"] == "main":
    torch.save(runs[0], Path(os.environ["SHARED"]) / "motion.pt")
else:
    before = torch.load(Path(os.environ["SHARED"]) / "motion.pt")
    print("   and the same result as on main:", torch.allclose(runs[0], before, atol=1e-2))
