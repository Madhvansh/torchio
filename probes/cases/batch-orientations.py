# title: Reorient on a batch whose subjects are stored in different orientations
# refs: main | 1522 | everything
from common import *

x = torch.rand(1, 4, 5, 6)
lps = np.diag([-1.0, -1.0, 1.0, 1.0])
subjects = [tio.Subject(t1=tio.ScalarImage(x)), tio.Subject(t1=tio.ScalarImage(x, affine=lps))]


def names(items):
    return ["".join(item.t1.orientation) for item in items]


print("\nstored as:                   ", names(subjects))
print("Reorient('LPS'), one by one: ", names([tio.Reorient("LPS")(s) for s in subjects]))


def as_batch():
    batch = tio.Reorient("LPS")(tio.SubjectsBatch.from_subjects(subjects))
    done = batch.unbatch()
    return f"{names(done)}, undone: {names([s.apply_inverse_transform() for s in done])}"


attempt("Reorient('LPS'), as a batch  ", as_batch)
