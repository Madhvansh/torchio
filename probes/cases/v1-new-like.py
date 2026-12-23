# title: Version 1: Image.new_like, custom image classes and the path of an image (issue 1391)
# refs: v1 | 1445 | 1445p
import copy
import tempfile
import warnings
from pathlib import Path

import torch
import torchio as tio

warnings.simplefilter("ignore")


def attempt(label, function):
    try:
        result = function()
    except Exception as error:  # noqa: BLE001
        result = f"raises {type(error).__name__}: {str(error)[:140]}"
    print(f"{label}: {result}")


folder = Path(tempfile.mkdtemp())
path = folder / "patient_7.nii.gz"
tio.ScalarImage(tensor=torch.rand(1, 12, 12, 12)).save(path)
subject = tio.Subject(t1=tio.ScalarImage(path), seg=tio.LabelMap(tensor=torch.ones(1, 12, 12, 12)))
subject.load()
subject.t1["scanner"] = "A"


def keys(image):
    return f"path attribute {Path(image.path).name if image.path else None}, ['path'] {Path(image['path']).name if image['path'] else repr(image['path'])}, ['stem'] {image['stem']!r}, own key {image.get('scanner')!r}"


print("\nWhere did the image come from? After loading a file and:")
attempt("  nothing", lambda: keys(subject.t1))
attempt("  copy.copy", lambda: keys(copy.copy(subject.t1)))
attempt("  RandomFlip", lambda: keys(tio.RandomFlip()(subject).t1))
attempt("  Crop", lambda: keys(tio.Crop(2)(subject).t1))
attempt("  UniformSampler", lambda: keys(next(tio.UniformSampler(4)(subject)).t1))


def batch():
    loader = tio.SubjectsLoader([tio.RandomNoise()(subject), tio.RandomNoise()(subject)], batch_size=2)
    first = next(iter(loader))
    return [Path(p).name for p in first["t1"]["path"]], first["t1"]["stem"]


attempt("  SubjectsLoader, batch['t1']['path'] and ['stem']", batch)


class Scan(tio.ScalarImage):
    """An image class with a constructor of its own, as in issue 1391."""

    def __init__(self, tensor, affine, patient):
        super().__init__(tensor=tensor, affine=affine)
        self.patient = patient

    def new_like(self, tensor, affine=None):
        return type(self)(tensor, self.affine if affine is None else affine, self.patient)


scan = tio.Subject(t1=Scan(torch.rand(1, 12, 12, 12), torch.eye(4), "seven"))
print("\nA custom image class with its own constructor and new_like:")
for name, transform in {
    "Crop": tio.Crop(2),
    "Pad": tio.Pad(2),
    "CropOrPad": tio.CropOrPad(8),
    "RandomFlip": tio.RandomFlip(),
    "RandomAffine": tio.RandomAffine(),
    "Resample": tio.Resample(2),
}.items():
    attempt(f"  {name}", lambda t=transform: f"{type(t(scan).t1).__name__}, patient {t(scan).t1.patient}")
