# title: Five faults on main that no pull request covers, as short as possible
# refs: main | all | everything
import numpy as np
import torch
import torchio as tio

print("1. Resample")


# [1]
def ball(size, spacing, start):
    """A ball of 5 mm around the point (12, 12, 12) mm."""
    x = torch.arange(size) * spacing + start
    i, j, k = torch.meshgrid(x, x, x, indexing="ij")
    inside = (i - 12) ** 2 + (j - 12) ** 2 + (k - 12) ** 2 < 25
    affine = np.diag([spacing, spacing, spacing, 1.0])
    affine[:3, 3] = start
    return tio.ScalarImage(inside.float()[None], affine=affine)


def center(image):
    index = torch.nonzero(image.data[0] > 0.5).double().mean(dim=0).numpy()
    return (index * image.spacing + image.origin).round(1).tolist()


subject = tio.Subject(ct=ball(25, 1.0, 0.0), pet=ball(23, 2.0, -4.0))
print("before:", center(subject.ct), center(subject.pet))
result = tio.Resample("ct")(subject)
print("after: ", center(result.ct), center(result.pet))
# [/1]

print("\n2. ElasticDeformation on a single slice")
# [2]
for shape in ((1, 64, 64, 64), (1, 64, 64, 1)):
    image = tio.ScalarImage(torch.rand(shape))
    result = tio.ElasticDeformation()(image)
    largest = (result.data - image.data).abs().max().item()
    print(shape, f"- largest change of a voxel: {largest:.4f}")
# [/2]

print("\n3. Flip")
# [3]
to_pir = np.array([[0, 0, 1, 0], [-1, 0, 0, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])
subject = tio.Subject(
    t1=tio.ScalarImage(torch.rand(1, 4, 4, 4)),
    t2=tio.ScalarImage(torch.rand(1, 4, 4, 4), affine=to_pir),
)
result = tio.Flip(axes="Left")(subject)
for name in ("t1", "t2"):
    before, after = subject.images[name], result.images[name]
    flipped = [a for a in range(3) if torch.equal(after.data, before.data.flip(a + 1))]
    print(name, "stored as", "".join(before.affine.orientation), "- flipped axis", flipped)
# [/3]

print("\n4. LabelsToImage and Crop in one Compose")
# [4]
labels = tio.LabelMap(torch.ones(1, 10, 10, 10), affine=np.diag([2, 2, 2, 1.0]))
subject = tio.Subject(seg=labels)
crop = tio.Crop(cropping=(1, 0, 0, 0, 0, 0))
print("crop:                       ", crop(subject).seg.origin)
print("labels to image, then crop: ", tio.Compose([tio.LabelsToImage(), crop])(subject).seg.origin)
# [/4]

print("\n5. CropOrPad")
# [5]
subject = tio.Subject(
    small=tio.ScalarImage(torch.rand(1, 10, 10, 10)),
    big=tio.ScalarImage(torch.rand(1, 20, 20, 20)),
)
result = tio.CropOrPad(16)(subject)
print(result.small.spatial_shape, result.big.spatial_shape)
# [/5]
