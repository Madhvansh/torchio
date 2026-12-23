# title: Resample("ct") on a subject whose images cover different parts of the body
# refs: main | ready | everything
import numpy as np
import SimpleITK as sitk
import torch
import torchio as tio


def ball(spacing, start, stop):
    """A ball of radius 5 mm around (12, 12, 12) mm, in a box from start to stop (mm)."""
    axis = torch.arange(start, stop + spacing / 2, spacing, dtype=torch.float64)
    x, y, z = torch.meshgrid(axis, axis, axis, indexing="ij")
    inside = (x - 12) ** 2 + (y - 12) ** 2 + (z - 12) ** 2 < 25
    affine = np.diag([spacing, spacing, spacing, 1.0])
    affine[:3, 3] = start
    return tio.ScalarImage(inside.float()[None], affine=affine)


def measure(image):
    """Where is the ball, and how large is it?"""
    affine = image.affine.numpy()
    index = torch.nonzero(image.data[0] > 0.5).double().numpy()
    if not len(index):
        return "no ball left"
    center = affine[:3, :3] @ index.mean(axis=0) + affine[:3, 3]
    volume = len(index) * abs(np.linalg.det(affine[:3, :3]))
    return f"center {center.round(1).tolist()} mm, volume {volume:.0f} mm3"


ct = ball(1.0, 0.0, 24.0)
pet = ball(2.0, -4.0, 40.0)
subject = tio.Subject(ct=ct, pet=pet)
print("The same ball in two images. Before:")
print("  ct,  1 mm voxels, box from  0 to 24 mm:", measure(subject.ct))
print("  pet, 2 mm voxels, box from -4 to 40 mm:", measure(subject.pet))
for label, transform in (
    ('tio.Resample("ct")', tio.Resample("ct")),
    ("tio.Resample(1.5)", tio.Resample(1.5)),
):
    out = transform(subject)
    print(f"After {label}:")
    print("  ct: ", measure(out.ct))
    print("  pet:", measure(out.pet))
out = tio.Resample("ct", include=["pet"])(subject)
print('After tio.Resample("ct", include=["pet"]), so with one image only:')
print("  pet:", measure(out.pet))


def to_sitk(image):
    volume = sitk.GetImageFromArray(image.data[0].numpy().T)
    volume.SetSpacing([float(s) for s in image.spacing])
    volume.SetOrigin([float(o) for o in image.origin])
    return volume


want = sitk.Resample(to_sitk(pet), to_sitk(ct), sitk.Transform(), sitk.sitkLinear, 0.0)
want = torch.as_tensor(sitk.GetArrayFromImage(want).T.copy())[None]
print("The same step with SimpleITK:")
print("  pet:", measure(tio.ScalarImage(want, affine=ct.affine)))

print("\nA batch of two subjects, the ball in 25 x 25 x 25 voxels of 1 mm and of 2 mm:")
batch = tio.SubjectsBatch.from_subjects(
    [tio.Subject(ct=ball(1.0, 0.0, 24.0)), tio.Subject(ct=ball(2.0, 0.0, 48.0))]
)
for index, one in enumerate(batch.unbatch()):
    print(f"  subject {index} before:                  ", measure(one.ct))
for index, one in enumerate(tio.Resample(1.5)(batch).unbatch()):
    print(f"  subject {index} after tio.Resample(1.5): ", measure(one.ct))
try:
    tio.Affine(degrees=10)(batch)
except RuntimeError as error:
    print("  tio.Affine(degrees=10) on the same batch refuses:", str(error)[:95])
