# title: A download that is cut off: does the next call accept the partial file?
# refs: main | 1529 | 1529p
import tempfile
from urllib.error import ContentTooShortError

from common import *
from torchio import download

calls = []


def cut_first(url, path, reporthook=None):
    """Stands in for urlretrieve. The first call writes half a file and fails, as urlretrieve does."""
    calls.append(url)
    first = len(calls) == 1
    Path(path).write_bytes(b"half" if first else b"a complete file")
    if first:
        raise ContentTooShortError("retrieval incomplete", None)


download.request.urlretrieve = cut_first
for scheme in ("https", "http"):
    calls.clear()
    folder = tempfile.mkdtemp()
    url = f"{scheme}://example.org/a.npz"
    print(f"\n{url}")
    for number in (1, 2):
        attempt(f"   call {number}", lambda: download.download_url(url, folder).read_bytes())
    print("   requests:", calls)
