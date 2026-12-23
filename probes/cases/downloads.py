# title: A failed HTTPS download: is it retried without encryption? (issue 1528)
# refs: main | 1529
import os
import tempfile
from unittest import mock
from urllib import error, request

from torchio import download

from common import *

tried = []


def fail_https(url, path, reporthook=None):
    tried.append(url)
    if url.startswith("https"):
        raise error.URLError("certificate verify failed")
    Path(path).write_bytes(b"whatever the network sent")


def run(url, md5=None):
    tried.clear()
    with mock.patch.object(request, "urlretrieve", fail_https):
        try:
            path = download.download_url(url, tempfile.mkdtemp(), md5=md5)
            result = f"file accepted: {path.read_bytes()!r}"
        except Exception as problem:  # noqa: BLE001
            result = f"raises {type(problem).__name__}: {problem}"
    return f"tried {tried} -> {result}"


print("\nThe HTTPS request fails with a certificate error:")
print("  ", run("https://example.org/data.nii.gz"))
print("An address that is HTTP from the start still works:")
print("  ", run("http://example.org/data.nii.gz"))
print("\nDo the HTTPS addresses of the built-in datasets answer? (the first bytes only)")
if os.environ.get("REF") == "1529":
    for name, url in {
        "FPG": "https://github.com/TorchIO-project/torchio-data/raw/main/data/fernando/t1.nii.gz",
        "Slicer": "https://github.com/Slicer/SlicerTestingData/releases/download/SHA256/cc211f0dfd9a05ca3841ce1141b292898b2dd2d3f08286affadf823a7e58df93",
        "ITK-SNAP": "https://www.nitrc.org/frs/download.php/6161/braintumor.zip",
        "MedMNIST": "https://zenodo.org/record/5208230/files/organmnist3d.npz?download=1",
        "IXITiny": "https://www.dropbox.com/s/ogxjwjxdv5mieah/ixi_tiny.zip?dl=1",
    }.items():

        def head(url=url):
            # the same client as in torchio.download
            with request.urlopen(url, timeout=60) as answer:
                size = len(answer.read(1000))
                return f"{answer.status}, stays on HTTPS: {answer.url.startswith('https')}, {size} bytes read"

        attempt(f"  {name}", head)
else:
    print("  (checked once, in the run of PR 1529)")
