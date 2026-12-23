# title: Affine and elastic together: is the documented order applied? (issue 1491)
# refs: main | 1498 | 1536 | ready
from common import *

# The voxel axes are the world axes here, so that only the order is tested.
shape = (24, 20, 16)
affine = make_affine(spacing=(1.0, 1.5, 2.0))
degrees, translation, scales = (12, -8, 20), (2.0, -1.5, 1.0), (1.1, 0.95, 1.05)

generator = torch.Generator().manual_seed(3)
control = (torch.rand(7, 7, 7, 3, generator=generator) - 0.5) * 6.0  # mm
control[[0, -1]] = 0
control[:, [0, -1]] = 0
control[:, :, [0, -1]] = 0

moved = rigid(affine, shape, degrees, translation, scales)
affine_part = sitk_transform(np.linalg.inv(moved))


def displacement_field():
    """The control points as a coarse SimpleITK displacement field.

    SimpleITK interpolates between the 7 x 7 x 7 points itself, so the field is
    exact at any position and not only at voxel centers.
    """
    values = control.permute(3, 0, 1, 2).double().numpy().copy()
    values[:2] *= -1  # RAS to LPS
    steps = (np.array(shape) - 1) / (np.array(control.shape[:3]) - 1)
    lattice = affine @ np.diag([*steps, 1.0])
    field = sitk.Compose(*[to_sitk(component, lattice) for component in values])
    return sitk.DisplacementFieldTransform(sitk.Cast(field, sitk.sitkVectorFloat64))


def composite(affine_first):
    """SimpleITK applies the transform that was added last first, output to input."""
    result = sitk.CompositeTransform(3)
    if affine_first:  # content: affine, then elastic. Sampling: elastic, then affine.
        result.AddTransform(affine_part)
        result.AddTransform(displacement_field())
    else:
        result.AddTransform(displacement_field())
        result.AddTransform(affine_part)
    return result


position = coordinates_image(shape)
image = smooth_image(shape)
limits = np.array(shape).reshape(3, 1, 1, 1) - 1
print("\nThe image holds its own voxel positions, so the output shows where it was read.")
print("Reference: the same two transforms composed in SimpleITK.")
for affine_first in (True, False):
    common = dict(
        degrees=degrees,
        translation=translation,
        scales=scales,
        control_points=control,
        affine_first=affine_first,
        default_pad_value=0.0,
    )
    reference = composite(affine_first)
    want = np.stack([sitk_resample(c, affine, moved=reference, fill=-1e6) for c in position])
    inside = ((want > 0.5) & (want < limits - 0.5)).all(axis=0)
    out = tio.Spatial(**common)(
        tio.Subject(
            position=tio.ScalarImage(position, affine=affine),
            image=tio.ScalarImage(image, affine=affine),
        )
    )
    error = np.linalg.norm(out.position.data.numpy() - want, axis=0)[inside]
    want_image = sitk_resample(image[0], affine, moved=reference)
    difference = np.abs(out.image.data[0].numpy() - want_image)[inside]
    print(
        f"  affine_first={affine_first!s:5}: reading position off by"
        f" {error.max():.3f} voxels at most, {error.mean():.3f} on average;"
        f" intensity off by {difference.max():.2f} of 900: {ok(error.max() < 0.02)}"
    )

print("\nThe same by applying two separate TorchIO transforms one after the other")
print("(two interpolations, so small differences are expected):")
smooth = tio.Subject(image=tio.ScalarImage(image, affine=affine))
steps = {
    "affine": tio.Affine(degrees=degrees, translation=translation, scales=scales),
    "elastic": tio.ElasticDeformation(control_points=control),
}
for affine_first in (True, False):
    order = ["affine", "elastic"] if affine_first else ["elastic", "affine"]
    two = steps[order[1]](steps[order[0]](smooth)).image.data
    one = tio.Spatial(
        degrees=degrees,
        translation=translation,
        scales=scales,
        control_points=control,
        affine_first=affine_first,
    )(smooth).image.data
    core = (slice(None), slice(6, -6), slice(5, -5), slice(4, -4))
    difference = (two - one)[core].abs()
    print(f"  affine_first={affine_first!s:5}: mean {difference.mean():.2f}, largest {difference.max():.2f}")

print("\nBatch of two, and a label map:")
torch.manual_seed(0)
batch = tio.SubjectsBatch.from_subjects([smooth, smooth])
for affine_first in (True, False):
    transform = tio.Spatial(
        degrees=degrees,
        translation=translation,
        scales=scales,
        control_points=control,
        affine_first=affine_first,
    )
    alone, together = transform(smooth).image.data, transform(batch).image.data
    difference = max((together[i] - alone).abs().max().item() for i in range(2))
    print(f"  affine_first={affine_first!s:5}: batch against single {difference:.4f}")

print("\nUndo (elastic part is only approximately invertible):")
for affine_first in (True, False):
    out = tio.Spatial(
        degrees=degrees, control_points=control, affine_first=affine_first
    )(smooth)
    back = out.apply_inverse_transform().image.data
    core = (slice(None), slice(6, -6), slice(5, -5), slice(4, -4))
    difference = (back - image)[core].abs()
    print(f"  affine_first={affine_first!s:5}: mean error {difference.mean():.2f} of 900")
