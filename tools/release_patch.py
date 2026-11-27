r"""Build the release deltas: our images against the base the user already has.

The user applies the SAC v1.0.5 patch (romhacking.net hack 9352) to their own retail disc,
then this delta on top of the result. `--delta` names the output stem.

usage: python3 -X utf8 tools/release_patch.py <base-dir> <our-images-dir> <out-dir> [stem]
Writes one `.xdelta` per disc plus SHA256SUMS for the assets.
"""

import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys

XDELTA3 = os.environ.get("XDELTA3") or shutil.which("xdelta3") or "tools/xdelta3"


def disc_of(path: str) -> str:
    """Disc number in a filename, or '' if absent."""
    found = re.search(r"Disc (\d)", path)
    return found.group(1) if found else ""


def sha256(path: str) -> str:
    """SHA-256 hex of a file's bytes."""
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


if __name__ == "__main__":
    base_dir, our_dir, out_dir = sys.argv[1:4]
    stem = sys.argv[4] if len(sys.argv) > 4 else "sac-ctb-chicago-color"
    os.makedirs(out_dir, exist_ok=True)
    sums = []
    for base in sorted(glob.glob(os.path.join(base_dir, "*.bin"))):
        disc = disc_of(base)
        ours = glob.glob(os.path.join(our_dir, f"*Disc {disc}].bin"))
        assert len(ours) == 1, f"d{disc}: {len(ours)} matching images in {our_dir}"
        delta = os.path.join(out_dir, f"{stem}-disc{disc}.xdelta")
        subprocess.run(
            [XDELTA3, "-f", "-e", "-s", base, ours[0], delta],
            check=True,
            capture_output=True,
        )
        print(f"d{disc}: {os.path.getsize(delta):,} B delta  {base} -> {ours[0]}")
        sums.append((sha256(delta), os.path.basename(delta)))
        sums.append((sha256(ours[0]), os.path.basename(ours[0])))
    with open(os.path.join(out_dir, "SHA256SUMS"), "w") as f:
        f.write("".join(f"{digest}  {name}\n" for digest, name in sums))
    print(f"{os.path.join(out_dir, 'SHA256SUMS')}: {len(sums)} entries")
