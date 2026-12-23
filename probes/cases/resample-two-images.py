# title: Resample("t1") on a subject whose images have different voxel sizes
# refs: main | ready
import numpy as np
import SimpleITK as sitk
import torch
import torchio as tio

SIDE = 24.0  # mm


def ball(spacing):
    """A ball of radius 5 mm around the point (12, 12, 12) mm."""
    size = round(SIDE / spacing) + 1
    axis = torch.arange(size) * float(spacing)
    x, y, z = torch.meshgrid(axis, axis, axis, indexing="ij")
    inside = (x - 12) ** 2 + (y - 12) ** 2 + (z - 12) ** 2 < 25
    affine = np.diag([spacing, spacing, spacing, 1.0])
    return tio.ScalarImage(inside.float()[None], affine=affine)


def measure(image):
    """Where is the ball, and how large is it?"""
    affine = image.affine.numpy()
    index = torch.nonzero(image.data[0] > 0.5).double().numpy()
    if not len(index):
        return "no ball left"
    center = affine[:3, :3] @ index.mean(axis=0) + affine[:3, 3]
    volume = len(index) * abs(np.linalg.det(affine[:3, :3]))
    return f"center {center.round(1).tolist()} mm, volume {volume:.0f} mm3, {tuple(image.spatial_shape)} voxels"


t1, t2 = ball(1), ball(2)
subject = tio.Subject(t1=t1, t2=t2)
print("before")
print("  t1, 1 mm voxels:", measure(subject.t1))
print("  t2, 2 mm voxels:", measure(subject.t2))
for label, transform in (
    ('tio.Resample("t1")', tio.Resample("t1")),
    ("tio.Resample(1.5)", tio.Resample(1.5)),
):
    out = transform(subject)
    print(f"after {label}")
    print("  t1:", measure(out.t1))
    print("  t2:", measure(out.t2))
out = tio.Resample("t1", include=["t2"])(subject)
print('after tio.Resample("t1", include=["t2"])')
print("  t2:", measure(out.t2))


def to_sitk(image):
    volume = sitk.GetImageFromArray(image.data[0].numpy().T)
    volume.SetSpacing([float(s) for s in image.spacing])
    return volume


want = sitk.Resample(to_sitk(t2), to_sitk(t1), sitk.Transform(), sitk.sitkLinear, 0.0)
want = tio.ScalarImage(torch.as_tensor(sitk.GetArrayFromImage(want).T.copy())[None], affine=t1.affine)
print("SimpleITK, t2 to the grid of t1")
print("  t2:", measure(want))

print("\nA batch of the same ball stored with 1 mm and with 2 mm voxels, 25 voxels each:")
wide = ball(2)
data = torch.zeros(1, 25, 25, 25)
data[:, :13, :13, :13] = wide.data
batch = tio.SubjectsBatch.from_subjects(
    [tio.Subject(t1=t1), tio.Subject(t1=tio.ScalarImage(data, affine=wide.affine))]
)
for index, one in enumerate(tio.Resample(1.5)(batch).unbatch()):
    print(f"  subject {index} after tio.Resample(1.5):", measure(one.t1))
