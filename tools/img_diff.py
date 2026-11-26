"""Compare file payloads between two PSX disc images (same ISO9660 tree layout).

python3 -X utf8 tools/img_diff.py A.bin B.bin [name-filter-substring]
Prints only paths whose bytes differ (or that exist in one image only)."""
import hashlib
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "ffvii", "tools"))
import iso_pack
from psx_iso import listing


def blobs(img):
    out = {}
    with open(img, "rb") as f:
        for p, lba, size, _ in listing(img):
            key = p.upper()
            if key not in out:
                out[key] = hashlib.sha1(iso_pack.read_file(f, lba, size)).hexdigest()
    return out


def main():
    a, b = sys.argv[1], sys.argv[2]
    filt = sys.argv[3].upper() if len(sys.argv) > 3 else ""
    ba, bb = blobs(a), blobs(b)
    same = 0
    for k in sorted(set(ba) | set(bb)):
        if filt and filt not in k:
            continue
        if ba.get(k) == bb.get(k):
            same += 1
            continue
        tag = "ONLY-A" if k not in bb else "ONLY-B" if k not in ba else "DIFF"
        print(f"{tag} {k}")
    print(f"# {same} identical, {len(ba)} in A, {len(bb)} in B")


main()
