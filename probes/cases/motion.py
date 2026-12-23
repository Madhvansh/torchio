# title: Motion: 2D images, direction of the movement, repeatability
# refs: main | 1485 | 1485p | 1507 | all
from torchio.transforms.intensity import motion as module

from common import *

print("\nOne-slice images, 30 seeds each. How many calls fail?")
for shape in ((1, 32, 32, 1), (1, 32, 1, 32), (1, 1, 32, 32), (1, 32, 32, 2)):
    messages = []
    for seed in range(30):
        torch.manual_seed(seed)
        try:
            tio.Motion()(torch.rand(shape))
        except Exception as error:  # noqa: BLE001
            messages.append(f"{type(error).__name__}: {str(error)[:95]}")
    print(f"  shape {shape}: {len(messages)} of 30 fail {set(messages) or ''}")

print("\nThe rigid step against Affine with the same numbers (identity affine, 1 mm):")
for shape, degrees, translation in (
    ((20, 20, 20), (0, 0, 0), (3, 0, 0)),
    ((20, 20, 20), (0, 0, 0), (0, 0, 3)),
    ((20, 20, 20), (15, 0, 0), (0, 0, 0)),
    ((20, 20, 20), (0, 0, 15), (0, 0, 0)),
    ((24, 20, 12), (0, 0, 15), (0, 0, 0)),
    ((24, 20, 12), (10, -5, 15), (1, 2, -1)),
):

    def run(shape=shape, degrees=degrees, translation=translation):
        x = coordinates_image(shape)
        got = module._apply_rigid_transform(
            x[None],
            torch.tensor([degrees], dtype=torch.float32),
            torch.tensor([translation], dtype=torch.float32),
        )[0]
        want = tio.Affine(degrees=degrees, translation=translation, default_pad_value=0.0)(x)
        center = tuple(slice(s // 2 - 2, s // 2 + 3) for s in shape)
        error = (got - want)[(slice(None), *center)].abs().max().item()
        return f"{ok(error < 0.02)}, reads {error:.2f} voxels away from where Affine reads"

    attempt(f"  shape {shape}, degrees {degrees}, translation {translation}", run)

print("\nBatch, history and repeatability:")
torch.manual_seed(0)
subjects = [
    tio.Subject(t1=tio.ScalarImage(torch.rand(2, 16, 16, 16)), age=i) for i in range(3)
]
batch = tio.SubjectsBatch.from_subjects(subjects)
torch.manual_seed(5)
one = tio.Motion()(batch)
torch.manual_seed(5)
two = tio.Motion()(batch)
print("  same seed, same result:", torch.equal(one.t1.data, two.t1.data))
split = one.unbatch()
print("  history per subject:", [sorted(s.applied_transforms[-1].params) for s in split][:1])
torch.manual_seed(0)
half = tio.Motion(p=0.5)(batch)
kept = [torch.equal(half.t1.data[i], batch.t1.data[i]) for i in range(3)]
print("  p=0.5 leaves some subjects exactly alone:", kept)
