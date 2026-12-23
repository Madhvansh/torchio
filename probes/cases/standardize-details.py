# title: Standardize and Normalize for each subject: masking functions, saved histories, special batches
# refs: main | 1518 | 1518p
import copy
import json

from common import *


def one(tensor):
    return tio.Subject(t1=tio.ScalarImage(tensor))


def many(*tensors):
    return tio.SubjectsBatch.from_subjects([one(t) for t in tensors])


print("\n1. What does a masking function receive? The documentation says: the image tensor.")
seen = []


def above_channel_mean(tensor):
    seen.append(tuple(tensor.shape))
    return tensor > tensor.mean(dim=(1, 2, 3), keepdim=True)


x = torch.tensor([[1.0, 11], [2, 12], [3, 13], [4, 14]]).reshape(1, 2, 2, 2)
for name in ("Standardize", "Normalize"):
    for label, data, options in (
        ("one subject", one(x), {}),
        ("batch of 2", many(x, x), {}),
        ("batch of 2, per_instance=False", many(x, x), {"per_instance": False}),
    ):
        seen.clear()
        result = getattr(tio, name)(masking_method=above_channel_mean, **options)(data)
        values = (result.t1.data if label == "one subject" else result.images["t1"].data[0]).flatten()
        print(f"   {name}, {label}: shapes {sorted(set(seen))}, first subject {values[:2].tolist()}")

print("\n2. A history that was saved as JSON:")
for name in ("Standardize", "Normalize"):
    for label, data in (("one subject", one(torch.rand(1, 4, 4, 4))), ("batch of 2", many(torch.rand(1, 4, 4, 4), torch.rand(1, 4, 4, 4)))):
        before = data.t1.data.clone() if label == "one subject" else data.images["t1"].data[1].clone()
        done = getattr(tio, name)()(data)
        subject = done if label == "one subject" else done.unbatch()[1]

        def undo():
            for step in subject.applied_transforms:
                step.params = json.loads(json.dumps(step.params))
            back = subject.apply_inverse_transform().t1.data
            return ok(torch.allclose(back, before, atol=1e-4))

        attempt(f"   {name}, {label}, undone after json.loads(json.dumps(...))", undo)

print("\n3. Special batches:")
flat, noise = torch.zeros(1, 4, 4, 4), torch.rand(1, 4, 4, 4)
attempt("   second subject constant", lambda: tio.Standardize()(many(noise, flat)).images["t1"].data[0].std().item())
attempt("   first subject constant", lambda: tio.Standardize()(many(flat, noise)).images["t1"].data[1].std().item())
attempt("   one constant subject alone", lambda: tio.Standardize()(one(flat)).t1.data.std().item())


def expanded():
    data = noise[None].expand(2, -1, -1, -1, -1)
    batch = tio.ImagesBatch(data, [tio.AffineMatrix(), tio.AffineMatrix()])
    result = tio.Standardize()(batch).data
    return f"mean {result.mean().item():.3f}, std {result.std().item():.3f}, {ok(abs(result.mean().item()) < 1e-3)}"


attempt("   one image repeated with expand()", expanded)


def gradient():
    data = torch.rand(2, 1, 4, 4, 4, requires_grad=True)
    batch = tio.ImagesBatch(data, [tio.AffineMatrix(), tio.AffineMatrix()])
    return ok(tio.Standardize(copy=False)(batch).data.requires_grad)


attempt("   data that needs a gradient, copy=False", gradient)
