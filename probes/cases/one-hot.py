# title: OneHot and its inverse
# refs: main | 1538
from common import *

shape = (6, 6, 6)
background = torch.zeros(1, *shape)
several = torch.randint(0, 4, (1, *shape), generator=torch.Generator().manual_seed(0)).float()


def undo(label_map, **kwargs):
    def run():
        subject = tio.Subject(seg=tio.LabelMap(label_map))
        out = tio.OneHot(**kwargs)(subject)
        back = out.apply_inverse_transform().seg.data
        return (
            f"{ok(torch.equal(back, label_map))}, encoded {tuple(out.seg.data.shape)},"
            f" back to {tuple(back.shape)} with values {back.unique().tolist()}"
        )

    return run


print("\nEncode, then undo:")
attempt("  four labels", undo(several))
attempt("  background only", undo(background))
attempt("  background only, num_classes=3", undo(background, num_classes=3))

print("\nA second label map that was excluded must survive the undo:")


def excluded():
    subject = tio.Subject(seg=tio.LabelMap(several), other=tio.LabelMap(several * 2))
    out = tio.OneHot(exclude=["other"])(subject)
    back = out.apply_inverse_transform()
    return f"seg {ok(torch.equal(back.seg.data, several))}, other {ok(torch.equal(back.other.data, several * 2))}"


attempt("  exclude=['other']", excluded)


def included():
    subject = tio.Subject(seg=tio.LabelMap(several), other=tio.LabelMap(several * 2))
    out = tio.OneHot(include=["seg"])(subject)
    back = out.apply_inverse_transform()
    return f"seg {ok(torch.equal(back.seg.data, several))}, other {ok(torch.equal(back.other.data, several * 2))}"


attempt("  include=['seg']", included)

print("\nA batch where one subject is background only:")


def batch():
    subjects = [tio.Subject(seg=tio.LabelMap(m)) for m in (background, several)]
    out = tio.OneHot()(tio.SubjectsBatch.from_subjects(subjects))
    back = out.apply_inverse_transform().seg.data
    return ok(torch.equal(back[0], background) and torch.equal(back[1], several))


attempt("  result", batch)
