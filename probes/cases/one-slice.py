# title: Images with one slice, moved by Affine or brought to a 3D grid, against SimpleITK
# refs: main | 1566 | 1566p | all
from common import *

FILL = -50.0
move = dict(degrees=(12, -8, 20), translation=(2.0, -1.0, 4.0), scales=(1.1, 0.9, 1.2))
slices = {
    "axial (20, 24, 1), 1 mm in plane, 5 mm thick": ((20, 24, 1), make_affine((1, 1, 5))),
    "axial (20, 24, 1), 1 mm in every direction": ((20, 24, 1), make_affine((1, 1, 1))),
    "tilted (20, 24, 1), 3 mm thick": ((20, 24, 1), make_affine((1, 1, 3), degrees=(20, -15, 35))),
    "sagittal, stored as (24, 20, 1), 3 mm thick": ((24, 20, 1), make_affine((1, 1, 3), degrees=(90, 0, 90))),
    "sagittal, stored as (1, 24, 20), 3 mm thick": ((1, 24, 20), make_affine((3, 1, 1))),
}
print("Affine with a rotation, a shift and a scaling in all three directions.")
print("When the last axis has one slice, TorchIO leaves out the parts that leave the plane")
print("(world x and y rotation, z shift, z scaling); the SimpleITK call gets the same numbers.")
for label, (shape, affine) in slices.items():
    image = smooth_image(shape)
    subject = tio.Subject(t1=tio.ScalarImage(image, affine=affine))
    out = tio.Affine(**move, default_pad_value=FILL)(subject).t1.data[0].numpy()
    used = {k: list(v) for k, v in move.items()}
    if shape[-1] == 1:
        used["degrees"][:2] = [0, 0]
        used["translation"][2] = 0
        used["scales"][2] = 1
    want = sitk_resample(image[0].numpy(), affine, moved=rigid(affine, shape, **used), fill=FILL)
    differ = int((np.abs(out - want) > 1).sum())
    print(
        f"  {label}: {ok(differ == 0)}, {differ} of {want.size} voxels differ from SimpleITK;"
        f" filled: torchio {int(np.isclose(out, FILL).sum())}, SimpleITK {int(np.isclose(want, FILL).sum())}"
    )

print("\nOne slice of 3 mm in the middle of a 3D grid of 1 mm:")
affine = make_affine((1, 1, 3), origin=(0, 0, 0))
image = smooth_image((20, 24, 1))
target = make_affine((1, 1, 1), origin=(0, 0, -5))
out = tio.Resample(((20, 24, 11), target), image_interpolation="linear")(
    tio.Subject(t1=tio.ScalarImage(image, affine=affine))
).t1.data[0]
want = sitk_resample(
    image[0].numpy(), affine, out_shape=(20, 24, 11), out_affine=target, fill=image.min().item()
)
same = np.abs(out.numpy() - want).max(axis=(0, 1)) < 1
used = [round(abs(float(v)), 1) for v in out.std(dim=(0, 1))]
print("  planes that agree with SimpleITK:", same.tolist())
print("  planes that hold a picture:      ", [v > 0 for v in used])

print("\nElasticDeformation on one slice (20, 24, 1), five seeds: share of filled voxels")
for seed in range(5):
    torch.manual_seed(seed)
    subject = tio.Subject(t1=tio.ScalarImage(smooth_image((20, 24, 1)), affine=make_affine((1, 1, 1))))
    out = tio.ElasticDeformation(max_displacement=4, default_pad_value=FILL)(subject).t1.data
    print(f"  seed {seed}: {100 * torch.isclose(out, torch.tensor(FILL)).double().mean():.0f}%")
