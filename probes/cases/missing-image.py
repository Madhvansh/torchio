# title: A DataLoader over subjects of which one has no T2 image
# refs: main | 1527 | 1549 | 1549p | 1551 | 1551p | ready | all
import torch
import torchio as tio


class Subjects(torch.utils.data.Dataset):
    """Ten subjects. Number 4 has only a T1 image."""

    def __init__(self, transform):
        self.transform = transform

    def __len__(self):
        return 10

    def __getitem__(self, index):
        images = {"t1": tio.ScalarImage(torch.rand(1, 8, 8, 8))}
        if index != 4:
            images["t2"] = tio.ScalarImage(torch.rand(1, 8, 8, 8))
        return self.transform(tio.Subject(**images))


for name, transform in {
    "Reorient": tio.Reorient("LPS", include=["t2"]),
    "Compose([Noise, Reorient])": tio.Compose([tio.Noise(std=1), tio.Reorient("LPS", include=["t2"])]),
    "Compose([Noise, CropOrPad])": tio.Compose([tio.Noise(std=1), tio.CropOrPad(6, include=["t2"])]),
    "Compose([Noise, EnsureShapeMultiple])": tio.Compose([tio.Noise(std=1), tio.EnsureShapeMultiple(5, include=["t2"])]),
    "Compose([Noise, Flip])": tio.Compose([tio.Noise(std=1), tio.Flip(include=["t2"])]),
}.items():
    loader = torch.utils.data.DataLoader(Subjects(transform), batch_size=None)
    try:
        result = f"{sum(1 for _ in loader)} of 10 subjects arrive, no error"
    except Exception as error:  # noqa: BLE001
        result = f"raises {type(error).__name__}"
    print(f"{name}, the second one with include=['t2']: {result}" if "Compose" in name else f"{name}(include=['t2']): {result}")
