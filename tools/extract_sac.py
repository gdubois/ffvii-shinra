"""Extract the Shinra Archaeology Cut disc images from shinra_archaeology_cut/*.7z."""
import glob
import os

import py7zr

for f in sorted(glob.glob("shinra_archaeology_cut/*.7z")):
    for entry in py7zr.SevenZipFile(f).list():
        if entry.is_directory:
            continue
        base = os.path.basename(entry.filename)
        dst = os.path.join("work", "sac", base)
        if os.path.exists(dst) and os.path.getsize(dst) == entry.uncompressed:
            print("skip", base)
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with py7zr.SevenZipFile(f) as z:
            z.extract(targets=[entry.filename], path="work/sac-tmp")
        os.replace(os.path.join("work/sac-tmp", entry.filename), dst)
        print("extracted", base, os.path.getsize(dst))
print("extract done")
