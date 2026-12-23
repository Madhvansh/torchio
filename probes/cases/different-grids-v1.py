# title: The same Resample checks on version 1
# refs: v1
import warnings

import numpy as np
import torch
import torchio as tio

warnings.simplefilter("ignore")


def make_affine(spacing, origin):
    affine = np.diag([*spacing, 1.0])
    affine[:3, 3] = origin
    return affine


def sample(shape, affine):
    index = np.stack(np.meshgrid(*[np.arange(s) for s in shape], indexing="ij"))
    index = np.vstack([index.reshape(3, -1), np.ones((1, int(np.prod(shape))))])
    x, y, z = (affine @ index)[:3]
    values = 500 + 200 * np.sin(x / 5) * np.cos(y / 6) + 150 * np.sin(z / 7) + 5 * x
    return values.reshape(shape)


def image(shape, affine):
    data = torch.as_tensor(sample(shape, affine), dtype=torch.float32)[None]
    return tio.ScalarImage(tensor=data, affine=affine)


def verdict(out, source):
    shape = tuple(out.spatial_shape)
    want = sample(shape, out.affine)
    index = np.stack(np.meshgrid(*[np.arange(s) for s in shape], indexing="ij")).reshape(3, -1)
    world = out.affine @ np.vstack([index, np.ones(index.shape[1])])
    inside = (np.linalg.inv(source.affine) @ world)[:3]
    limits = np.array(source.spatial_shape).reshape(3, 1) - 1
    inside = ((inside >= 0) & (inside <= limits)).all(axis=0).reshape(shape)
    error = np.abs(out.data[0].numpy() - want)[inside]
    good = "ok" if np.median(error) < 5 else "WRONG"
    return f"{good}, typical error {np.median(error):.1f}, largest {error.max():.1f}"


t1 = image((24, 24, 24), make_affine((1, 1, 1), (0, 0, 0)))
t2 = image((14, 12, 10), make_affine((2, 2.2, 3), (-1, -1, -2)))
print("torchio", tio.__version__)
for label, transform in (("Resample('t1')", tio.Resample("t1")), ("Resample(1.5)", tio.Resample(1.5))):
    out = transform(tio.Subject(t1=t1, t2=t2))
    print(f"\n{label}")
    for name, source in (("t1", t1), ("t2", t2)):
        print(f"    {name}: {verdict(out[name], source)}")
