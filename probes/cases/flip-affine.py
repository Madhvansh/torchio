# title: Flip: what does updating the affine do to the augmentation?
# refs: main | 1535
from common import *

shape = (12, 10, 8)
image = smooth_image(shape)
seg = torch.zeros(1, *shape)
seg[:, 1:4, 2:5, 2:5] = 1  # a structure on the left side


def subject():
    return tio.Subject(
        t1=tio.ScalarImage(image, affine=OBLIQUE), seg=tio.LabelMap(seg, affine=OBLIQUE)
    )


flipped = tio.Flip(axes=0)(subject())
print("\nFlip(axes=0):")
print("  voxels reversed:", torch.equal(flipped.t1.data, image.flip(1)))
print("  affine changed:", not np.allclose(flipped.t1.affine.numpy(), OBLIQUE))


def centroid(img):
    index = torch.nonzero(img.data[0]).double().numpy().mean(axis=0)
    return img.affine.numpy()[:3] @ np.append(index, 1.0)


before, after = centroid(subject().seg), centroid(flipped.seg)
print(f"  the structure moved by {np.linalg.norm(before - after):.1f} mm in world space")

print("\nA transform that reads the affine, after the flip. Does the mirror image survive?")
restore = {
    "Reorient('RAS')": tio.Reorient("RAS"),
    "ToReferenceSpace(original)": None,
    "Resample(original grid)": tio.Resample((shape, OBLIQUE)),
}
for name, transform in restore.items():
    if transform is None:
        continue

    def run(transform=transform):
        out = transform(flipped).t1
        if tuple(out.spatial_shape) != shape:
            return f"shape {tuple(out.spatial_shape)}"
        core = (slice(None), slice(1, -1), slice(1, -1), slice(1, -1))
        original = (out.data - image)[core].abs().max().item()
        mirrored = (out.data - image.flip(1))[core].abs().max().item()
        if original < 1:
            return "gives back the ORIGINAL image, so the augmentation is undone"
        if mirrored < 1:
            return "keeps the mirrored image"
        return f"neither (distance to original {original:.1f}, to mirrored {mirrored:.1f})"

    attempt(f"  Flip, then {name}", run)

print("\nFlip only the image, not its label map (include=['t1']):")
part = tio.Flip(axes=0, include=["t1"])(subject())
print("  the two affines still agree:", np.allclose(part.t1.affine.numpy(), part.seg.affine.numpy()))
attempt("  then Affine(degrees=10)", lambda: type(tio.Affine(degrees=10)(part)).__name__)

print("\nA batch where each subject is flipped with probability 0.5, then rotated:")
torch.manual_seed(1)
batch = tio.Flip(axes=0, flip_probability=0.5)(
    tio.SubjectsBatch.from_subjects([subject() for _ in range(6)])
)
print("  different affines in the batch:", len({tuple(a.numpy().round(3).ravel()) for a in batch.t1.affines}))
attempt("  then Affine(degrees=10)", lambda: type(tio.Affine(degrees=10)(batch)).__name__)
attempt("  then ElasticDeformation()", lambda: type(tio.ElasticDeformation()(batch)).__name__)
