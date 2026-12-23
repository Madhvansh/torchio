# title: Every transform on many kinds of input, compared with main
# refs: main
"""Runs each transform on each input with a fixed seed and stores the result.

On main it lists what fails. On a pull request it lists only what differs from
main. Differences are not faults by themselves: a fix changes results too.
"""

import os
import pickle
import time

from common import *
from torchio.transforms.intensity.histogram_standardization import (
    compute_histogram_landmarks,
)

SHARED = Path(os.environ["SHARED"])
REF = os.environ["REF"]
SHAPE = (16, 18, 20)


def labels(shape, count=4, seed=1):
    smooth = smooth_image(shape, seed=seed, low=0, high=1)
    rank = smooth.flatten().argsort().argsort().reshape(smooth.shape)
    return (rank * count // rank.numel()).to(torch.uint8)


def subject(shape=SHAPE, seed=0, channels=1, spacing=(1.0, 1.5, 3.0), low=100, high=1000, **more):
    affine = make_affine(spacing, degrees=(20, -15, 35))
    return tio.Subject(
        t1=tio.ScalarImage(smooth_image(shape, seed, channels, low, high), affine=affine),
        seg=tio.LabelMap(labels(shape, seed=seed + 1), affine=affine),
        **more,
    )


def typed(image_type, label_type):
    base = subject()
    return tio.Subject(
        t1=tio.ScalarImage(base.t1.data.to(image_type), affine=base.t1.affine),
        seg=tio.LabelMap(base.seg.data.to(label_type), affine=base.seg.affine),
    )


def batch():
    ranges = ((0, 1), (100, 1000), (-50, 50))
    spacings = ((1, 1, 1), (2, 2, 2), (0.8, 1.2, 3))
    subjects = [
        subject(seed=i, spacing=spacings[i], low=ranges[i][0], high=ranges[i][1], age=i)
        for i in range(3)
    ]
    return tio.SubjectsBatch.from_subjects(subjects)


INPUTS = {
    "subject": lambda: subject(age=42, name="a", tags=["x"], weights=torch.tensor([1.0, 2.0])),
    "one slice": lambda: subject((20, 24, 1)),
    "one slice, first axis": lambda: subject((1, 24, 20)),
    "four channels": lambda: subject(channels=4),
    "int16 image": lambda: typed(torch.int16, torch.int64),
    "uint8 image, bool labels": lambda: typed(torch.uint8, torch.bool),
    "float64 image": lambda: typed(torch.float64, torch.float32),
    "label map only": lambda: tio.Subject(seg=subject().seg),
    "scalar image": lambda: subject().t1,
    "tensor": lambda: smooth_image(SHAPE),
    "numpy array": lambda: smooth_image(SHAPE).numpy(),
    "dict of tensors": lambda: {"t1": smooth_image(SHAPE), "seg": labels(SHAPE), "id": "x"},
    "NiBabel image": lambda: __import__("nibabel").Nifti1Image(smooth_image(SHAPE)[0].numpy(), OBLIQUE),
    "SimpleITK image": lambda: to_sitk(smooth_image(SHAPE)[0].numpy(), OBLIQUE),
    "batch of three": batch,
    "two images, same grid": lambda: tio.Subject(t2=subject(seed=5).t1, **subject().images),
}


def double(x):
    return x * 2


def above_mean(x):
    return x > x.mean()


landmarks = compute_histogram_landmarks([subject(seed=i).t1 for i in range(3)])
reference = tio.ScalarImage(smooth_image((12, 12, 12)), affine=make_affine((2, 2, 2)))
TRANSFORMS = {
    "Affine": lambda: tio.Affine(scales=(0.9, 1.1), degrees=(-10, 10), translation=(-3, 3)),
    "Affine, cubic": lambda: tio.Affine(degrees=(-10, 10), image_interpolation="cubic"),
    "Affine, no change": lambda: tio.Affine(degrees=(0, 0), scales=(1, 1), translation=(0, 0)),
    "Affine, p=0.5": lambda: tio.Affine(degrees=(-10, 10), p=0.5),
    "ElasticDeformation": lambda: tio.ElasticDeformation(),
    "Spatial, affine first": lambda: tio.Spatial(degrees=(-10, 10), max_displacement=4),
    "Spatial, elastic first": lambda: tio.Spatial(degrees=(-10, 10), max_displacement=4, affine_first=False),
    "Resample(2)": lambda: tio.Resample(2),
    "Resample(0.7)": lambda: tio.Resample(0.7),
    "Resample(2, antialias)": lambda: tio.Resample(2, antialias=True),
    "Resample(2, cubic)": lambda: tio.Resample(2, image_interpolation="cubic"),
    "Resample(reference)": lambda: tio.Resample((tuple(reference.spatial_shape), reference.affine.numpy())),
    "ToReferenceSpace": lambda: tio.ToReferenceSpace(reference),
    "Flip": lambda: tio.Flip(axes=(0, 1, 2), flip_probability=0.5),
    "Flip('Left')": lambda: tio.Flip(axes="Left"),
    "Crop": lambda: tio.Crop(cropping=(0, 0, 2, 1, 0, 0)),
    "Pad": lambda: tio.Pad(padding=(1, 2, 0, 3, 0, 0)),
    "Pad, reflect": lambda: tio.Pad(padding=(0, 0, 0, 3, 0, 0), padding_mode="reflect"),
    "CropOrPad": lambda: tio.CropOrPad((12, 22, 20)),
    "EnsureShapeMultiple": lambda: tio.EnsureShapeMultiple(8),
    "EnsureShapeMultiple, crop": lambda: tio.EnsureShapeMultiple((1, 8, 1), method="crop"),
    "Reorient('LPS')": lambda: tio.Reorient("LPS"),
    "Reorient('SRP')": lambda: tio.Reorient("SRP"),
    "Resize": lambda: tio.Resize((12, 12, 12)),
    "Transpose": lambda: tio.Transpose(),
    "Anisotropy": lambda: tio.Anisotropy(downsampling=(2, 3)),
    "CopyAffine('t1')": lambda: tio.CopyAffine("t1"),
    "Normalize": lambda: tio.Normalize(),
    "Normalize(5, 95)": lambda: tio.Normalize(percentile_low=5, percentile_high=95),
    "Normalize(in_min, in_max)": lambda: tio.Normalize(in_min=0, in_max=500),
    "Normalize(in_min)": lambda: tio.Normalize(in_min=0),
    "Normalize(mask name)": lambda: tio.Normalize(masking_method="seg"),
    "Normalize(mask function)": lambda: tio.Normalize(masking_method=above_mean),
    "Normalize(per_instance=False)": lambda: tio.Normalize(per_instance=False),
    "Standardize": lambda: tio.Standardize(),
    "Standardize(mask name)": lambda: tio.Standardize(masking_method="seg"),
    "Standardize(mask function)": lambda: tio.Standardize(masking_method=above_mean),
    "Standardize(per_instance=False)": lambda: tio.Standardize(per_instance=False),
    "Mask": lambda: tio.Mask(masking_method="seg"),
    "Blur(std=1)": lambda: tio.Blur(std=1.0),
    "Blur(range)": lambda: tio.Blur(std=(0.5, 2)),
    "Gamma": lambda: tio.Gamma(log_gamma=(-0.3, 0.3)),
    "Clamp": lambda: tio.Clamp(out_min=200, out_max=800),
    "Noise": lambda: tio.Noise(std=(1, 5)),
    "Noise, p=0.5": lambda: tio.Noise(std=(1, 5), p=0.5),
    "Noise, Rician": lambda: tio.Noise(std=(1, 5), rician=True),
    "BiasField": lambda: tio.BiasField(),
    "Motion": lambda: tio.Motion(),
    "Ghosting": lambda: tio.Ghosting(intensity=(0.5, 1)),
    "Spike": lambda: tio.Spike(intensity=(1, 3)),
    "Swap": lambda: tio.Swap(patch_size=(4, 4, 1), num_iterations=5),
    "HistogramStandardization": lambda: tio.HistogramStandardization(landmarks),
    "PCA": lambda: tio.PCA(),
    "LabelsToImage": lambda: tio.LabelsToImage(),
    "OneHot": lambda: tio.OneHot(),
    "RemapLabels": lambda: tio.RemapLabels({1: 5, 2: 7}),
    "RemoveLabels": lambda: tio.RemoveLabels([1]),
    "KeepLargestComponent": lambda: tio.KeepLargestComponent(),
    "SequentialLabels": lambda: tio.Compose([tio.RemoveLabels([1]), tio.SequentialLabels()]),
    "Contour": lambda: tio.Contour(),
    "Lambda": lambda: tio.Lambda(double),
    "To(float64)": lambda: tio.To(torch.float64),
    "Compose": lambda: tio.Compose([tio.Affine(degrees=(-5, 5)), tio.Noise(std=(1, 5)), tio.Flip(), tio.Normalize()]),
    "OneOf": lambda: tio.OneOf([tio.Flip(), tio.Noise(std=(1, 5))]),
    "SomeOf": lambda: tio.SomeOf([tio.Flip(), tio.Noise(std=(1, 5)), tio.Gamma(log_gamma=(-0.3, 0.3))], num_transforms=2),
}


def content(value):
    """Tensors and plain facts of any output, to compare them between versions."""
    if isinstance(value, (tio.Subject, tio.SubjectsBatch)):
        images = value.images
        facts = {"metadata": repr({k: v for k, v in value.metadata.items()})}
    elif isinstance(value, dict):
        images = {k: v for k, v in value.items() if isinstance(v, torch.Tensor)}
        facts = {"metadata": repr({k: v for k, v in value.items() if k not in images})}
    else:
        images, facts = {"image": value}, {}
    result = {"class": type(value).__name__, **facts, "tensors": {}, "affines": {}}
    for name, image in images.items():
        if isinstance(image, sitk.Image):
            array, affine = sitk.GetArrayFromImage(image).T, np.array(image.GetOrigin())
        elif hasattr(image, "get_fdata"):
            array, affine = np.asarray(image.dataobj), image.affine
        elif isinstance(image, tio.ImagesBatch):
            array, affine = image.data, np.stack([a.numpy() for a in image.affines])
        elif isinstance(image, tio.Image):
            array, affine = image.data, image.affine.numpy()
        else:
            array, affine = image, np.eye(4)
        result["tensors"][name] = torch.as_tensor(np.array(array) if isinstance(array, np.ndarray) else array.detach().clone())
        result["affines"][name] = torch.as_tensor(np.array(affine), dtype=torch.float64)
        result.setdefault("classes", {})[name] = type(image).__name__
    if hasattr(value, "histories"):
        history = value.histories[0]
    else:
        history = getattr(value, "applied_transforms", None)
    if history is not None:
        result["history"] = [t.name for t in history]
    return result


def fail(error):
    return f"{type(error).__name__}: {str(error).splitlines()[0][:110] if str(error) else ''}"


def run():
    results = {}
    for t_name, build in TRANSFORMS.items():
        for i_name, make in INPUTS.items():
            data = make()
            before = content(data)
            record = {}
            try:
                torch.manual_seed(0)
                transform = build()
                out = transform(data)
                record["out"] = content(out)
            except Exception as error:  # noqa: BLE001
                record["error"] = fail(error)
                results[t_name, i_name] = record
                continue
            after = content(data)
            record["input kept"] = all(
                torch.equal(before["tensors"][k], after["tensors"][k])
                and torch.equal(before["affines"][k], after["affines"][k])
                for k in before["tensors"]
            )
            if hasattr(out, "apply_inverse_transform"):
                try:
                    record["undone"] = content(out.apply_inverse_transform())
                except Exception as error:  # noqa: BLE001
                    record["undo error"] = fail(error)
            if isinstance(out, tio.SubjectsBatch):
                try:
                    each = [s.apply_inverse_transform() for s in out.unbatch()]
                    record["undone one by one"] = content(tio.SubjectsBatch.from_subjects(each))
                except Exception as error:  # noqa: BLE001
                    record["undo one by one error"] = fail(error)
            results[t_name, i_name] = record
        try:
            pickle.loads(pickle.dumps(build()))
        except Exception as error:  # noqa: BLE001
            results[t_name, "pickle"] = {"error": fail(error)}
    return results


def difference(old, new):
    """What changed between two outputs, as (kind, size) pairs."""
    found = []
    for key in ("class", "metadata", "history", "classes"):
        if old.get(key) != new.get(key):
            found.append((f"{key}: {old.get(key)} -> {new.get(key)}", None))
    for name in old["tensors"].keys() | new["tensors"].keys():
        if name not in old["tensors"] or name not in new["tensors"]:
            found.append((f"{name} only on one side", None))
            continue
        a, b = old["tensors"][name], new["tensors"][name]
        if a.dtype != b.dtype:
            found.append((f"{name}: {a.dtype} -> {b.dtype}", None))
        if a.shape != b.shape:
            found.append((f"{name}: shape {tuple(a.shape)} -> {tuple(b.shape)}", None))
        elif a.numel():
            x, y = a.double(), b.double()
            spread = (x.max() - x.min()).item() or 1.0
            changed = ((x - y).abs() > 1e-4 * spread) | (x.isnan() != y.isnan())
            if changed.any():
                share = 100 * changed.double().mean().item()
                size = 100 * (x - y).abs().max().item() / spread
                found.append((f"{name}: values", (share, size)))
        p, q = old["affines"][name], new["affines"][name]
        if p.shape != q.shape or not torch.allclose(p, q, atol=1e-4):
            found.append((f"{name}: affine", None))
    return found


start = time.perf_counter()
results = run()
print(f"\n{len(results)} combinations of transform and input in {time.perf_counter() - start:.0f} s")
if REF == "main":
    torch.save(results, SHARED / "broad.pt")
    kinds = {}
    for (t_name, i_name), record in results.items():
        for key in ("error", "undo error", "undo one by one error"):
            if key in record:
                kinds.setdefault((t_name, key, record[key]), []).append(i_name)
        if record.get("input kept") is False:
            kinds.setdefault((t_name, "CHANGES ITS INPUT", ""), []).append(i_name)
        for key in ("out",):
            for name, tensor in record.get(key, {}).get("tensors", {}).items():
                if tensor.is_floating_point() and tensor.isnan().any():
                    kinds.setdefault((t_name, f"gives NaN in {name}", ""), []).append(i_name)
    print("\nWhat fails on main:")
    for (t_name, key, text), names in kinds.items():
        print(f"  {t_name} [{key}] {text}\n      on: {', '.join(names)}")
else:
    old = torch.load(SHARED / "broad.pt", weights_only=False)
    kinds = {}
    for pair, record in results.items():
        t_name, i_name = pair
        before = old.get(pair, {})
        for key in ("error", "undo error", "undo one by one error"):
            if before.get(key) != record.get(key):
                text = f"{key}: {before.get(key, 'none')} -> {record.get(key, 'none')}"
                kinds.setdefault((t_name, text), []).append((i_name, None))
        if before.get("input kept") != record.get("input kept") and "error" not in before and "error" not in record:
            kinds.setdefault((t_name, f"input kept: {record.get('input kept')}"), []).append((i_name, None))
        for key in ("out", "undone", "undone one by one"):
            if key in before and key in record:
                for text, size in difference(before[key], record[key]):
                    label = text if key == "out" else f"{key}, {text}"
                    kinds.setdefault((t_name, label), []).append((i_name, size))
    for pair in old.keys() - results.keys():
        if pair[1] == "pickle":
            kinds.setdefault((pair[0], "can be pickled now"), []).append(("", None))
    print("\nWhat differs from main:" if kinds else "\nNothing differs from main.")
    for (t_name, text), found in kinds.items():
        sizes = [size for _, size in found if size]
        tail = ""
        if sizes:
            tail = f" (up to {max(s[0] for s in sizes):.0f}% of voxels, by up to {max(s[1] for s in sizes):.0f}% of the range)"
        print(f"  {t_name} | {text}{tail}\n      on: {', '.join(name for name, _ in found)}")
