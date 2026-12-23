# title: Single slices in version 1: mask and image after Affine, and ElasticDeformation
# refs: v1
import warnings

import numpy as np
import torch
import torchio as tio

warnings.simplefilter("ignore")
print(f"torchio {tio.__version__}")
generator = torch.Generator().manual_seed(0)
coarse = torch.rand(1, 1, 5, 5, 5, generator=generator)


def smooth(shape):
    fine = torch.nn.functional.interpolate(coarse, size=shape, mode="trilinear", align_corners=True)[0]
    return fine * 900 + 100


print("\nA sagittal slice of 3 mm, moved out of its plane by Affine(translation=(x, 0, 0)).")
print("Share of voxels that still hold content, image and mask:")
affine = np.array([[0, 0, 3.0, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]])
image = smooth((24, 20, 1))
subject = tio.Subject(
    t1=tio.ScalarImage(tensor=image, affine=affine),
    seg=tio.LabelMap(tensor=(image > 500).float() + 1, affine=affine),
)
for x in (0.0, 1.0, 2.0, 5.0):
    out = tio.Affine(scales=1, degrees=0, translation=(x, 0, 0), default_pad_value=-50, default_pad_label=0)(subject)
    t1, seg = (100 * (out[n].data > 0).double().mean().item() for n in ("t1", "seg"))
    print(f"  x = {x} mm: image {t1:.0f}% mask {seg:.0f}%")

print("\nRandomElasticDeformation(max_displacement=6) on an axial slice of 1 mm, five runs")
image = smooth((32, 32, 1))
subject = tio.Subject(t1=tio.ScalarImage(tensor=image))
for seed in range(5):
    torch.manual_seed(seed)
    out = tio.RandomElasticDeformation(max_displacement=6)(subject).t1.data
    print(f"  seed {seed}: largest change {(out - image).abs().max().item():.1f}, voxels that change by more than 1: {100 * ((out - image).abs() > 1).double().mean().item():.0f}%")
