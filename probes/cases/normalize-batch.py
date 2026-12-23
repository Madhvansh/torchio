# title: Normalize and Standardize on a batch: statistics of each subject? (issue 1517)
# refs: main | 1518 | 1518p | all
from common import *

shape = (8, 8, 8)
base = torch.rand(1, *shape, generator=torch.Generator().manual_seed(0))
subjects = [
    tio.Subject(
        t1=tio.ScalarImage(base * scale + shift),
        brain=tio.LabelMap((base > 0.5).float()),
        age=i,
    )
    for i, (scale, shift) in enumerate(((100.0, 0.0), (1000.0, 500.0), (10.0, -50.0)))
]
batch = tio.SubjectsBatch.from_subjects(subjects)
transforms = {
    "Normalize": tio.Normalize(),
    "Normalize(percentiles 5, 95)": tio.Normalize(percentile_low=5, percentile_high=95),
    "Normalize(mask by name)": tio.Normalize(masking_method="brain"),
    "Normalize(mask by function)": tio.Normalize(masking_method=lambda x: x > x.mean()),
    "Normalize(in_min=0, in_max=50)": tio.Normalize(in_min=0, in_max=50),
    "Standardize": tio.Standardize(),
    "Standardize(mask by name)": tio.Standardize(masking_method="brain"),
    "Standardize(mask by function)": tio.Standardize(masking_method=lambda x: x > x.mean()),
}
print("\nEach subject in a batch must come out as it does alone, and must be undone:")
for name, transform in transforms.items():

    def run(transform=transform):
        out = transform(batch)
        alone = [transform(s) for s in subjects]
        same = [
            torch.allclose(out.t1.data[i], alone[i].t1.data, atol=1e-3)
            for i in range(3)
        ]
        back = out.apply_inverse_transform().t1.data
        each = [s.apply_inverse_transform().t1.data for s in out.unbatch()]
        goal = [a.apply_inverse_transform().t1.data for a in alone]
        undone = [torch.allclose(back[i], goal[i], atol=1e-1) for i in range(3)]
        split = [torch.allclose(each[i], goal[i], atol=1e-1) for i in range(3)]
        return (
            f"as alone {ok(all(same))} {same}; undone in the batch {ok(all(undone))};"
            f" undone after unbatch() {ok(all(split))}"
        )

    attempt(f"  {name}", run)

print("\nper_instance=False (one set of statistics for the batch):")
for name, transform in (
    ("Normalize", tio.Normalize(per_instance=False)),
    ("Standardize", tio.Standardize(per_instance=False)),
):

    def shared(transform=transform):
        out = transform(batch).t1.data
        return [f"{out[i].min():.2f} to {out[i].max():.2f}" for i in range(3)]

    attempt(f"  {name}: range per subject", shared)

print("\nThe shape that a masking function receives:")
for per_instance in (True, False):
    for name, build in (("Normalize", tio.Normalize), ("Standardize", tio.Standardize)):
        seen = []

        def mask(x, seen=seen):
            seen.append(tuple(x.shape))
            return x > x.mean()

        def shapes(build=build, per_instance=per_instance, mask=mask, seen=seen):
            build(masking_method=mask, per_instance=per_instance)(batch)
            return sorted(set(seen))

        attempt(f"  {name}, per_instance={per_instance}", shapes)

print("\nA batch where one subject is constant:")
flat = tio.Subject(t1=tio.ScalarImage(torch.full((1, *shape), 3.0)), brain=subjects[0].brain, age=9)
for order in ((subjects[0], flat), (flat, subjects[0])):
    mixed = tio.SubjectsBatch.from_subjects(list(order))
    label = "constant one last" if order[1] is flat else "constant one first"
    attempt(f"  Normalize, {label}", lambda m=mixed: [round(v, 2) for v in tio.Normalize()(m).t1.data.amax(dim=(1, 2, 3, 4)).tolist()])
    attempt(f"  Standardize, {label}", lambda m=mixed: [round(v, 2) for v in tio.Standardize()(m).t1.data.amax(dim=(1, 2, 3, 4)).tolist()])

print("\nThe input batch is left alone (copy=True), and copy=False on a tensor:")
before = batch.t1.data.clone()
tio.Standardize()(batch), tio.Normalize()(batch)
print("  batch unchanged:", torch.equal(before, batch.t1.data))

print("\nGradients through the transform:")
for name, build in (("Normalize", tio.Normalize), ("Standardize", tio.Standardize)):

    def gradient(build=build):
        x = torch.rand(2, 1, 6, 6, 6, requires_grad=True)
        images = tio.ImagesBatch(x * 2, [tio.AffineMatrix() for _ in range(2)], image_class=tio.ScalarImage)
        build(copy=False)(images).data.sum().backward()
        return f"works, gradient shape {tuple(x.grad.shape)}"

    attempt(f"  {name}(copy=False)", gradient)
