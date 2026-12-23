"""Helpers shared by the small comparison scripts.

World coordinates are RAS+ in TorchIO and NIfTI, and LPS+ in SimpleITK.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import SimpleITK as sitk
import torch

import torchio as tio

warnings.simplefilter("ignore")
torch.set_printoptions(precision=4, sci_mode=False, linewidth=140)
np.set_printoptions(precision=4, suppress=True, linewidth=140)

FLIP = np.diag([-1.0, -1.0, 1.0, 1.0])


def rotation(degrees):
    """Rz @ Ry @ Rx, right-handed, in world axes."""
    a, b, c = np.radians(degrees)
    rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return rz @ ry @ rx


def make_affine(spacing=(1.0, 1.5, 3.0), degrees=(0, 0, 0), origin=(-12.0, 7.0, 30.0)):
    affine = np.eye(4)
    affine[:3, :3] = rotation(degrees) @ np.diag(spacing)
    affine[:3, 3] = origin
    return affine


OBLIQUE = make_affine(degrees=(20, -15, 35))


def rigid(affine, shape, degrees=(0, 0, 0), translation=(0, 0, 0), scales=(1, 1, 1)):
    """World matrix that moves the content: scale, rotate about the center, shift."""
    center = (affine @ np.array([*((np.array(shape) - 1) / 2), 1.0]))[:3]
    matrix = np.eye(4)
    matrix[:3, :3] = rotation(degrees) @ np.diag(scales)
    matrix[:3, 3] = center - matrix[:3, :3] @ center + np.array(translation)
    return matrix


def to_sitk(array, affine):
    """A 3D array (i, j, k) and a RAS affine as a SimpleITK image."""
    image = sitk.GetImageFromArray(np.ascontiguousarray(np.asarray(array).T))
    lps = FLIP @ np.asarray(affine, dtype=np.float64)
    spacing = np.linalg.norm(lps[:3, :3], axis=0)
    image.SetSpacing(spacing.tolist())
    image.SetDirection((lps[:3, :3] / spacing).ravel().tolist())
    image.SetOrigin(lps[:3, 3].tolist())
    return image


def sitk_transform(world_out_to_in):
    lps = FLIP @ np.asarray(world_out_to_in) @ FLIP
    transform = sitk.AffineTransform(3)
    transform.SetMatrix(lps[:3, :3].ravel().tolist())
    transform.SetTranslation(lps[:3, 3].tolist())
    return transform


def sitk_resample(
    array, affine, out_shape=None, out_affine=None, moved=None, order=1, fill=0.0
):
    """Resample with SimpleITK. `moved` is the world matrix that moves the content."""
    out_shape = np.shape(array) if out_shape is None else out_shape
    out_affine = affine if out_affine is None else out_affine
    if moved is None or isinstance(moved, np.ndarray):
        inverse = np.eye(4) if moved is None else np.linalg.inv(moved)
        moved = sitk_transform(inverse)
    reference = to_sitk(np.zeros(out_shape, dtype=np.float32), out_affine)
    interpolator = {
        0: sitk.sitkNearestNeighbor,
        1: sitk.sitkLinear,
        3: sitk.sitkBSpline3,
    }[order]
    image = to_sitk(np.asarray(array, dtype=np.float64), affine)
    out = sitk.Resample(image, reference, moved, interpolator, float(fill))
    return sitk.GetArrayFromImage(out).T


def smooth_image(shape, seed=0, channels=1, low=100.0, high=1000.0):
    """Random smooth intensities, far from zero so that darkening shows."""
    generator = torch.Generator().manual_seed(seed)
    coarse = torch.rand(1, channels, 5, 5, 5, generator=generator)
    size = [max(s, 1) for s in shape]
    fine = torch.nn.functional.interpolate(
        coarse, size=size, mode="trilinear", align_corners=True
    )[0]
    return fine * (high - low) + low


def coordinates_image(shape):
    """Three channels that hold the voxel indices i, j and k."""
    return torch.stack(
        torch.meshgrid(*[torch.arange(float(s)) for s in shape], indexing="ij")
    )


def attempt(label, function):
    """Print what a call gives, or the exception it raises."""
    try:
        result = function()
    except Exception as error:  # noqa: BLE001
        text = str(error).split("\n")[0][:150]
        result = f"raises {type(error).__name__}: {text}"
    print(f"{label}: {result}")
    return result


def ok(condition):
    return "ok" if condition else "WRONG"


source = Path(tio.__file__).resolve()
print(f"torchio imported from {source.parents[2].name}/{'/'.join(source.parts[-3:])}")
