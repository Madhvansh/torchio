# title: Resample and undo on a batch whose subjects lie on different grids
# refs: main | 1582-3533a1b | 1582 | 1582+1571
"""Three subjects, each with a CT and a PET image. All six images have grids of their own."""

import json

from common import *

SHAPES = {"ct": (24, 26, 22), "pet": (18, 20, 16)}
GRIDS = [
    {
        "ct": make_affine((1.0, 1.0, 1.5), (5, -10, 20), (-20.0, -14.0, 3.0)),
        "pet": make_affine((2.0, 2.5, 3.0), (-8, 4, -15), (-31.0, -20.0, -9.0)),
    },
    {
        "ct": make_affine((1.2, 0.9, 1.4), (0, 8, -12), (-10.0, -13.0, 6.0)),
        "pet": make_affine((2.2, 2.0, 2.6), (3, -6, 9), (-22.0, -23.0, -4.0)),
    },
    {
        "ct": make_affine((0.8, 1.1, 1.8), (-7, 2, 4), (-12.0, -18.0, -5.0)),
        "pet": make_affine((1.9, 2.4, 2.1), (12, 0, -5), (-18.0, -21.0, -11.0)),
    },
]
TARGET = ((20, 22, 18), make_affine((1.7, 1.3, 2.1), (12, 9, 3), (-18.0, -12.0, -4.0)))


def subjects():
    return [
        tio.Subject(
            **{
                name: tio.ScalarImage(
                    smooth_image(shape, seed=10 * i + j), affine=grid[name]
                )
                for j, (name, shape) in enumerate(SHAPES.items())
            }
        )
        for i, grid in enumerate(GRIDS)
    ]


def only_ct():
    return [tio.Subject(ct=s.ct) for s in subjects()]


def batch(items=None):
    return tio.SubjectsBatch.from_subjects(items or subjects())


def compare(got, want, limit=0.01):
    """The largest difference over three subjects with two images each."""
    worst, grids = 0.0, True
    for a, b in zip(got, want, strict=True):
        for name in a.images:
            x, y = a.images[name], b.images[name]
            if tuple(x.spatial_shape) != tuple(y.spatial_shape):
                shapes = f"{tuple(x.spatial_shape)} instead of {tuple(y.spatial_shape)}"
                return f"WRONG, {name} has shape {shapes}"
            grids &= np.allclose(x.affine.numpy(), y.affine.numpy(), atol=1e-4)
            worst = max(worst, (x.data - y.data).abs().max().item())
    return f"{ok(grids and worst < limit)}, grids {'right' if grids else 'WRONG'}, largest difference {worst:.2f}"


def on_their_grids(got):
    pairs = [(a.images[n], b.images[n]) for a, b in zip(got, subjects(), strict=True) for n in a.images]
    right = sum(
        tuple(x.spatial_shape) == tuple(y.spatial_shape)
        and np.allclose(x.affine.numpy(), y.affine.numpy(), atol=1e-4)
        for x, y in pairs
    )
    return f"{ok(right == len(pairs))}, {right} of {len(pairs)} images back on their own grid"


print("\n1. Resample to one given grid: a subject in the batch against the same subject alone")
for shared in (False, True):
    for mode in ("linear", "nearest"):
        for pad in (0, "mean"):
            resample = tio.Resample(
                TARGET, image_interpolation=mode, default_pad_value=pad, per_instance=not shared
            )
            attempt(
                f"  per_instance={not shared}, {mode}, fill {pad}",
                lambda: compare(resample(batch()).unbatch(), [resample(s) for s in subjects()]),
            )

print("\n2. Undo, for a transform that draws random numbers and for one that does not")
transforms = {
    "Resample(grid)": lambda **k: tio.Resample(TARGET, default_pad_value=0, **k),
    "Affine(degrees=10)": lambda **k: tio.Affine(degrees=10, default_pad_value=0, **k),
    "Affine(degrees=10, p=0.5)": lambda **k: tio.Affine(degrees=10, p=0.5, default_pad_value=0, **k),
    "ElasticDeformation()": lambda **k: tio.ElasticDeformation(default_pad_value=0, **k),
}
for label, build in transforms.items():
    # Affine and elastic parts need one grid per subject, so they get the CT alone.
    items = subjects if label.startswith("Resample") else only_ct
    for instance in (True, False):

        def done():
            torch.manual_seed(3)
            np.random.seed(3)
            return build(per_instance=instance)(batch(items()))

        def saved():
            out = done()
            for step in out.applied_transforms:
                step.params = json.loads(json.dumps(step.params))
            return out

        name = f"  {label}, per_instance={instance}"
        attempt(f"{name}, in the batch", lambda: on_their_grids(done().apply_inverse_transform().unbatch()))
        attempt(f"{name}, after unbatch()", lambda: on_their_grids([s.apply_inverse_transform() for s in done().unbatch()]))
        attempt(f"{name}, saved as JSON", lambda: on_their_grids(saved().apply_inverse_transform().unbatch()))

print("\n3. Resample undone in the batch against the same subject undone alone (values)")
for instance in (True, False):
    resample = tio.Resample(TARGET, default_pad_value=0, per_instance=instance)
    alone = lambda: [resample(s).apply_inverse_transform() for s in subjects()]
    attempt(f"  per_instance={instance}", lambda: compare(resample(batch()).apply_inverse_transform().unbatch(), alone()))

print("\n4. A history that main has written: one space for everything")


def old_history(make):
    out = tio.Resample(TARGET, default_pad_value=0)(make())
    shape, affine = SHAPES["ct"], GRIDS[0]["ct"]
    for step in out.applied_transforms:
        step.params = dict(step.params, original={"shape": list(shape), "affine": affine.tolist()})
        if "_batched_keys" in step.params:
            step.params["_batched_keys"] = [k for k in step.params["_batched_keys"] if k != "original"]
    return out.apply_inverse_transform()


attempt("  one subject", lambda: f"undone, shapes {[tuple(i.spatial_shape) for i in old_history(lambda: subjects()[0]).images.values()]}")
attempt("  a batch", lambda: f"undone, shapes {[tuple(i.spatial_shape) for i in old_history(batch).unbatch()[1].images.values()]}")

print("\n5. Left as on main, to compare: the output shape comes from the first subject")
sizes = [tuple(s.images["ct"].spatial_shape) for s in tio.Resample(1.0)(batch()).unbatch()]
alone = [tuple(tio.Resample(1.0)(s).images["ct"].spatial_shape) for s in subjects()]
print(f"  Resample(1.0): in the batch {sizes}, alone {alone}")

print("\n6. A fixed rotation and shift, CT alone: a subject in the batch against the same subject alone")
for instance in (True, False):
    fixed = dict(degrees=(10, 10), scales=(1, 1), translation=(3, 3), default_pad_value=0, per_instance=instance)
    for label, transform in (("Affine", tio.Affine(**fixed)), ("Spatial with a target", tio.Spatial(target=TARGET, **fixed))):
        name = f"  {label}, per_instance={instance}"
        attempt(name, lambda: compare(transform(batch(only_ct())).unbatch(), [transform(s) for s in only_ct()]))
        attempt(
            f"{name}, undone",
            lambda: compare(
                transform(batch(only_ct())).apply_inverse_transform().unbatch(),
                [transform(s).apply_inverse_transform() for s in only_ct()],
            ),
        )
