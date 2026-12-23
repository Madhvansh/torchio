# title: Order of the affine and the elastic part in version 1 (issue 1491)
# refs: v1
import warnings

import numpy as np
import torch
import torchio as tio
from torchio.transforms.augmentation.spatial.random_affine_elastic_deformation import (
    AffineElasticDeformation,
)

warnings.simplefilter("ignore")
print(f"torchio {tio.__version__}")

size = 32
axis = torch.arange(size, dtype=torch.float32)
positions = torch.stack(torch.meshgrid(axis, axis, axis, indexing="ij"))
image = tio.ScalarImage(tensor=positions)

turn = dict(scales=(1.0, 1.0, 1.0), degrees=(0.0, 0.0, 30.0), translation=(0.0, 0.0, 0.0))
points = np.random.default_rng(0).uniform(-3, 3, (7, 7, 7, 3))
bend = dict(control_points=points, max_displacement=(3.0, 3.0, 3.0))
affine = tio.Affine(**turn)
elastic = tio.ElasticDeformation(**bend)
in_two_steps = {
    "affine, then elastic": elastic(affine(image)).data,
    "elastic, then affine": affine(elastic(image)).data,
}

print("\nThe image holds its own voxel positions, so the output shows where it was read.")
print("Largest distance to the same two transforms applied one after the other, in voxels")
print("(voxels read at least 4 voxels away from the border):")
for affine_first in (True, False):
    combined = AffineElasticDeformation(
        affine_first=affine_first, affine_params=turn, elastic_params=bend
    )(image).data
    for name, reference in in_two_steps.items():
        inside = torch.ones(size, size, size, dtype=torch.bool)
        for read in (combined, *in_two_steps.values()):
            inside &= ((read > 4) & (read < size - 5)).all(dim=0)
        gap = (combined - reference).norm(dim=0)[inside]
        print(
            f"  affine_first={affine_first!s:5} against {name}:"
            f" largest {gap.max():.2f}, mean {gap.mean():.2f} ({inside.sum()} voxels)"
        )
