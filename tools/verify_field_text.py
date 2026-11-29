#!/usr/bin/env python3
"""Text gate for the field wording: decode the FIELD text back out of each finished release image
and compare it with the wording the build was fed (work/field_dumps_dN).

verify_final.py already proves the FIELD members in the image are the bytes we fed; this proves the
encoding step kept the wording, catching a codec loss that byte equality alone cannot see (the
kernel incident in docs/status.md was caught the same way).

The image dump comes from ff7tools/untrans, the fed dump from tools/r07_field.py --write. They
break lines at control codes differently, so color macros are stripped and whitespace ignored.
"""

import glob
import os
import re
import shutil
import subprocess
import sys

MAC = re.compile(r"\{[^}]*\}")
RELDIR = "archeology_ctb_chicago_color_r07"
UNTRANS = "tools/ff7tools/untrans"


def text(path):
    # The two dumpers break lines at control codes differently and our own dump wraps each string in
    # curly quotes, so compare the word tokens left once macros and quotes become spaces.
    with open(path, encoding="utf-8", errors="replace") as handle:
        raw = handle.read()
    return re.sub(r"[“”]", " ", MAC.sub(" ", raw)).split()


def main():
    bad = False
    for disc in (1, 2, 3):
        out = f"work/vfield_d{disc}"
        shutil.rmtree(out, ignore_errors=True)
        image = next(
            p for p in glob.glob(f"{RELDIR}/*.bin") if f"[Disc {disc}].bin" in p
        )
        subprocess.run([UNTRANS, image, out], check=True, stdout=subprocess.DEVNULL)
        img = {os.path.basename(p).lower(): p for p in glob.glob(f"{out}/field/*.txt")}
        fed = {
            os.path.basename(p).lower(): p
            for p in glob.glob(f"work/field_dumps_d{disc}/field/*.txt")
        }
        missing = sorted(set(fed) - set(img))
        differ = sorted(k for k in set(img) & set(fed) if text(img[k]) != text(fed[k]))
        print(
            f"disc {disc}: {len(fed)} fed maps, {len(missing)} missing from the image, "
            f"{len(differ)} texts differ ({differ[:4]})"
        )
        bad = bad or missing or differ
    print("FIELD TEXT GATE", "FAILED" if bad else "ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
