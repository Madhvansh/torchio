# title: Reorient with images in different orientations, against NiBabel
# refs: main | 1522 | 1551
import nibabel as nib

from common import *


def image(shape, codes, seed, kind=tio.ScalarImage):
    """A random oblique image whose axes point (roughly) along `codes`."""
    ras = nib.Nifti1Image(np.random.default_rng(seed).random(shape), OBLIQUE)
    wanted = nib.orientations.axcodes2ornt(codes)
    start = nib.orientations.io_orientation(OBLIQUE)
    moved = ras.as_reoriented(nib.orientations.ornt_transform(start, wanted))
    data = torch.as_tensor(np.array(moved.dataobj), dtype=torch.float32)[None]
    if kind is tio.LabelMap:
        data = (data > 0.5).float()
    return kind(data, affine=moved.affine)


def expected(img, codes):
    nifti = nib.Nifti1Image(img.data[0].numpy(), img.affine.numpy())
    start = nib.orientations.io_orientation(nifti.affine)
    turn = nib.orientations.ornt_transform(start, nib.orientations.axcodes2ornt(codes))
    return nifti.as_reoriented(turn)


def compare(before, after, codes):
    want = expected(before, codes)
    data = np.array_equal(after.data[0].numpy(), np.asarray(want.dataobj, dtype=np.float32))
    place = np.allclose(after.affine.numpy(), want.affine, atol=1e-4)
    return f"{ok(data and place)} (voxels {ok(data)}, affine {ok(place)}, now {''.join(after.affine.orientation)})"


def subject():
    return tio.Subject(
        t1=image((8, 9, 10), "RAS", 0),
        t2=image((8, 9, 10), "LPI", 1),
        seg=image((8, 9, 10), "SRA", 2, tio.LabelMap),
    )


for codes in ("RAS", "LPS", "PSR"):
    print(f"\nOne subject, three images stored as RAS, LPI and SRA, Reorient({codes!r}):")
    before = subject()
    out = attempt("  runs", lambda codes=codes: tio.Reorient(codes)(before))
    if isinstance(out, str):
        continue
    for name in ("t1", "t2", "seg"):
        attempt(f"  {name}", lambda n=name, c=codes: compare(before[n], out[n], c))

    def undo(out=out, before=before):
        back = out.apply_inverse_transform()
        good = [
            torch.equal(back[n].data, before[n].data)
            and np.allclose(back[n].affine.numpy(), before[n].affine.numpy(), atol=1e-4)
            for n in ("t1", "t2", "seg")
        ]
        return dict(zip(("t1", "t2", "seg"), map(ok, good)))

    attempt("  undone", undo)

print("\nA batch of two subjects stored as RAS and LPI (cubic, so that they stack):")
subjects = [
    tio.Subject(t1=image((9, 9, 9), codes, seed)) for seed, codes in enumerate(("RAS", "LPI"))
]


def batch():
    out = tio.Reorient("RAS")(tio.SubjectsBatch.from_subjects(subjects)).unbatch()
    return [compare(b.t1, a.t1, "RAS") for b, a in zip(subjects, out)]


attempt("  result", batch)

print("\nExcluded image:")
before = subject()


def excluded():
    out = tio.Reorient("LPS", exclude=["t2"])(before)
    same = torch.equal(out.t2.data, before.t2.data)
    back = out.apply_inverse_transform()
    restored = torch.equal(back.t1.data, before.t1.data)
    return f"t2 untouched: {ok(same)}, t1: {compare(before.t1, out.t1, 'LPS')}, t1 undone: {ok(restored)}"


attempt("  exclude=['t2']", excluded)
