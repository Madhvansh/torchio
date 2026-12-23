# title: Points and bounding boxes between voxel and world coordinates, against NiBabel
# refs: main | 1525
import itertools

import nibabel as nib

from common import *

points = torch.tensor([[0.0, 0.0, 0.0], [3.0, 5.0, 2.0], [7.0, 1.0, 4.0]])
to_ras = {"R": (0, 1), "L": (0, -1), "A": (1, 1), "P": (1, -1), "S": (2, 1), "I": (2, -1)}


def in_axes(world, axes):
    """RAS world coordinates written in another anatomical system."""
    return np.stack([world[:, to_ras[a][0]] * to_ras[a][1] for a in axes], axis=1)


def turned(affine, codes):
    start = nib.orientations.io_orientation(affine)
    turn = nib.orientations.ornt_transform(start, nib.orientations.axcodes2ornt(codes))
    image = nib.Nifti1Image(np.zeros((9, 9, 9)), affine)
    return image.as_reoriented(turn).affine


systems = ["RAS", "LPS", "LPI", "SRA", "PIR"]
print("\nVoxel points to world points for an oblique image stored in five orientations:")
wrong = {}
for stored in systems:
    affine = turned(OBLIQUE, stored)
    world = nib.affines.apply_affine(affine, points.numpy())
    pts = tio.Points(points, affine=affine)
    for axes in systems:
        got = pts.to_axes(axes).data.numpy()
        if not np.allclose(got, in_axes(world, axes), atol=1e-3):
            wrong.setdefault(stored, []).append(axes)
        back = tio.Points(
            torch.as_tensor(in_axes(world, axes), dtype=torch.float32), axes=axes, affine=affine
        ).to_axes("IJK")
        if not np.allclose(back.data.numpy(), points.numpy(), atol=1e-3):
            wrong.setdefault(stored, []).append(f"{axes} back to IJK")
print(f"  conversions that are wrong, by stored orientation: {wrong or 'none'}")

affine = turned(OBLIQUE, "LPI")
world = nib.affines.apply_affine(affine, points.numpy())
got = tio.Points(points, affine=affine).to_world().numpy()
print("  to_world() from voxels:", ok(np.allclose(got, world, atol=1e-3)))
already = tio.Points(torch.as_tensor(world, dtype=torch.float32), axes="RAS", affine=affine)
print("  to_world() when the points are already RAS:", ok(np.allclose(already.to_world().numpy(), world, atol=1e-3)))
mixed = tio.Points(points[:, [2, 0, 1]], axes="KIJ", affine=affine)
print("  to_world() from KIJ order:", ok(np.allclose(mixed.to_world().numpy(), world, atol=1e-3)))

print("\nBounding boxes, image stored as LPI without rotation:")
affine = turned(make_affine(), "LPI")
box = torch.tensor([[1.0, 2.0, 3.0, 5.0, 6.0, 7.0]])
corners = np.array(list(itertools.product((1, 5), (2, 6), (3, 7))), dtype=float)
world = nib.affines.apply_affine(affine, corners)
for axes in systems:
    here = in_axes(world, axes)
    want = np.concatenate([here.min(axis=0), here.max(axis=0)])
    boxes = tio.BoundingBoxes(box, format=tio.BoundingBoxFormat.IJKIJK, affine=affine)

    def run(axes=axes, want=want, boxes=boxes):
        out = boxes.to_format(tio.BoundingBoxFormat(axes)).data[0].numpy()
        ordered = bool((out[:3] <= out[3:]).all())
        back = tio.BoundingBoxes(
            torch.as_tensor(want[None], dtype=torch.float32),
            format=tio.BoundingBoxFormat(axes),
            affine=affine,
        ).to_format(tio.BoundingBoxFormat.IJKIJK).data[0].numpy()
        return (
            f"{ok(np.allclose(out, want, atol=1e-3))}, corners in order: {ordered},"
            f" back to IJK {ok(np.allclose(back, box[0].numpy(), atol=1e-3))}"
        )

    attempt(f"  to {axes}", run)

print("\nBounding boxes, oblique image (the world box must hold all eight corners):")
affine = OBLIQUE
world = nib.affines.apply_affine(affine, corners)
want = np.concatenate([world.min(axis=0), world.max(axis=0)])
out = tio.BoundingBoxes(box, format=tio.BoundingBoxFormat.IJKIJK, affine=affine)
out = out.to_format(tio.BoundingBoxFormat("RAS")).data[0].numpy()
print("  torchio      ", out)
print("  eight corners", want)
