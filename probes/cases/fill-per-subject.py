# title: Fill value of a batch: taken from each subject or from the first one? (issue 1570)
# refs: main | 1571 | 1564+1566+1571
from common import *

shape = (12, 12, 12)
low = torch.rand(2, *shape, generator=torch.Generator().manual_seed(0)) * 100
subjects = [
    tio.Subject(t1=tio.ScalarImage(low + shift), seg=tio.LabelMap(torch.ones(1, *shape)))
    for shift in (0.0, 1000.0, -5000.0)
]
batch = tio.SubjectsBatch.from_subjects(subjects)
print("\nThree subjects, two channels, rotated by 45 degrees. Corner voxel per subject,")
print("in the batch and alone (must be equal):")
for value in ("minimum", "mean", "otsu", 7.0):
    for mode in ("linear", "nearest", "cubic"):

        def run(value=value, mode=mode):
            transform = tio.Affine(
                degrees=(0, 0, 45), default_pad_value=value, image_interpolation=mode
            )
            together = transform(batch).t1.data[:, :, 0, 0, 0]
            alone = torch.stack([transform(s).t1.data[:, 0, 0, 0] for s in subjects])
            same = torch.allclose(together, alone, atol=1e-2)
            shown = [round(v, 1) for v in together[:, 0].tolist()]
            return f"{ok(same)}, batch {shown}, alone {[round(v, 1) for v in alone[:, 0].tolist()]}"

        attempt(f"  {value}, {mode}", run)

print("\nWith random rotations per subject (default for a batch):")
torch.manual_seed(0)
out = tio.Affine(degrees=(30, 60))(batch)
print("  corner per subject:", [round(v, 1) for v in out.t1.data[:, 0, 0, 0, 0].tolist()])
print("  data minimum:      ", [round(s.t1.data[0].min().item(), 1) for s in subjects])
