# title: The example in the custom transform guide: is the history right after unbatch()?
# refs: 1562
from common import *


class Offset(tio.IntensityTransform):
    """Copied from the guide in PR 1562."""

    def __init__(self, max_offset: float = 0.1, **kwargs):
        super().__init__(**kwargs)
        self.max_offset = max_offset

    def make_params(self, batch):
        offsets = torch.empty(len(batch)).uniform_(-self.max_offset, self.max_offset)
        return {"offsets": offsets.tolist()}

    def apply_transform(self, batch, params):
        offsets = torch.tensor(params["offsets"]).view(-1, 1, 1, 1, 1)
        for _, img_batch in self._get_images(batch).items():
            img_batch.data = img_batch.data + offsets.to(img_batch.data)
        return batch


class Tagged(Offset):
    """The same, with the per-subject values declared as such."""

    def make_params(self, batch):
        params = super().make_params(batch)
        self._tag_batched(params, batch, len(batch), None, ["offsets"])
        return params

    def apply_transform(self, batch, params):
        offsets = torch.as_tensor(params["offsets"]).reshape(-1, 1, 1, 1, 1)
        for _, img_batch in self._get_images(batch).items():
            img_batch.data = img_batch.data + offsets.to(img_batch.data)
        return batch


subjects = [tio.Subject(t1=tio.ScalarImage(torch.zeros(1, 4, 4, 4))) for _ in range(3)]
batch = tio.SubjectsBatch.from_subjects(subjects)
for name, build in (("as in the guide", Offset), ("with _tag_batched", Tagged)):
    torch.manual_seed(0)
    out = build(0.5)(batch).unbatch()
    print(f"\n{name}:")
    for index, subject in enumerate(out):
        added = round(subject.t1.data.mean().item(), 3)
        recorded = subject.applied_transforms[-1].params["offsets"]
        recorded = [round(v, 3) for v in recorded] if isinstance(recorded, list) else round(recorded, 3)
        print(f"  subject {index}: added {added}, its history says {recorded}")
