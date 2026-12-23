# title: LabelsToImage and then a transform that changes the affine, in one Compose
# refs: main | ready | stack
from common import *

labels = torch.ones(1, 10, 10, 10)
affine = np.diag([2.0, 2.0, 2.0, 1.0])
seg = tio.LabelMap(labels, affine=affine)


def facts(image):
    return f"origin {[round(float(v), 1) for v in image.affine.origin]}, spacing {[round(float(v), 1) for v in image.affine.spacing]}"


for name, transform in {
    "Crop(cropping=(1, 0, 0, 0, 0, 0))": tio.Crop(cropping=(1, 0, 0, 0, 0, 0)),
    "Pad(padding=(1, 0, 0, 0, 0, 0))": tio.Pad(padding=(1, 0, 0, 0, 0, 0)),
    "Reorient('LAS')": tio.Reorient("LAS"),
    "Resize(5)": tio.Resize(5),
    "Transpose()": tio.Transpose(),
    "CropOrPad(8)": tio.CropOrPad(8),
    "Resample(4)": tio.Resample(4),
}.items():
    print(f"\n{name}, 10 x 10 x 10 voxels of 2 mm")
    subject = tio.Subject(seg=seg)
    alone = transform(subject)
    one_by_one = transform(tio.LabelsToImage()(subject))
    together = tio.Compose([tio.LabelsToImage(), transform])(subject)
    print("  without LabelsToImage:       ", facts(alone.seg))
    print("  LabelsToImage, then transform:", facts(one_by_one.seg))
    good = np.allclose(together.seg.affine.numpy(), alone.seg.affine.numpy())
    print("  both in one Compose:          ", facts(together.seg), ok(good))
