# title: Resample on a subject whose images have different grids, compared with SimpleITK
# refs: main | 1580 | 1580p
"""Two oblique images of the same head-like content, stored on different grids."""

import itertools
import resource
import time

from common import *

CT = make_affine((1.0, 1.0, 1.5), degrees=(5, -10, 20), origin=(-20.0, -14.0, 3.0))
PET = make_affine((2.0, 2.5, 3.0), degrees=(-8, 4, -15), origin=(-31.0, -20.0, -9.0))
CT_SHAPE, PET_SHAPE = (30, 32, 24), (26, 22, 18)
OUT = make_affine((1.7, 1.3, 2.1), degrees=(12, 9, 3), origin=(-25.0, -12.0, 1.0))
OUT_SHAPE = (21, 28, 19)


def subject(name="pet", image=tio.ScalarImage, data=None):
    data = smooth_image(PET_SHAPE, seed=2) if data is None else data
    ct = tio.ScalarImage(smooth_image(CT_SHAPE, seed=1), affine=CT)
    return tio.Subject(**{"ct": ct, name: image(data, affine=PET)})


def source_index(out_shape, out_affine):
    """Where each output voxel lies in the second image, in its voxels."""
    index = np.stack(np.meshgrid(*[np.arange(s) for s in out_shape], indexing="ij"), axis=-1)
    points = np.c_[index.reshape(-1, 3), np.ones(np.prod(out_shape))]
    mapped = points @ (np.linalg.inv(PET) @ out_affine).T
    return mapped[:, :3].reshape(*out_shape, 3)


print("1. The second image, voxel by voxel against SimpleITK (intensities 100 to 1000)")
fine = tio.Resample(1.5)(tio.Subject(ct=subject().ct)).ct
targets = {
    'Resample("ct")': ("ct", CT_SHAPE, CT),
    "Resample((shape, affine))": ((OUT_SHAPE, OUT), OUT_SHAPE, OUT),
    "Resample(1.5)": (1.5, tuple(fine.spatial_shape), fine.affine.numpy()),
}
for name, (target, shape, affine) in targets.items():
    where = source_index(shape, affine)
    last = np.array(PET_SHAPE) - 1
    inside = ((where >= 0) & (where <= last)).all(axis=-1)
    outside = ((where < -1) | (where > last + 1)).any(axis=-1)
    for mode, order in (("linear", 1), ("nearest", 0)):
        got = tio.Resample(target, image_interpolation=mode, default_pad_value=0)(subject()).pet
        want = sitk_resample(subject().pet.data[0].numpy(), PET, shape, affine, order=order)
        if tuple(got.spatial_shape) != tuple(shape):
            print(f"  {name}, {mode}: shape {tuple(got.spatial_shape)}, expected {tuple(shape)}")
            continue
        difference = np.abs(got.data[0].numpy() - want)
        same_place = np.allclose(got.affine.numpy(), affine, atol=1e-4)
        off = (difference[inside] > 0.5).mean()
        print(
            f"  {name}, {mode}: {ok(off < 0.002 and same_place)}, largest difference"
            f" {difference[inside].max():.3f} in {inside.sum()} voxels inside,"
            f" {off:.1%} off by more than 0.5; fill value right in {outside.sum()} outside:"
            f" {ok(difference[outside].max(initial=0) < 1e-3)}"
        )

print("\n2. Both images at once against the second image alone (include=[...])")
one_hot = torch.stack([(smooth_image(PET_SHAPE, seed=s)[0] > 550).float() for s in (3, 4)])
integers = (smooth_image(PET_SHAPE, seed=5) // 200).to(torch.uint8)
cases = {
    "scalar, linear": ({}, "pet", tio.ScalarImage, None),
    "scalar, nearest": ({"image_interpolation": "nearest"}, "pet", tio.ScalarImage, None),
    "scalar, cubic": ({"image_interpolation": "cubic"}, "pet", tio.ScalarImage, None),
    "scalar, antialias": ({"antialias": True}, "pet", tio.ScalarImage, None),
    "scalar, fill with the mean": ({"default_pad_value": "mean"}, "pet", tio.ScalarImage, None),
    "scalar, four channels": ({}, "pet", tio.ScalarImage, smooth_image(PET_SHAPE, 6, 4)),
    "labels, nearest": ({}, "seg", tio.LabelMap, integers),
    "labels, label": ({"label_interpolation": "label"}, "seg", tio.LabelMap, integers),
    "labels, label, one-hot": ({"label_interpolation": "label"}, "seg", tio.LabelMap, one_hot),
}
coarse = tio.Resample(4.0)(tio.Subject(ct=subject().ct)).ct
targets = {'"ct"': ("ct", "ct"), "4.0": (4.0, (tuple(coarse.spatial_shape), coarse.affine)), "(shape, affine)": ((OUT_SHAPE, OUT),) * 2}
for (name, (arguments, key, image, data)), (shown, (target, same_grid)) in itertools.product(cases.items(), targets.items()):

    def compare():
        both = tio.Resample(target, **arguments)(subject(key, image, data)).images[key]
        alone = tio.Resample(same_grid, include=[key], **arguments)(subject(key, image, data)).images[key]
        return ok(torch.equal(both.data, alone.data) and np.allclose(both.affine.numpy(), alone.affine.numpy()))

    attempt(f"  {name}, target {shown}", compare)

print("\n3. Affine and ElasticDeformation on images with different grids, no target")
for transform in (
    tio.Affine(degrees=10),
    tio.ElasticDeformation(),
    tio.Spatial(target="ct", degrees=10),
):
    before = subject()
    label = f"  {type(transform).__name__}" + (' with target="ct"' if transform.target is not None else "")
    attempt(label, lambda: {k: tuple(v.spatial_shape) for k, v in transform(before).images.items()})

print("\n4. Undo: are both images back on their own grid?")
for label, transform in (('Resample("ct")', tio.Resample("ct")), ("Resample(1.5)", tio.Resample(1.5))):
    before = subject()
    back = transform(before).apply_inverse_transform()
    for key in ("ct", "pet"):
        a, b = before.images[key], back.images[key]
        same = tuple(a.spatial_shape) == tuple(b.spatial_shape) and np.allclose(a.affine.numpy(), b.affine.numpy(), atol=1e-4)
        print(f"  {label}, {key}: {ok(same)}, shape {tuple(a.spatial_shape)} -> {tuple(b.spatial_shape)}")

print("\n5. A batch of two subjects with the same shape and different voxel sizes")
small, large = make_affine((1, 1, 1), origin=(0, 0, 0)), make_affine((2, 2, 2), origin=(0, 0, 0))
data = [smooth_image((24, 24, 24), seed=s) for s in (7, 8)]
alone = [tio.Subject(t1=tio.ScalarImage(d, affine=a)) for d, a in zip(data, (small, large), strict=True)]
batch = tio.SubjectsBatch.from_subjects(alone)
grid = ((20, 20, 20), make_affine((1.5, 1.5, 1.5), origin=(1, 1, 1)))
together = tio.Resample(grid)(batch).unbatch()
for index, one in enumerate(alone):
    want = tio.Resample(grid)(one).t1.data
    difference = (together[index].t1.data - want).abs().max().item()
    print(f"  subject {index}: {ok(difference < 0.01)}, largest difference from the same subject alone {difference:.1f}")

print("\n6. An image made by LabelsToImage and its label map, then resampled in the same Compose")
values = [float(v) for v in integers.unique()]
synthetic = tio.LabelsToImage(mean=values, std=[0.0] * len(values))  # each voxel gets its label as intensity
for label, target in (("Resample(1.5)", 1.5), ("Resample((shape, affine))", (OUT_SHAPE, OUT))):
    resample = tio.Resample(target, image_interpolation="nearest", default_pad_value=0)
    alone = resample(tio.Subject(seg=tio.LabelMap(integers, affine=PET)))
    result = tio.Compose([synthetic, resample])(tio.Subject(seg=tio.LabelMap(integers, affine=PET)))
    for key in ("seg", "image_from_labels"):
        off = (result.images[key].data.float() != alone.seg.data.float()).float().mean().item()
        print(f"  {label}, {key}: {ok(off == 0)}, {off:.0%} of the voxels differ from the label map resampled alone")

print("\n7. Time for four images on one grid of 160 x 160 x 160 voxels (median of 5)")
volume = smooth_image((160, 160, 160))
four = tio.Subject(**{f"t{i}": tio.ScalarImage(volume.clone()) for i in range(4)})
for label, transform in (
    ("Affine(degrees=10)", tio.Affine(degrees=10)),
    ("ElasticDeformation()", tio.ElasticDeformation()),
    ("Resample(1.5)", tio.Resample(1.5)),
):
    seconds = []
    for _ in range(5):
        torch.manual_seed(0)
        start = time.perf_counter()
        transform(four)
        seconds.append(time.perf_counter() - start)
    print(f"  {label}: {sorted(seconds)[2]:.2f} s")
print(f"  peak memory of this script: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB")
