# title: Decisions taken from the wrong image when include or exclude is used
# refs: main | 1549 | 1551 | 1527 | 1522 | 1551+1549 | ready | all
from common import *

big = torch.rand(1, 20, 20, 20)
small = torch.rand(1, 10, 10, 10)
lps = make_affine(spacing=(-1.0, -1.0, 1.0), origin=(0, 0, 0))


def subject():
    return tio.Subject(
        small=tio.ScalarImage(small), big=tio.ScalarImage(big, affine=lps)
    )


def both_paths(label, transform, expected):
    """A subject and a batch of one subject can take different code paths."""

    def single():
        return expected(transform(subject()).big)

    def batch():
        data = tio.SubjectsBatch.from_subjects([subject()])
        return expected(transform(data).unbatch()[0].big)

    attempt(f"  {label}, one subject", single)
    attempt(f"  {label}, batch", batch)


def shape_is(*wanted):
    return lambda image: (
        f"{ok(tuple(image.spatial_shape) == wanted)}, shape {tuple(image.spatial_shape)}"
    )


def orientation_is(wanted):
    return lambda image: (
        f"{ok(''.join(image.affine.orientation) == wanted)},"
        f" orientation {''.join(image.affine.orientation)}"
    )


print("\nThe subject holds 'small' (10 voxels, RAS) first and 'big' (20 voxels, LPS).")
print("Every transform is asked to work on 'big' only.")
for option in ({"include": ["big"]}, {"exclude": ["small"]}):
    print(option)
    both_paths("CropOrPad(16)", tio.CropOrPad(16, **option), shape_is(16, 16, 16))
    both_paths(
        "EnsureShapeMultiple(16)",
        tio.EnsureShapeMultiple(16, **option),
        shape_is(32, 32, 32),
    )
    both_paths("Reorient('RAS')", tio.Reorient("RAS", **option), orientation_is("RAS"))

print("\nWithout include or exclude, images of different shapes:")
both_paths("CropOrPad(16)", tio.CropOrPad(16), shape_is(16, 16, 16))
both_paths(
    "EnsureShapeMultiple(16)", tio.EnsureShapeMultiple(16), shape_is(32, 32, 32)
)
both_paths("Reorient('RAS')", tio.Reorient("RAS"), orientation_is("RAS"))
