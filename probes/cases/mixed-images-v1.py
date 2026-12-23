# title: Images of different size or orientation in one subject, version 1
# refs: v1
import warnings

import nibabel as nib
import numpy as np
import torch
import torchio as tio

warnings.simplefilter("ignore")


def stored_as(codes, size=12):
    """The same content, stored in another orientation."""
    generator = torch.Generator().manual_seed(0)
    image = nib.Nifti1Image(torch.rand(size, size, size, generator=generator).numpy(), np.eye(4))
    turn = nib.orientations.ornt_transform(
        nib.orientations.io_orientation(np.eye(4)), nib.orientations.axcodes2ornt(codes)
    )
    image = image.as_reoriented(turn)
    return tio.ScalarImage(tensor=torch.as_tensor(np.array(image.dataobj))[None], affine=image.affine)


def attempt(label, function):
    try:
        print(f"  {label}: {function()}")
    except Exception as error:  # noqa: BLE001
        print(f"  {label}: raises {type(error).__name__}: {str(error).strip().splitlines()[0][:110]}")


print("torchio", tio.__version__)
sizes = tio.Subject(small=stored_as("RAS", 10), big=stored_as("RAS", 20))
print("Images of 10 and 20 voxels in one subject:")
for name, transform in {
    "CropOrPad(16)": tio.CropOrPad(16),
    "CropOrPad(16, include=['big'])": tio.CropOrPad(16, include=["big"]),
    "EnsureShapeMultiple(16)": tio.EnsureShapeMultiple(16),
    "EnsureShapeMultiple(16, include=['big'])": tio.EnsureShapeMultiple(16, include=["big"]),
}.items():
    attempt(name, lambda t=transform: {k: tuple(v.spatial_shape) for k, v in t(sizes).items()})
turned = tio.Subject(t1=stored_as("RAS"), t2=stored_as("PIR"))
print("Images stored as RAS and PIR in one subject:")
attempt("ToCanonical()", lambda: {k: "".join(v.orientation) for k, v in tio.ToCanonical()(turned).items()})


def flipped():
    out = tio.RandomFlip(axes=["Left"], flip_probability=1)(turned)
    return {k: "flipped" for k in out}


attempt("RandomFlip(axes=['Left'])", flipped)
