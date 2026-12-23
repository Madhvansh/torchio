# title: Resample("ct") on a subject whose images cover different parts of the body, version 1
# refs: v1
import warnings

import numpy as np
import torch
import torchio as tio

warnings.simplefilter("ignore")


def ball(spacing, start, stop):
    """A ball of radius 5 mm around (12, 12, 12) mm, in a box from start to stop (mm)."""
    axis = torch.arange(start, stop + spacing / 2, spacing, dtype=torch.float64)
    x, y, z = torch.meshgrid(axis, axis, axis, indexing="ij")
    inside = (x - 12) ** 2 + (y - 12) ** 2 + (z - 12) ** 2 < 25
    affine = np.diag([spacing, spacing, spacing, 1.0])
    affine[:3, 3] = start
    return tio.ScalarImage(tensor=inside.float()[None], affine=affine)


def measure(image):
    index = torch.nonzero(image.data[0] > 0.5).double().numpy()
    center = image.affine[:3, :3] @ index.mean(axis=0) + image.affine[:3, 3]
    volume = len(index) * abs(np.linalg.det(image.affine[:3, :3]))
    return f"center {center.round(1).tolist()} mm, volume {volume:.0f} mm3"


subject = tio.Subject(ct=ball(1.0, 0.0, 24.0), pet=ball(2.0, -4.0, 40.0))
print("torchio", tio.__version__)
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
