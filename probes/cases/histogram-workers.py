# title: compute_histogram_landmarks with several workers (issue 970)
# refs: main | 1557
import inspect
import tempfile
import time

from torchio.transforms.intensity.histogram_standardization import (
    compute_histogram_landmarks,
)

from common import *

parallel = "num_workers" in inspect.signature(compute_histogram_landmarks).parameters
print("\nnum_workers available:", parallel)
images = [tio.ScalarImage(smooth_image((40, 40, 40), seed=i, high=500 + 100 * i)) for i in range(12)]
one = compute_histogram_landmarks(images)
print("landmarks:", one.numpy().round(2))
folder = Path(tempfile.mkdtemp())
paths = []
for i, image in enumerate(images):
    image.save(folder / f"{i}.nii.gz")
    paths.append(folder / f"{i}.nii.gz")
print("same from files:", torch.allclose(compute_histogram_landmarks(paths), one, atol=1e-2))
before = [image.data.clone() for image in images]
if parallel:
    for workers in (1, 2, 4):
        start = time.perf_counter()
        many = compute_histogram_landmarks(paths, num_workers=workers)
        seconds = time.perf_counter() - start
        print(f"num_workers={workers}: same result {torch.equal(many, compute_histogram_landmarks(paths))}, {seconds:.2f} s")
    print("Twelve images of 160 x 160 x 160 voxels from .nii.gz files, seconds:")
    big = []
    for i in range(12):
        image = tio.ScalarImage(smooth_image((160, 160, 160), seed=i))
        image.save(folder / f"big{i}.nii.gz")
        big.append(folder / f"big{i}.nii.gz")
    for workers in (0, 1, 2, 4):
        start = time.perf_counter()
        compute_histogram_landmarks(big, num_workers=workers)
        print(f"  num_workers={workers}: {time.perf_counter() - start:.1f}")
    masked = dict(masking_method=lambda x: x > x.mean())
    print("with a mask, same result:", torch.equal(compute_histogram_landmarks(images, **masked), compute_histogram_landmarks(images, num_workers=4, **masked)))
    attempt("num_workers=-1", lambda: compute_histogram_landmarks(images, num_workers=-1))
print("images unchanged:", all(torch.equal(a, b.data) for a, b in zip(before, images)))
attempt("no images", lambda: compute_histogram_landmarks([]))
attempt("an empty mask", lambda: compute_histogram_landmarks(images[:1], masking_method=lambda x: x > 1e9))
out = tio.HistogramStandardization(one)(tio.Subject(t1=images[0])).t1.data
print(f"HistogramStandardization with these landmarks: {out.min():.1f} to {out.max():.1f}")
