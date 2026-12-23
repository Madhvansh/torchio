# title: Single slices: does the mask stay with the image, and is the slice deformed only in its plane?
# refs: main | 1566 | 1566p | 1536 | 1536p | ready
from common import *

FILL = -50.0


def slice_subject(shape, affine):
    image = smooth_image(shape)
    return tio.Subject(
        t1=tio.ScalarImage(image, affine=affine),
        seg=tio.LabelMap((image > 500).float() + 1, affine=affine),
    )


print("1. A slice of 3 mm in the middle of a 3D grid of 1 mm: which of the 11 planes hold content?")
shape, affine = (20, 24, 1), make_affine((1, 1, 3), origin=(0, 0, 0))
target = make_affine((1, 1, 1), origin=(0, 0, -5))
subject = slice_subject(shape, affine)
out = tio.Resample(((20, 24, 11), target), default_pad_label=0)(subject)
for name, order in (("t1", 1), ("seg", 0)):
    array = subject.images[name].data[0].numpy()
    want = sitk_resample(array, affine, out_shape=(20, 24, 11), out_affine=target, order=order, fill=0)
    got = out.images[name].data[0].numpy()
    fill = array.min() if name == "t1" else 0
    planes = [k for k in range(11) if np.abs(got[..., k] - fill).max() > 0.01]
    wanted = [k for k in range(11) if np.abs(want[..., k]).max() > 0.01]
    print(f"   {name}: {ok(planes == wanted)}, torchio {planes}, SimpleITK {wanted}")

print("\n2. A sagittal slice of 3 mm, moved out of its plane by Affine(translation=(x, 0, 0)).")
print("   Share of voxels that still hold content, image and mask:")
affine = make_affine((1, 1, 3), degrees=(90, 0, 90))
shape = (24, 20, 1)
subject = slice_subject(shape, affine)
for x in (0.0, 1.0, 2.0, 5.0):
    out = tio.Affine(translation=(x, 0, 0), default_pad_value=FILL, default_pad_label=0)(subject)
    moved = rigid(affine, shape, translation=(x, 0, 0))
    want = {
        name: sitk_resample(subject.images[name].data[0].numpy(), affine, moved=moved, order=order, fill=FILL)
        for name, order in (("t1", 1), ("seg", 0))
    }
    t1, seg = (100 * (out.images[n].data > 0).double().mean().item() for n in ("t1", "seg"))
    ref = [100 * (want[n] > 0).mean() for n in ("t1", "seg")]
    same = abs(t1 - ref[0]) < 6 and abs(seg - ref[1]) < 6
    print(f"   x = {x} mm: {ok(same)}, torchio image {t1:.0f}% mask {seg:.0f}%, SimpleITK image {ref[0]:.0f}% mask {ref[1]:.0f}%")

print("\n3. ElasticDeformation on an axial slice of 1 mm: how much changes?")
image = smooth_image((32, 32, 1))
subject = tio.Subject(t1=tio.ScalarImage(image, affine=make_affine((1, 1, 1))))
for label, options in (
    ("default (7 points, two locked borders)", dict(max_displacement=6)),
    ("no locked borders", dict(max_displacement=6, locked_borders=0)),
):
    changed, filled = [], []
    for seed in range(5):
        torch.manual_seed(seed)
        out = tio.ElasticDeformation(**options, default_pad_value=FILL)(subject).t1.data
        filled.append(100 * torch.isclose(out, torch.tensor(FILL)).double().mean().item())
        changed.append((out - image).abs().max().item())
    print(f"   {label}: filled voxels in five runs {[round(v) for v in filled]}%, largest change {[round(v, 1) for v in changed]}")
points = torch.zeros(7, 7, 7, 3)
points[..., 2] = 1
out = tio.ElasticDeformation(control_points=points, default_pad_value=FILL)(subject).t1.data
share = 100 * torch.isclose(out, torch.tensor(FILL)).double().mean().item()
print(f"   control points that only move across the plane, by 1 mm: {share:.0f}% filled")

print("\n4. Elastic first, then a shift across the plane of a sagittal slice: one step or two?")
affine = torch.tensor([[0.0, 0, 3, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]).numpy()
ramp = torch.arange(32.0).reshape(1, 32, 1, 1).repeat(1, 1, 32, 1)
points = torch.zeros(7, 7, 7, 3)
points[2:-2, 2:-2, 2:-2, 0] = 4
subject = tio.Subject(t1=tio.ScalarImage(ramp, affine=affine))
for shift in (-1.2, 1.2):
    one = tio.Spatial(translation=(shift, 0, 0), control_points=points, affine_first=False)(subject)
    two = tio.Affine(translation=(shift, 0, 0))(tio.ElasticDeformation(control_points=points)(subject))
    gap = (one.t1.data - two.t1.data).abs().max().item()
    print(f"   shift {shift} mm: {ok(gap < 0.01)}, largest difference {gap:.2f} voxels")
