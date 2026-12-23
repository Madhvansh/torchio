# title: Version 1: copying an image class with an argument of its own, and own entries after a crop
# refs: v1 | 1445 | 1445p
import copy
import warnings

import torch
import torchio as tio

warnings.simplefilter("ignore")


def attempt(label, function):
    try:
        result = function()
    except Exception as error:  # noqa: BLE001
        result = f"raises {type(error).__name__}: {str(error)[:140]}"
    print(f"{label}: {result}")


class Scan(tio.ScalarImage):
    """A class that needs a `site` and stores it as an entry of the image."""

    def __init__(self, *args, site, **kwargs):
        super().__init__(*args, site=site, **kwargs)


scan = Scan(tensor=torch.rand(1, 8, 8, 8), site="A")
print()
attempt("copy.copy", lambda: copy.copy(scan)["site"])
attempt("RandomNoise", lambda: tio.RandomNoise()(tio.Subject(t1=scan)).t1["site"])
attempt("Crop", lambda: tio.Crop(2)(tio.Subject(t1=scan)).t1["site"])
attempt("UniformSampler", lambda: next(tio.UniformSampler(4)(tio.Subject(t1=scan))).t1["site"])


def image(**entries):
    return tio.ScalarImage(tensor=torch.rand(1, 8, 8, 8), **entries)


def loader(transform):
    subjects = [tio.Subject(t1=image(age=30)), tio.Subject(t1=image())]
    dataset = tio.SubjectsDataset(subjects, transform=transform)
    return sorted(next(iter(tio.SubjectsLoader(dataset, batch_size=2)))["t1"])


print("\nTwo subjects, only the first image has an entry 'age'. Entries of the batch:")
attempt("  no transform", lambda: loader(None))
attempt("  CropOrPad(4)", lambda: loader(tio.CropOrPad(4)))
