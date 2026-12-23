# title: Things to settle in version 2 before a release (main only)
# refs: main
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

print("\n4. LabelsToImage followed by a transform that moves the origin:")
seg = tio.LabelMap((image > 500).float(), affine=OBLIQUE)
for name, transform in {
    "Crop": tio.Crop(cropping=(2, 0, 0, 0, 0, 0)),
    "Pad": tio.Pad(padding=(3, 0, 0, 0, 0, 0)),
    "Reorient": tio.Reorient("LPS"),
    "Resize": tio.Resize(6),
    "Transpose": tio.Transpose(),
    "Resample": tio.Resample(2),
}.items():

    def together(transform=transform):
        alone = transform(tio.Subject(seg=seg)).seg.affine.numpy()
        out = tio.Compose([tio.LabelsToImage(), transform])(tio.Subject(seg=seg))
        gap = np.linalg.norm(out.seg.affine.numpy()[:3, 3] - alone[:3, 3])
        same = np.allclose(out.seg.affine.numpy(), alone, atol=1e-4)
        other = np.allclose(out.image_from_labels.affine.numpy(), alone, atol=1e-4)
        return f"label map {ok(same)}, new image {ok(other)}, origin off by {gap:.1f} mm"

    attempt(f"  {name}", together)

print("\n5. Elastic displacement in mm: same anatomy stored as RAS and as LPS:")
control = torch.zeros(7, 7, 7, 3)
control[1:-1, 1:-1, 1:-1, 0] = 3.0  # 3 mm along the first component
big = tio.ScalarImage(smooth_image((20, 20, 20)), affine=make_affine((1, 1, 1)))
lps = tio.Reorient("LPS")(big)


def elastic():
    one = tio.ElasticDeformation(control_points=control)(big).data
    two = tio.Reorient("RAS")(tio.ElasticDeformation(control_points=control)(lps)).data
    core = (slice(None), slice(6, 14), slice(6, 14), slice(6, 14))
    moved = (one - big.data)[core].abs().mean()
    gap = (one - two)[core].abs().mean()
    return f"{ok(gap < 0.1 * moved)}, the two results differ by {gap:.1f} on average; the deformation itself changes {moved:.1f}"


attempt("  same control points", elastic)

print("\n6. Undo after CropOrPad:")
for target in (6, 14):

    def undo(target=target):
        out = tio.CropOrPad(target)(tio.Subject(t1=tio.ScalarImage(image, affine=OBLIQUE)))
        names = [t.name for t in out.applied_transforms]
        back = out.apply_inverse_transform().t1
        same = tuple(back.spatial_shape) == shape and np.allclose(back.affine.numpy(), OBLIQUE, atol=1e-4)
        return f"history {names}, undone: shape {tuple(back.spatial_shape)}, {ok(same)}"

    attempt(f"  CropOrPad({target})", undo)

print("\n7. Normalize with in_min above in_max:")
attempt("  in_min=500, in_max=100", lambda: tio.Normalize(in_min=500, in_max=100)(image).unique().tolist())

print("\n8. DataLoader with workers, pickling:")


class Subjects(torch.utils.data.Dataset):
    def __len__(self):
        return 4

    def __getitem__(self, index):
        transform = tio.Compose([tio.Affine(degrees=10), tio.Noise(), tio.Normalize()])
        return transform(tio.Subject(t1=tio.ScalarImage(image + index), age=index))


def load():
    loader = tio.SubjectsLoader(Subjects(), batch_size=2, num_workers=2)
    return [tuple(batch.t1.data.shape) for batch in loader]


attempt("  SubjectsLoader, num_workers=2", load)
import pickle  # noqa: E402

attempt("  pickle a Compose", lambda: type(pickle.loads(pickle.dumps(tio.Compose([tio.Affine(degrees=(1, 5)), tio.Noise()])))).__name__)
