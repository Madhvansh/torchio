# title: Resize: does the new affine say where each voxel was read?
# refs: main | 1520 | ready
from common import *


def positions(label, shape, target, affine, build):
    """Where a voxel was read (in the data) against where the affine puts it."""
    data = coordinates_image(shape)
    out = build(target)(tio.Subject(x=tio.ScalarImage(data, affine=affine))).x
    index = coordinates_image(out.spatial_shape).numpy().reshape(3, -1)
    index = np.vstack([index, np.ones(index.shape[1])])
    claimed = (np.linalg.inv(affine) @ out.affine.numpy() @ index)[:3]
    read = out.data.numpy().reshape(3, -1)
    limits = np.array(shape).reshape(3, 1) - 1
    inside = ((claimed > -1e-6) & (claimed < limits + 1e-6)).all(axis=0)
    error = np.abs(claimed - read)[:, inside].max() if inside.any() else np.nan
    spacing = [round(s, 3) for s in out.affine.spacing]
    return f"{ok(error < 0.01)}, off by up to {error:.3f} input voxels, new spacing {spacing}"


print("\nThe image holds its own voxel positions. Largest gap between the position that")
print("was read and the position that the new affine gives to the voxel:")
for label, shape, target in (
    ("halve, 16x12x10 to 8x6x5", (16, 12, 10), (8, 6, 5)),
    ("enlarge, 8x8x8 to 20x20x20", (8, 8, 8), (20, 20, 20)),
    ("uneven, 16x12x10 to 10x12x15", (16, 12, 10), (10, 12, 15)),
    ("one slice, 16x12x1 to 8x24x1", (16, 12, 1), (8, 24, 1)),
):
    attempt(f"  Resize, {label}", lambda s=shape, t=target: positions(label, s, t, OBLIQUE, tio.Resize))

print("\nAgainst SimpleITK on the output grid (range 100 to 1000), and field of view:")
for label, shape, target in (
    ("halve", (16, 12, 10), (8, 6, 5)),
    ("enlarge", (8, 8, 8), (20, 20, 20)),
):

    def values(shape=shape, target=target):
        image = smooth_image(shape)
        out = tio.Resize(target)(tio.Subject(t1=tio.ScalarImage(image, affine=OBLIQUE))).t1
        got = out.data[0].numpy()
        want = sitk_resample(image[0].numpy(), OBLIQUE, out.spatial_shape, out.affine.numpy(), fill=-1e6)
        inside = want > -1e5
        difference = np.abs(got - want)[inside]
        before = OBLIQUE @ np.array([-0.5, -0.5, -0.5, 1])
        after = out.affine.numpy() @ np.array([-0.5, -0.5, -0.5, 1])
        moved = np.linalg.norm(before - after)
        return (
            f"largest difference {difference.max():.2f}, mean {difference.mean():.2f};"
            f" outer corner of the volume moved by {moved:.2f} mm"
        )

    attempt(f"  {label}", values)

print("\nLabel map, halved and doubled (centroid of the label in world mm, before and after):")
seg = torch.zeros(1, 16, 12, 10)
seg[:, 3:9, 2:8, 1:7] = 3


def centroid(image):
    index = torch.nonzero(image.data[0] == 3).double().numpy().mean(axis=0)
    return image.affine.numpy()[:3] @ np.append(index, 1.0)


for target in ((8, 6, 5), (11, 7, 7), (32, 24, 20)):

    def label_centroid(target=target):
        before = tio.LabelMap(seg, affine=OBLIQUE)
        after = tio.Resize(target)(tio.Subject(seg=before)).seg
        shift = np.linalg.norm(centroid(before) - centroid(after))
        want = sitk_resample(
            seg[0].numpy(), OBLIQUE, out_shape=target, out_affine=after.affine.numpy(), order=0
        )
        differ = int((after.data[0].numpy() != want).sum())
        return (
            f"{ok(differ == 0)}, {differ} of {want.size} voxels differ from SimpleITK;"
            f" center of the label moved by {shift:.2f} mm, with SimpleITK by {np.linalg.norm(centroid(before) - centroid(tio.LabelMap(torch.as_tensor(want.copy())[None], affine=after.affine))):.2f} mm"
        )

    attempt(f"  to {target}", label_centroid)

print("\nTypes and unchanged size:")
for dtype in (torch.int16, torch.uint8, torch.float64):
    attempt(
        f"  {dtype}",
        lambda d=dtype: tio.Resize(6)(
            tio.Subject(t1=tio.ScalarImage((torch.rand(1, 9, 9, 9) * 200).to(d)))
        ).t1.data.dtype,
    )
same = tio.ScalarImage(smooth_image((9, 9, 9)), affine=OBLIQUE)
out = tio.Resize(9)(tio.Subject(t1=same)).t1
print("  same size leaves data and affine alone:", torch.allclose(out.data, same.data, atol=1e-3) and np.allclose(out.affine.numpy(), OBLIQUE))
