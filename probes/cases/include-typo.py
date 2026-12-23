# title: What happens when include names no image of the subject
# refs: main | 1527 | 1551 | 1549
from common import *

subject = tio.Subject(t1=tio.ScalarImage(torch.rand(1, 8, 8, 8)))
print("\ninclude=['typo'] on a batch, per transform:")
for name, transform in {
    "Flip": tio.Flip(include=["typo"]),
    "Resample": tio.Resample(2, include=["typo"]),
    "Normalize": tio.Normalize(include=["typo"]),
    "Reorient": tio.Reorient("LPS", include=["typo"]),
    "CropOrPad": tio.CropOrPad(4, include=["typo"]),
    "EnsureShapeMultiple": tio.EnsureShapeMultiple(16, include=["typo"]),
}.items():

    def run(transform=transform):
        batch = tio.SubjectsBatch.from_subjects([subject])
        out = transform(batch)
        return f"no error, unchanged: {torch.equal(out.t1.data, batch.t1.data)}"

    attempt(f"  {name}", run)


class Subjects(torch.utils.data.Dataset):
    """Ten batches of one subject, transformed when they are requested."""

    def __init__(self, transform):
        self.transform = transform

    def __len__(self):
        return 10

    def __getitem__(self, index):
        return self.transform(tio.SubjectsBatch.from_subjects([subject]))


print("\nThe same mistake inside a DataLoader over 10 items (how many arrive?):")
for name, transform in {
    "Reorient": tio.Reorient("LPS", include=["typo"]),
    "CropOrPad": tio.CropOrPad(4, include=["typo"]),
    "EnsureShapeMultiple": tio.EnsureShapeMultiple(16, include=["typo"]),
}.items():
    for workers in (0, 2):

        def count(transform=transform, workers=workers):
            loader = torch.utils.data.DataLoader(
                Subjects(transform), batch_size=None, num_workers=workers
            )
            received = sum(1 for _ in loader)
            return f"{received} of 10 items, no error"

        attempt(f"  {name}, num_workers={workers}", count)
