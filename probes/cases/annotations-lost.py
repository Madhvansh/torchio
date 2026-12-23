# title: Points, boxes, metadata and image subclasses after a transform
# refs: main | 1501 | stack
from common import *

shape = (12, 10, 8)
image = smooth_image(shape)

print("\n1. Points and boxes of a subject, after a transform:")
subject = tio.Subject(
    t1=tio.ScalarImage(image, affine=OBLIQUE),
    marks=tio.Points(torch.tensor([[1.0, 2.0, 3.0]]), affine=OBLIQUE),
    boxes=tio.BoundingBoxes(
        torch.tensor([[1.0, 1.0, 1.0, 4.0, 4.0, 4.0]]),
        format=tio.BoundingBoxFormat.IJKIJK,
        affine=OBLIQUE,
    ),
    age=42,
)
print("  before:", list(subject), "metadata:", subject.metadata)
for name, transform in {
    "Flip": tio.Flip(),
    "Noise": tio.Noise(),
    "Affine": tio.Affine(degrees=10),
    "CropOrPad": tio.CropOrPad(8),
    "Compose([Flip, Noise])": tio.Compose([tio.Flip(), tio.Noise()]),
}.items():

    def kept(transform=transform):
        out = transform(subject)
        return f"{list(out)}, metadata: {out.metadata}"

    attempt(f"  after {name}", kept)

print("\n2. Metadata of an image (protocol='MPRAGE'), after a transform:")
tagged = tio.Subject(t1=tio.ScalarImage(image, protocol="MPRAGE"))
print("  before:", tagged.t1.metadata)
for name, transform in {"Flip": tio.Flip(), "Noise": tio.Noise(), "CropOrPad": tio.CropOrPad(8)}.items():
    attempt(f"  after {name}", lambda t=transform: t(tagged).t1.metadata)

print("\n3. A subclass of ScalarImage:")


class Scan(tio.ScalarImage):
    """An image class of the user's own."""


for name, transform in {
    "Noise": tio.Noise(std=1000.0),
    "Normalize": tio.Normalize(),
    "Flip": tio.Flip(),
}.items():

    def changed(transform=transform):
        out = transform(tio.Subject(t1=Scan(image))).t1
        return f"data changed: {not torch.equal(out.data, image)}, class {type(out).__name__}"

    attempt(f"  {name}", changed)
