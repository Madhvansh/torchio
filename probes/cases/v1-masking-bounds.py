# title: Version 1: do integer masking bounds do what the new text says? (issue 528)
# refs: v1 | 1558
import torch
import torchio as tio

image = torch.zeros(1, 10, 10, 10)
image[:, 2:-2, 2:-2, 2:-2] = torch.rand(1, 6, 6, 6) + 5


def attempt(label, function):
    try:
        result = function()
    except Exception as error:  # noqa: BLE001
        result = f"raises {type(error).__name__}: {str(error)[:140]}"
    print(f"{label}: {result}")


def interior(bounds, region):
    def run():
        out = tio.ZNormalization(masking_method=bounds)(tio.ScalarImage(tensor=image))
        inside = out.data[(slice(None), *region)]
        return f"shape kept {out.data.shape == image.shape}, mean {inside.mean():.4f}, std {inside.std():.4f} inside the region"

    return run


attempt("2 voxels at both ends of every axis", interior(2, (slice(2, -2),) * 3))
attempt("(1, 2, 3), per axis", interior((1, 2, 3), (slice(1, -1), slice(2, -2), slice(3, -3))))
attempt("(0, 1, 2, 3, 4, 5), lower and upper per axis", interior((0, 1, 2, 3, 4, 5), (slice(0, -1), slice(2, -3), slice(4, -5))))
attempt("bounds that leave nothing (5)", interior(5, (slice(0, 10),) * 3))
print("text mentions bounds:", "Integer bounds" in (tio.transforms.preprocessing.intensity.normalization_transform.NormalizationTransform.__doc__ or ""))
