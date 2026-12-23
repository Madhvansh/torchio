# title: Resampling integer images: rounded or cut off?
# refs: main | all
from common import *

affine = make_affine((2, 2, 2))
constant = torch.full((1, 12, 12, 12), 100, dtype=torch.int16)
ct = (smooth_image((24, 24, 24), low=-1000, high=2000)).round().to(torch.int16)


def values(tensor):
    v, n = tensor.unique(return_counts=True)
    return {round(float(a), 2): int(b) for a, b in zip(v, n)}


print("\nA constant image of 100 (int16), 2 mm to 1 mm:")
for order in ("linear", "cubic"):
    out = tio.Resample(1, image_interpolation=order)(tio.ScalarImage(constant, affine=affine)).data
    print(f"  {order}: {out.dtype}, value -> voxels: {values(out)}")
flat = to_sitk(constant[0].numpy(), affine)
fine = to_sitk(np.zeros((24, 24, 24), dtype=np.float32), make_affine((1, 1, 1), origin=(-12.5, 6.5, 29.5)))
out = sitk.Resample(flat, fine, sitk.Transform(), sitk.sitkLinear, 100.0, sitk.sitkInt16)
print(f"  SimpleITK, linear: value -> voxels: {values(torch.as_tensor(sitk.GetArrayFromImage(out).astype(np.int16)))}")
print("\nThe same on a grid shifted by a third of a voxel, away from the border:")
for name, transform in {
    "Affine(translation=0.7)": tio.Affine(translation=0.7),
    "Affine(degrees=10)": tio.Affine(degrees=10),
}.items():
    out = transform(tio.ScalarImage(constant, affine=affine)).data[:, 4:-4, 4:-4, 4:-4]
    print(f"  {name}: value -> voxels: {values(out)}")
print("\nA smooth CT-like image (int16, -1000 to 2000), rotated by 10 degrees, inner part:")
grid = make_affine((1, 1, 1))
image = tio.ScalarImage(ct, affine=grid)
exact = tio.ScalarImage(ct.double(), affine=grid)
inner = (slice(None), slice(6, -6), slice(6, -6), slice(6, -6))
got = tio.Affine(degrees=(10, 0, 0))(image).data[inner].double()
want = tio.Affine(degrees=(10, 0, 0))(exact).data[inner]
print(f"  int16 result minus the exact value: mean {(got - want).mean():.3f}, from {(got - want).min():.3f} to {(got - want).max():.3f}")
moved = rigid(grid, (24, 24, 24), degrees=(10, 0, 0))
inverse = sitk_transform(np.linalg.inv(moved))
volume = to_sitk(ct[0].numpy(), grid)
reference = to_sitk(np.zeros((24, 24, 24), dtype=np.float32), grid)
out = sitk.GetArrayFromImage(sitk.Resample(volume, reference, inverse, sitk.sitkLinear, 0.0, sitk.sitkInt16)).T
out = torch.as_tensor(out.astype(np.float64))[None][inner]
print(f"  SimpleITK with int16 output:        mean {(out - want).mean():.3f}, from {(out - want).min():.3f} to {(out - want).max():.3f}")
print("\nOther integer types keep their type:")
for dtype in (torch.uint8, torch.int32):
    data = torch.full((1, 12, 12, 12), 100, dtype=dtype)
    out = tio.Resample(1)(tio.ScalarImage(data, affine=affine)).data
    print(f"  {dtype}: {values(out)}")
