# title: Patches: Hann weights and the last valid center
# refs: main | 1523 | 1524
from common import *

print("\nPatchAggregator: cut a volume in patches and put it together again.")
volume = smooth_image((30, 28, 26))
subject = tio.Subject(t1=tio.ScalarImage(volume))
for mode in ("crop", "average", "hann"):
    for patch, overlap in ((16, 8), (16, 4), (10, 2), (9, 4), (8, 0)):

        def rebuild(mode=mode, patch=patch, overlap=overlap):
            sampler = tio.GridSampler(subject, patch_size=patch, patch_overlap=overlap)
            aggregator = tio.PatchAggregator(
                subject.spatial_shape, overlap_mode=mode, patch_overlap=overlap
            )
            for item in sampler:
                aggregator.add_batch(item.t1.data[None], [item.metadata["patch_location"]])
            out = aggregator.get_output()
            wrong = ((out - volume).abs() > 0.5).sum().item()
            return f"{ok(wrong == 0)}, {wrong} of {volume.numel()} voxels off, lowest value {out.min():.1f} (true {volume.min():.1f})"

        attempt(f"  {mode}, patch {patch}, overlap {overlap}", rebuild)


def uncovered():
    aggregator = tio.PatchAggregator((8, 8, 8), overlap_mode="hann")
    location = tio.PatchLocation(index=(0, 0, 0), size=(4, 4, 4))
    aggregator.add_batch(torch.ones(1, 1, 4, 4, 4), [location])
    out = aggregator.get_output()
    return f"finite {bool(torch.isfinite(out).all())}, values {out.unique().tolist()}"


attempt("  voxels that no patch covers stay 0 (hann)", uncovered)

print("\nWeighted sampling: which patch corners are possible along an axis of 10 voxels?")
for patch in (1, 2, 3, 4, 5, 10):

    def corners(patch=patch):
        uniform = torch.ones(1, 10, 10, 10)
        item = tio.Subject(p=tio.ScalarImage(uniform))
        sampler = tio.WeightedSampler(item, patch, "p")
        prob = sampler._build_probability_map_for(item)
        centers = torch.nonzero(prob.sum(dim=(1, 2))).flatten().tolist()
        first = [c - patch // 2 for c in centers]
        want = list(range(0, 10 - patch + 1))
        return f"{ok(first == want)}, corners {first[0] if first else None} to {first[-1] if first else None}, possible 0 to {want[-1]}"

    attempt(f"  patch {patch}", corners)


def edge_label():
    seg = torch.zeros(1, 10, 10, 10)
    seg[:, 8, 5, 5] = 1
    item = tio.Subject(t1=tio.ScalarImage(torch.rand(1, 10, 10, 10)), seg=tio.LabelMap(seg))
    patch = next(iter(tio.LabelSampler(item, 4, "seg", num_patches=1)))
    return f"patch {tuple(patch.t1.spatial_shape)}, holds the label: {bool(patch.seg.data.sum())}"


attempt("\nLabelSampler, patch 4, a label only at voxel 8 of 10", edge_label)
