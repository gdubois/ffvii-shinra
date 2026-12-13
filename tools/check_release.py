r"""Check the release facts this repo publishes against the artifacts on disk, and against GitHub.

usage: python3 -X utf8 tools/check_release.py [--roundtrip] [--github TAG]

Every size and digest the README and the release notes claim for an image or a delta is re-derived
from the file itself. `--roundtrip` also applies each delta back to its SAC base and compares the
result with the image; `--github TAG` compares `dist/` with the assets of that live release.
Images, `dist/` and `work/` are gitignored, so an unbuilt checkout reports SKIP and passes; with
`--roundtrip` or `--github` there is nothing to verify, so it fails. Run it after every image build,
before every publish, and again after publishing.
"""

import argparse
import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

XDELTA3 = os.environ.get("XDELTA3") or shutil.which("xdelta3") or "tools/xdelta3"
BASE_DIR = "work/sac"  # the SAC v1.0.5 base a user applies our deltas to

# delta stem -> image dir, the pairing README "Rebuilding the release patches" builds with
PAIRS = {
    "sac-ctb-chicago-color": "archeology_ctb_chicago_color",
    "sac-ctb-chicago-color-r07": "archeology_ctb_chicago_color_r07",
}


def digest(path, algo):
    """Streaming hex digest - the images are ~700 MB."""
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def sums_of(path):
    """{name: sha256} from a SHA256SUMS file; {} if the file is absent."""
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return dict(re.findall(r"^([0-9a-f]{64})  (.+)$", f.read(), re.MULTILINE))


def present(text, needle):
    """Is the claim in the text as its own token, not a fragment of a hex run or a longer number?"""
    return re.search(rf"(?<![0-9a-fA-F,.]){re.escape(needle)}(?![0-9a-fA-F,.])", text)


def claimed(docs, needle, what, bad):
    """Fail unless `needle` appears in one of the published documents as its own token."""
    if not any(present(text, needle) for _path, text in docs):
        bad.append(f"{what}: {needle} is not in README.md or dist/release_notes.md")


def glob_norm(pattern: str) -> list[str]:
    """Glob with the results in '/' form: the README tables and the checker's
    own tests name artifacts with slashes, and Windows glob hands back
    backslashes (the MISMATCH lines must match the table's path style)."""
    return sorted(p.replace(os.sep, "/") for p in glob.glob(pattern))


def same_bytes(a: str, b: str, block: int = 1 << 24) -> bool:
    """Byte equality with big reads: filecmp's small chunks are latency-bound on drvfs."""
    with open(a, "rb") as fa, open(b, "rb") as fb:
        while True:
            ca, cb = fa.read(block), fb.read(block)
            if ca != cb:
                return False
            if not ca:
                return True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--roundtrip", action="store_true",
                    help="apply every dist delta back to its base and compare with the image")
    ap.add_argument("--github", metavar="TAG",
                    help="compare dist/ with the assets published for release TAG")
    args = ap.parse_args(argv)

    docs = []
    for p in ("README.md", "dist/release_notes.md"):
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                docs.append((p, f.read()))
    if not docs:
        sys.exit("check_release: no README.md to check")
    bad, skip = [], []

    images = glob_norm("archeology_ctb_chicago_color*/*[D]isc*.bin")
    if not images:
        skip.append("no images under archeology_ctb_chicago_color*/")
    for path in images:
        claimed(docs, f"{os.path.getsize(path):,}", f"{path} size", bad)
        claimed(docs, digest(path, "sha1"), f"{path} sha1", bad)

    deltas = glob_norm("dist/*.xdelta")
    if not deltas:
        skip.append("no deltas in dist/")
    for path in deltas:
        claimed(docs, f"{os.path.getsize(path):,}", f"{path} size", bad)
        claimed(docs, digest(path, "sha256"), f"{path} sha256", bad)

    if args.roundtrip:
        for path in deltas:
            stem, disc = re.match(r"^(.*)-disc(\d)\.xdelta$", os.path.basename(path)).groups()
            if stem not in PAIRS:
                bad.append(f"{path}: no image dir mapped for stem '{stem}' (add it to PAIRS)")
                continue
            base = (glob_norm(os.path.join(BASE_DIR, f"*Disc {disc}].bin"))
                    or glob_norm(os.path.join(BASE_DIR, f"*Disc {disc}).bin")))
            ours = glob_norm(os.path.join(PAIRS[stem], f"*Disc {disc}].bin"))
            if len(base) != 1 or len(ours) != 1:
                bad.append(f"{path}: {len(base)} bases and {len(ours)} images for disc {disc}")
                continue
            fd, tmp = tempfile.mkstemp(suffix=".bin", dir=BASE_DIR)
            os.close(fd)
            try:
                subprocess.run([XDELTA3, "-f", "-d", "-s", base[0], path, tmp],
                               check=True, capture_output=True)
                if same_bytes(ours[0], tmp):
                    print(f"d{disc} {stem}: round-trips ok")
                else:
                    bad.append(f"{path}: does not reproduce {ours[0]}")
            finally:
                os.unlink(tmp)

    if args.github:
        assets = subprocess.run(
            ["gh", "release", "view", args.github, "--json", "assets",
             "--jq", r'.assets[] | "\(.name) \(.size)"'],
            check=True, capture_output=True, text=True).stdout
        live = dict(line.rsplit(" ", 1) for line in assets.splitlines() if line)
        for name, size in sorted(live.items()):
            if name == "SHA256SUMS":
                continue
            local = os.path.join("dist", name)
            if not os.path.isfile(local):
                bad.append(f"{args.github}: asset {name} has no copy in dist/")
            elif os.path.getsize(local) != int(size):
                bad.append(f"{args.github}: {name} is {size} B there, "
                           f"{os.path.getsize(local):,} B here")
        if "SHA256SUMS" in live:
            tmp = tempfile.mkdtemp()
            try:
                subprocess.run(["gh", "release", "download", args.github, "-p", "SHA256SUMS",
                                "-D", tmp, "--clobber"], check=True, capture_output=True)
                remote = sums_of(os.path.join(tmp, "SHA256SUMS"))
            finally:
                shutil.rmtree(tmp)
            for name, value in sorted(sums_of(os.path.join("dist", "SHA256SUMS")).items()):
                if name in remote and remote[name] != value:
                    bad.append(f"{args.github}: published SHA256SUMS disagrees for {name}")

    for line in bad:
        print("MISMATCH: " + line)
    for line in skip:
        print("SKIP: " + line)
    print(f"check_release: {len(images)} images, {len(deltas)} deltas, {len(bad)} mismatch(es)")
    return 1 if bad or (skip and (args.roundtrip or args.github)) else 0


if __name__ == "__main__":
    sys.exit(main())
