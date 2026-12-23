# title: Normalize with only in_min or only in_max (issue 1509)
# refs: main | 1510 | 1512 | 1537 | all
from common import *

ct = (torch.arange(1000.0) - 500).reshape(1, 10, 10, 10)  # -500 .. 499
labels = (ct > 0).float()


def check(label, low, high, data=ct, tolerance=1e-4, **kwargs):
    """Compare with the formula: clip to [low, high], then scale to [0, 1]."""

    def run():
        subject = tio.Subject(ct=tio.ScalarImage(data), seg=tio.LabelMap(labels))
        out = tio.Normalize(out_min=0.0, out_max=1.0, **kwargs)(subject)
        x = data.float()
        want = (x.clamp(low, high) - low) / (high - low)
        error = (out.ct.data - want).abs().max().item()
        used = out.applied_transforms[-1].params
        used = {k: v for k, v in used.items() if k in ("in_min", "in_max", "in_ranges")}
        return f"{ok(error < tolerance)}, largest error {error:.4f}, recorded {used}"

    attempt(label, run)


print("\nThe explicit bound must be used, the other one comes from the data:")
check("in_min=-200", -200, 499, in_min=-200)
check("in_max=100", -500, 100, in_max=100)
check("in_min=-200, percentile_high=90", -200, 399.1, tolerance=2e-3, in_min=-200, percentile_high=90)
check("in_max=100, percentile_low=10", -500 + 99.9, 100, tolerance=2e-3, in_max=100, percentile_low=10)
check("in_max=100 with a mask (voxels > 0)", 1, 100, in_max=100, masking_method="seg")
check("in_min=0 (zero is not None)", 0, 499, in_min=0)
check("int16 image, in_min=-200", -200, 499, data=ct.short(), in_min=-200)
check("two channels, in_max=100", -500, 100, data=ct.repeat(2, 1, 1, 1), in_max=100)

print("\nThe other forms must stay as they are on main:")
check("both bounds", -200, 100, in_min=-200, in_max=100)
check("no bounds", -500, 499)

print("\nUndo:")


def undo():
    subject = tio.Subject(ct=tio.ScalarImage(ct))
    out = tio.Normalize(in_min=-200)(subject)
    back = out.apply_inverse_transform().ct.data
    return f"{ok(torch.allclose(back, ct.clamp(min=-200), atol=1e-2))}"


attempt("inverse gives back the clipped image", undo)

print("\nTwo images, each with its own range:")


def two():
    subject = tio.Subject(a=tio.ScalarImage(ct), b=tio.ScalarImage(ct * 2))
    out = tio.Normalize(out_min=0, out_max=1, in_min=-200)(subject)
    return out.applied_transforms[-1].params.get("in_ranges")


attempt("ranges", two)

print("\nCorner cases:")
attempt(
    "percentile_low=101 with an explicit in_min",
    lambda: tio.Normalize(in_min=-200, percentile_low=101)(ct).aminmax(),
)
attempt(
    "in_min=600, above every voxel",
    lambda: tio.Normalize(in_min=600)(ct).unique().tolist(),
)
attempt(
    "in_max=-600, below every voxel",
    lambda: tio.Normalize(in_max=-600)(ct).unique().tolist(),
)
torch.manual_seed(0)
attempt(
    "in_min drawn from (-300, -200)",
    lambda: tio.Normalize(in_min=(-300, -200))(
        tio.Subject(ct=tio.ScalarImage(ct))
    ).applied_transforms[-1].params["in_ranges"],
)
