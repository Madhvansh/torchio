# title: Resampling at the image border against SimpleITK (issue 1565 and the B-spline fill)
# refs: main | 1566 | 1566p | 1564 | 1564p | all
from common import *

FILL = -50.0
cases = {}
shape = (26, 22, 18)
cases["finer grid (2 mm to 1 mm)"] = dict(
    shape=(16, 16, 16),
    affine=make_affine((2, 2, 2)),
    build=lambda order: tio.Resample(1, image_interpolation=order),
    make=lambda out: dict(out_shape=out.spatial_shape, out_affine=out.affine.numpy()),
)
cases["coarser grid (1, 1.5, 3 mm to 2 mm), oblique"] = dict(
    shape=shape,
    affine=OBLIQUE,
    build=lambda order: tio.Resample(2, image_interpolation=order),
    make=lambda out: dict(out_shape=out.spatial_shape, out_affine=out.affine.numpy()),
)
rotate = dict(degrees=(10, -20, 30), translation=(1.0, 2.0, -3.0))
cases["rotation and shift, oblique, uneven spacing"] = dict(
    shape=shape,
    affine=OBLIQUE,
    build=lambda order: tio.Affine(
        **rotate, default_pad_value=FILL, image_interpolation=order
    ),
    make=lambda out: dict(moved=rigid(OBLIQUE, shape, **rotate)),
)
cases["shift by exactly half a voxel along +i"] = dict(
    shape=shape,
    affine=make_affine((1, 1, 1)),
    build=lambda order: tio.Affine(
        translation=(0.5, 0, 0), default_pad_value=FILL, image_interpolation=order
    ),
    make=lambda out: dict(
        moved=rigid(make_affine((1, 1, 1)), shape, translation=(0.5, 0, 0))
    ),
)
cases["shift by exactly half a voxel along -i"] = dict(
    shape=shape,
    affine=make_affine((1, 1, 1)),
    build=lambda order: tio.Affine(
        translation=(-0.5, 0, 0), default_pad_value=FILL, image_interpolation=order
    ),
    make=lambda out: dict(
        moved=rigid(make_affine((1, 1, 1)), shape, translation=(-0.5, 0, 0))
    ),
)
cases["one slice, 1 mm in plane to 0.7 mm"] = dict(
    shape=(20, 18, 1),
    affine=make_affine((1, 1, 5)),
    build=lambda order: tio.Resample((0.7, 0.7, 5.0), image_interpolation=order),
    make=lambda out: dict(out_shape=out.spatial_shape, out_affine=out.affine.numpy()),
)

def positions(case, target):
    """The input voxel position that SimpleITK reads for each output voxel."""
    index = coordinates_image(case["shape"]).numpy()
    return np.stack([sitk_resample(c, case["affine"], fill=-1e6, **target) for c in index])


print("Voxels that differ from SimpleITK by more than 1, for intensities from 100 to 1000.")
print("Inner voxels are read at least 5 voxels away from the border.")
print("For nearest, positions exactly between two voxels are left out.")
for order, name in ((1, "linear"), (3, "cubic"), (0, "nearest")):
    print(f"\n{name}")
    for label, case in cases.items():

        def run(case=case, order=order):
            image = smooth_image(case["shape"])
            subject = tio.Subject(t1=tio.ScalarImage(image, affine=case["affine"]))
            transform = case["build"](order)
            out = transform(subject).t1
            fill = FILL if isinstance(transform, tio.Affine) else image.min()
            target = case["make"](out)
            want = sitk_resample(
                image[0].numpy(), case["affine"], order=order, fill=fill, **target
            )
            got = out.data[0].numpy()
            source = positions(case, target)
            limits = np.array(case["shape"]).reshape(3, 1, 1, 1)
            use = np.ones(want.shape, dtype=bool)
            if order == 0:
                use = (np.abs(source % 1 - 0.5) > 1e-3).all(axis=0)
            if not use.any():
                return "every position lies exactly between two voxels, nothing to compare"
            wrong = (np.abs(got - want) > 1) & use
            inner = ((source >= 5) & (source <= limits - 6)).all(axis=0) & use
            fills = [np.isclose(a, float(fill), atol=1e-3).sum() for a in (got, want)]
            return (
                f"{wrong.sum()} of {use.sum()} differ (largest {np.abs(got - want)[use].max():.1f}),"
                f" inner voxels {(wrong & inner).sum()} of {inner.sum()};"
                f" filled: torchio {fills[0]}, SimpleITK {fills[1]}"
            )

        attempt(f"  {label}", run)

print("\nLabel maps, 2 mm to 1 mm, all voxels labelled 1, default_pad_label=9:")
ones = tio.Subject(seg=tio.LabelMap(torch.ones(1, 8, 8, 8), affine=make_affine((2, 2, 2))))
for mode in ("nearest", "linear", "label", "cubic"):

    def labels(mode=mode):
        out = tio.Spatial(target=1, label_interpolation=mode, default_pad_label=9)(ones)
        values, counts = out.seg.data.unique(return_counts=True)
        return dict(zip([round(v, 3) for v in values.tolist()], counts.tolist()))

    attempt(f"  {mode}: value -> voxels", labels)
