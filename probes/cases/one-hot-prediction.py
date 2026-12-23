# title: OneHot: undo it on a map with one class, and on a prediction that was never encoded
# refs: main | 1538 | 1538p
from common import *

seg = torch.zeros(1, 4, 4, 4)
seg[0, :2] = 1

print("\n1. A map with only background, encoded and restored:")
for number in (-1, 1, 2):
    empty = tio.Subject(seg=tio.LabelMap(torch.zeros(1, 4, 4, 4)))
    back = tio.OneHot(num_classes=number)(empty).apply_inverse_transform().seg.data
    print(f"   num_classes={number}: {ok(not back.any())}, labels {back.unique().tolist()}")

print("\n2. The recipe in docs/how-to/tta.md, with a prediction that is a label map with one channel:")
done = tio.Compose([tio.Flip(axes=0), tio.OneHot()])(tio.Subject(seg=tio.LabelMap(seg)))
prediction = tio.Subject(pred=tio.LabelMap(seg.flip(1)))
prediction.applied_transforms = done.applied_transforms
back = prediction.apply_inverse_transform(ignore_intensity=True).pred.data
print(f"   {ok(torch.equal(back.float(), seg))}, {int(back.sum())} of {int(seg.sum())} foreground voxels are left")

print("\n3. The same recipe, with one channel per class:")
encoded = torch.cat([1 - seg, seg]).flip(1)
prediction = tio.Subject(pred=tio.LabelMap(encoded))
prediction.applied_transforms = done.applied_transforms
back = prediction.apply_inverse_transform(ignore_intensity=True).pred.data
print(f"   {ok(torch.equal(back.float(), seg))}, {int(back.sum())} of {int(seg.sum())} foreground voxels are left")
