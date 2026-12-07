r"""Build the release deltas: our images against the base the user already has.

The user applies the SAC v1.0.5 patch (romhacking.net hack 9352) to their own retail disc,
then this delta on top of the result. `--delta` names the output stem.

usage: python3 -X utf8 tools/release_patch.py <base-dir> <our-images-dir> <out-dir> [stem]
Writes one `.xdelta` per disc and merges its hashes into SHA256SUMS, keeping earlier runs' entries
so a single file can cover both patch sets.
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
    sums_path = os.path.join(out_dir, "SHA256SUMS")
    merged: dict[str, str] = {}
    if os.path.exists(sums_path):
        with open(sums_path, encoding="utf-8") as f:
            for line in f:
                digest, _, name = line.strip().partition("  ")
                if name:
                    merged[name] = digest
    for digest, name in sums:
        merged[name] = digest
    with open(sums_path, "w", encoding="utf-8") as f:
        f.write("".join(f"{merged[n]}  {n}\n" for n in sorted(merged)))
    print(f"{sums_path}: {len(merged)} entries")
