# title: Resampling at the image border against SimpleITK (issue 1565 and the B-spline fill)
# refs: main | 1566 | 1564 | 1564+1566 | 1564+1566+1571
from common import *

FILL = -50.0
cases = {}
shape = (14, 12, 9)
cases["finer grid (2 mm to 1 mm)"] = dict(
    shape=(8, 8, 8),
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

for order, name in ((1, "linear"), (3, "cubic"), (0, "nearest")):
    print(f"\n{name}: voxels that differ from SimpleITK by more than 1 (range 100 to 1000)")
    for label, case in cases.items():

        def run(case=case, order=order):
            image = smooth_image(case["shape"])
            subject = tio.Subject(t1=tio.ScalarImage(image, affine=case["affine"]))
            out = case["build"](order)(subject).t1
            fill = FILL if "Affine" in str(type(case["build"](order))) else image.min()
            want = sitk_resample(
                image[0].numpy(), case["affine"], order=order, fill=fill, **case["make"](out)
            )
            got = out.data[0].numpy()
            filled = np.isclose(want, float(fill))
            wrong = np.abs(got - want) > 1
            return (
                f"{wrong.sum()} of {wrong.size} wrong, largest difference"
                f" {np.abs(got - want).max():.1f}; filled voxels: torchio"
                f" {np.isclose(got, float(fill), atol=1e-3).sum()}, SimpleITK {filled.sum()}"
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

print("\nInteger image (int16, constant 100), 2 mm to 1 mm:")
constant = tio.Subject(
    ct=tio.ScalarImage(torch.full((1, 8, 8, 8), 100, dtype=torch.int16), affine=make_affine((2, 2, 2)))
)
for mode in ("linear", "cubic"):

    def integers(mode=mode):
        out = tio.Resample(1, image_interpolation=mode)(constant).ct.data
        values, counts = out.unique(return_counts=True)
        return out.dtype, dict(zip(values.tolist(), counts.tolist()))

    attempt(f"  {mode}: value -> voxels", integers)
