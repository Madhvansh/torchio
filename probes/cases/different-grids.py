# title: Resample when the images of a subject do not share one grid
# refs: main | 1498+1566+1564 | 1536+1566+1564+1571
from common import *


def world_function(points):
    """A smooth function of the world position (mm), so the truth is known anywhere."""
    x, y, z = points
    return 500 + 200 * np.sin(x / 5) * np.cos(y / 6) + 150 * np.sin(z / 7) + 5 * x


def sample(shape, affine):
    index = np.stack(np.meshgrid(*[np.arange(s) for s in shape], indexing="ij"))
    index = np.vstack([index.reshape(3, -1), np.ones((1, int(np.prod(shape))))])
    return world_function((affine @ index)[:3]).reshape(shape)


def image(shape, affine):
    return tio.ScalarImage(torch.as_tensor(sample(shape, affine), dtype=torch.float32)[None], affine=affine)


def verdict(out, source):
    """Compare each voxel with the function at the place that the affine claims."""
    shape = tuple(out.spatial_shape)
    want = sample(shape, out.affine.numpy())
    index = np.stack(np.meshgrid(*[np.arange(s) for s in shape], indexing="ij")).reshape(3, -1)
    world = out.affine.numpy() @ np.vstack([index, np.ones(index.shape[1])])
    inside = (np.linalg.inv(source.affine.numpy()) @ world)[:3]
    limits = np.array(source.spatial_shape).reshape(3, 1) - 1
    inside = ((inside >= 0) & (inside <= limits)).all(axis=0).reshape(shape)
    if not inside.any():
        return "no overlap"
    error = np.abs(out.data[0].numpy() - want)[inside]
    return f"{ok(np.median(error) < 5)}, typical error {np.median(error):.1f}, largest {error.max():.1f}"


t1 = image((24, 24, 24), make_affine((1, 1, 1), origin=(0, 0, 0)))
t2 = image((14, 12, 10), make_affine((2, 2.2, 3), origin=(-1, -1, -2)))
oblique = image((20, 20, 20), make_affine((1.5, 1.5, 1.5), degrees=(10, 5, -15), origin=(-2, 2, 1)))
print("\nBoth images show the same smooth function of the position in mm (about 0 to 1000).")
print("After resampling, each voxel should hold that function at its new position.")
for label, subject, transform in (
    ("bring t2 to t1: Resample('t1')", dict(t1=t1, t2=t2), tio.Resample("t1")),
    ("bring an oblique t2 to t1", dict(t1=t1, t2=oblique), tio.Resample("t1")),
    ("bring t1 to t2: Resample('t2')", dict(t1=t1, t2=t2), tio.Resample("t2")),
    ("both to 1.5 mm: Resample(1.5)", dict(t1=t1, t2=t2), tio.Resample(1.5)),
    ("ToReferenceSpace(t1)", dict(t1=t1, t2=t2), tio.ToReferenceSpace(t1)),
    ("only t2: Resample('t1', include=['t2'])", dict(t1=t1, t2=t2), tio.Resample("t1", include=["t2"])),
):
    print(f"\n{label}")
    out = attempt("  runs", lambda s=subject, t=transform: t(tio.Subject(**s)))
    if isinstance(out, str):
        continue
    for name in ("t1", "t2"):
        print(f"    {name}: {verdict(out[name], subject[name])}")

print("\nThe same images one at a time:")
for name, img in (("t2", t2), ("oblique t2", oblique)):
    grid = (tuple(t1.spatial_shape), t1.affine.numpy())
    print(f"    {name}: {verdict(tio.Resample(grid)(img), img)}")

print("\nA batch of two subjects with the same shape but different spacing, Resample(1.5):")
a = image((16, 16, 16), make_affine((1, 1, 1), origin=(0, 0, 0)))
b = image((16, 16, 16), make_affine((2, 2, 2), origin=(0, 0, 0)))
batch = tio.SubjectsBatch.from_subjects([tio.Subject(t1=a), tio.Subject(t1=b)])
out = attempt("  runs", lambda: tio.Resample(1.5)(batch))
if not isinstance(out, str):
    for index, (one, source) in enumerate(zip(out.unbatch(), (a, b))):
        print(f"    subject {index}: {verdict(one.t1, source)}, spacing {[round(s, 2) for s in one.t1.spacing]}")
