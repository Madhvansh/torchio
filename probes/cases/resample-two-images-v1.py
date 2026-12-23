# title: Resample("t1") on a subject whose images have different voxel sizes, version 1
# refs: v1
import warnings

import numpy as np
import torch
import torchio as tio

warnings.simplefilter("ignore")


def ball(spacing):
    """A ball of radius 5 mm around the point (12, 12, 12) mm."""
    size = round(24 / spacing) + 1
    axis = torch.arange(size) * float(spacing)
    x, y, z = torch.meshgrid(axis, axis, axis, indexing="ij")
    inside = (x - 12) ** 2 + (y - 12) ** 2 + (z - 12) ** 2 < 25
    affine = np.diag([spacing, spacing, spacing, 1.0])
    return tio.ScalarImage(tensor=inside.float()[None], affine=affine)


def measure(image):
    index = torch.nonzero(image.data[0] > 0.5).double().numpy()
    center = image.affine[:3, :3] @ index.mean(axis=0) + image.affine[:3, 3]
    volume = len(index) * abs(np.linalg.det(image.affine[:3, :3]))
    return f"center {center.round(1).tolist()} mm, volume {volume:.0f} mm3, {tuple(image.spatial_shape)} voxels"


subject = tio.Subject(t1=ball(1), t2=ball(2))
print("torchio", tio.__version__)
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
