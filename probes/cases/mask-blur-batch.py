# title: Mask and Blur on a batch: is each subject treated on its own?
# refs: main | 1563 | 1577 | 1563+1577
from common import *

shape = (10, 10, 10)
generator = torch.Generator().manual_seed(0)
images = [torch.rand(2, *shape, generator=generator) for _ in range(3)]
masks = [torch.zeros(1, *shape) for _ in range(3)]
for i, mask in enumerate(masks):
    mask[:, i * 3 : i * 3 + 4] = i + 1
spacings = ((1, 1, 1), (2, 2, 2), (0.5, 1, 4))
subjects = [
    tio.Subject(
        t1=tio.ScalarImage(images[i], affine=make_affine(spacings[i])),
        brain=tio.LabelMap(masks[i], affine=make_affine(spacings[i])),
    )
    for i in range(3)
]
batch = tio.SubjectsBatch.from_subjects(subjects)
for name, transform in {
    "Mask(brain)": tio.Mask(masking_method="brain"),
    "Mask(brain, labels=[2])": tio.Mask(masking_method="brain", labels=[2]),
    "Mask(function)": tio.Mask(masking_method=lambda x: x > x.mean()),
    "Mask(outside_value=-1)": tio.Mask(masking_method="brain", outside_value=-1),
    "Blur(std=1.5)": tio.Blur(std=1.5),
    "Blur(std=1.5, per_instance=False)": tio.Blur(std=1.5, per_instance=False),
    "Blur(std=0)": tio.Blur(std=0.0),
}.items():

    def run(transform=transform):
        out = transform(batch).t1.data
        alone = [transform(s).t1.data for s in subjects]
        errors = [(out[i] - alone[i]).abs().max().item() for i in range(3)]
        return f"{ok(max(errors) < 1e-4)}, largest gap to the subject alone {[round(e, 4) for e in errors]}"

    attempt(f"  {name}", run)

print("\nInteger image and mask (int16), one subject:")
ct = tio.Subject(
    t1=tio.ScalarImage((images[0] * 1000).short()), brain=tio.LabelMap(masks[0].to(torch.uint8))
)
attempt("  Mask", lambda: tio.Mask(masking_method="brain")(ct).t1.data.dtype)
attempt("  Blur", lambda: tio.Blur(std=1.0)(ct).t1.data.dtype)
random = tio.Blur(std=(0.5, 2.0))
torch.manual_seed(3)
out = random(batch)
print("\nRandom std per subject:", [np.round(s.applied_transforms[-1].params["std"], 2).tolist() for s in out.unbatch()])
