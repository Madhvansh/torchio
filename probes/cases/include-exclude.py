# title: Which transforms change an image that was excluded?
# refs: main | 1516 | 1521 | 1516+1521 | 1527 | 1551 | ready | all
from common import *

shape = (12, 10, 8)
other = make_affine(spacing=(2.0, 1.0, 1.0), origin=(5, 5, 5))
target = tio.ScalarImage(torch.zeros(1, 9, 9, 9), affine=other)


def subject(**extra):
    generator = torch.Generator().manual_seed(1)
    seg = torch.zeros(1, *shape)
    seg[:, 1:5, 1:5, 1:5] = 2
    seg[:, 7:9, 7:9, 2:4] = 2
    seg[:, 6:10, 2:5, 5:7] = 7
    return tio.Subject(
        a=tio.ScalarImage(torch.rand(1, *shape, generator=generator) + 1),
        seg_a=tio.LabelMap(seg.clone()),
        b=tio.ScalarImage(torch.rand(1, *shape, generator=generator) + 1),
        seg_b=tio.LabelMap(seg.clone()),
        **extra,
    )


landmarks = torch.linspace(0, 100, 13)
control = torch.zeros(7, 7, 7, 3)
control[2:5, 2:5, 2:5] = 2.0
transforms = {
    "Affine": lambda k: tio.Affine(degrees=20, **k),
    "Anisotropy": lambda k: tio.Anisotropy(axes=(0,), downsampling=3, **k),
    "BiasField": lambda k: tio.BiasField(**k),
    "Blur": lambda k: tio.Blur(std=2, **k),
    "Clamp": lambda k: tio.Clamp(out_min=1.4, out_max=1.6, **k),
    "Contour": lambda k: tio.Contour(**k),
    "CopyAffine": lambda k: tio.CopyAffine("ref", **k),
    "Crop": lambda k: tio.Crop(cropping=1, **k),
    "CropOrPad": lambda k: tio.CropOrPad((9, 11, 8), **k),
    "ElasticDeformation": lambda k: tio.ElasticDeformation(control_points=control, **k),
    "EnsureShapeMultiple": lambda k: tio.EnsureShapeMultiple(8, **k),
    "Flip": lambda k: tio.Flip(axes=0, **k),
    "Gamma": lambda k: tio.Gamma(log_gamma=0.5, **k),
    "Ghosting": lambda k: tio.Ghosting(intensity=1.0, **k),
    "HistogramStandardization": lambda k: tio.HistogramStandardization(landmarks, **k),
    "KeepLargestComponent": lambda k: tio.KeepLargestComponent(**k),
    "Lambda": lambda k: tio.Lambda(lambda x: x + 1, **k),
    "Mask": lambda k: tio.Mask(masking_method=lambda x: x > 1.5, **k),
    "Motion": lambda k: tio.Motion(**k),
    "Noise": lambda k: tio.Noise(**k),
    "Normalize": lambda k: tio.Normalize(**k),
    "OneHot": lambda k: tio.OneHot(**k),
    "Pad": lambda k: tio.Pad(padding=1, **k),
    "RemapLabels": lambda k: tio.RemapLabels({2: 5}, **k),
    "RemoveLabels": lambda k: tio.RemoveLabels([2], **k),
    "Reorient": lambda k: tio.Reorient("LPS", **k),
    "Resample": lambda k: tio.Resample(2, **k),
    "Resize": lambda k: tio.Resize(6, **k),
    "SequentialLabels": lambda k: tio.SequentialLabels(**k),
    "Spike": lambda k: tio.Spike(intensity=1.0, **k),
    "Standardize": lambda k: tio.Standardize(**k),
    "Swap": lambda k: tio.Swap(patch_size=2, **k),
    "ToReferenceSpace": lambda k: tio.ToReferenceSpace(target, **k),
    "Transpose": lambda k: tio.Transpose(**k),
}


def same(x, y, tolerance=0.0):
    return (
        x.data.shape == y.data.shape
        and (x.data.float() - y.data.float()).abs().max().item() <= tolerance
        and np.allclose(x.affine.numpy(), y.affine.numpy())
    )


ignored, failed, idle, not_undone = {}, {}, [], {}
for name, build in transforms.items():
    for option in ({"exclude": ["b", "seg_b"]}, {"include": ["a", "seg_a"]}):
        key = next(iter(option))
        torch.manual_seed(0)
        before = subject(ref=target) if name == "CopyAffine" else subject()
        try:
            after = build(option)(before)
        except Exception as error:  # noqa: BLE001
            failed[f"{name} ({key})"] = f"{type(error).__name__}: {str(error)[:90]}"
            continue
        touched = [n for n in ("b", "seg_b") if not same(before[n], after[n])]
        if touched:
            ignored.setdefault(name, []).append(f"{key} -> {', '.join(touched)}")
        if all(same(before[n], after[n]) for n in ("a", "seg_a")):
            idle.append(f"{name} ({key})")
        if name in ("Transpose", "SequentialLabels", "Flip", "Crop", "Pad", "Reorient"):
            back = after.apply_inverse_transform()
            wrong = [n for n in ("b", "seg_b") if not same(before[n], back[n], 1e-3)]
            if wrong:
                not_undone[f"{name} ({key})"] = wrong

print(f"\n{len(transforms)} transforms tried on a subject with a, seg_a, b and seg_b.")
print("Changed b or seg_b although they were left out:")
for name, details in ignored.items():
    print(f"  {name}: {'; '.join(details)}")
print("  (none)" if not ignored else f"  = {len(ignored)} transforms")
print(f"Raised an exception: {failed or 'none'}")
print(f"Changed nothing at all, so not tested: {idle or 'none'}")
print(f"b or seg_b wrong after undoing the transform: {not_undone or 'none'}")

print("\nLabelsToImage(exclude=['seg_a']) must build the image from seg_b:")
seg_a = torch.zeros(1, *shape)
seg_a[:, :3] = 1
seg_b = torch.zeros(1, *shape)
seg_b[:, 9:] = 1
pair = tio.Subject(seg_a=tio.LabelMap(seg_a), seg_b=tio.LabelMap(seg_b))
for label, keywords in (("no label_key", {}), ("label_key='seg_b'", {"label_key": "seg_b"})):

    def which(keywords=keywords):
        out = tio.LabelsToImage(
            mean=[0, 100], std=[0, 0], exclude=["seg_a"], **keywords
        )(pair)
        image = out.image_from_labels.data
        return "used seg_b, ok" if image[0, 11, 0, 0] > 50 else "used seg_a, WRONG"

    attempt(f"  {label}", which)
