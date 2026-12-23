# title: Label transforms on a batch: is each subject treated on its own?
# refs: main | 1559 | 1572 | 1574 | 1572+1574
from common import *

shape = (6, 6, 6)


def label_map(*values):
    data = torch.zeros(1, *shape)
    for index, value in enumerate(values):
        data[:, index] = value
    return tio.LabelMap(data)


subjects = [tio.Subject(seg=label_map(5, 10)), tio.Subject(seg=label_map(3, 5, 7))]
batch = tio.SubjectsBatch.from_subjects(subjects)

print("\nSequentialLabels: labels {0, 5, 10} and {0, 3, 5, 7}:")


def sequential():
    out = tio.SequentialLabels()(batch)
    alone = [tio.SequentialLabels()(s) for s in subjects]
    same = [torch.equal(out.seg.data[i], alone[i].seg.data) for i in range(2)]
    values = [out.seg.data[i].unique().int().tolist() for i in range(2)]
    back = out.apply_inverse_transform().seg.data
    undone = [torch.equal(back[i], subjects[i].seg.data) for i in range(2)]
    split = [
        torch.equal(s.apply_inverse_transform().seg.data, subjects[i].seg.data)
        for i, s in enumerate(out.unbatch())
    ]
    return f"{ok(all(same))}, values {values}; undone in the batch {ok(all(undone))}, after unbatch() {ok(all(split))}"


attempt("  result", sequential)
attempt(
    "  one subject, undone",
    lambda: ok(torch.equal(tio.SequentialLabels()(subjects[1]).apply_inverse_transform().seg.data, subjects[1].seg.data)),
)

print("\nLabelsToImage: means by label value. Labels {0, 2}, mean=[10, 20, 30], std=0:")


def by_value():
    subject = tio.Subject(seg=label_map(0, 2))
    out = tio.LabelsToImage(mean=[10, 20, 30], std=[0, 0, 0])(subject).image_from_labels.data
    got = {int(v): round(out[subject.seg.data == v].mean().item(), 1) for v in (0, 2)}
    return f"{ok(got == {0: 10.0, 2: 30.0})}, {got}"


attempt("  result", by_value)
attempt(
    "  label 5 with three means",
    lambda: tio.LabelsToImage(mean=[10, 20, 30], std=[0, 0, 0])(tio.Subject(seg=label_map(5))).image_from_labels.data.unique().tolist(),
)
attempt(
    "  label 5 with three means, only std missing",
    lambda: "ran" if tio.LabelsToImage(std=[0, 0, 0])(tio.Subject(seg=label_map(5))) else "",
)

print("\nLabelsToImage: a label that only the second subject has. Labels {0} and {0, 1}:")
pair = tio.SubjectsBatch.from_subjects([tio.Subject(seg=label_map(0)), tio.Subject(seg=label_map(1))])


def later():
    out = tio.LabelsToImage(mean=[10, 20], std=[0, 0])(pair)
    second = out.image_from_labels.data[1]
    got = {int(v): round(second[pair.seg.data[1] == v].mean().item(), 1) for v in (0, 1)}
    return f"{ok(got == {0: 10.0, 1: 20.0})}, second subject {got}"


attempt("  result", later)


def shared():
    out = tio.LabelsToImage(mean=[10, 20], std=[0, 0], per_instance=False)(pair)
    second = out.image_from_labels.data[1]
    got = {int(v): round(second[pair.seg.data[1] == v].mean().item(), 1) for v in (0, 1)}
    return f"{ok(got == {0: 10.0, 1: 20.0})}, second subject {got}"


attempt("  per_instance=False", shared)
