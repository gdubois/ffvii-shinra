r"""Verify a built disc's kernel text against a dump tree, entry by entry.

A kernel wording port changes one member (`INIT/KERNEL.BIN`), so an image is only right if
every kernel string table inside it says what the tree says. Read the OUTPUT image's own
directory records (a repack can move the member), never a cached layout.

usage: python3 -X utf8 tools/verify_kernel.py <disc.bin> <dump tree>
"""

import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ff7tools"))
sys.path.insert(
    0,
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "psxkit"),
)

import ff7

from psxkit import iso, text

KERNEL_MEMBER = "INIT/KERNEL.BIN"


def read_kernel(image: str) -> bytes:
    """The kernel archive exactly as the image stores it."""
    with open(image, "rb") as f:
        for path, lba, size, _ in iso.listing(image):
            if path.upper() == KERNEL_MEMBER:
                return iso.read_file(f, lba, size)
    raise FileNotFoundError(f"{KERNEL_MEMBER} not found in {image}")


def kernel_tables(blob: bytes) -> dict[str, list[str]]:
    """Every kernel string table the disc holds, keyed by its dump file name."""
    archive = io.BytesIO(blob)
    archive.name = (
        KERNEL_MEMBER  # ff7's archive reader labels itself with the file name
    )
    arch = ff7.kernel.Archive(archive)
    return {
        fn: ff7.kernel.StringList(arch.getFile(9, index).getData(), num).getStrings()
        for index, num, _compressed, _dir, fn in ff7.data.kernelStringData
    }


def diff_tables(
    tables: dict[str, list[str]], tree: str
) -> list[tuple[str, int, str, str]]:
    """`(table, index, in the image, expected in the tree)` for every disagreement."""
    rows: list[tuple[str, int, str, str]] = []
    for fn, in_image in sorted(tables.items()):
        want = text.read_dump(os.path.join(tree, "kernel", fn))
        for i, (got, expected) in enumerate(zip(in_image, want)):
            if got != expected:
                rows.append((fn, i, got, expected))
        if len(in_image) != len(want):
            rows.append((fn, -1, f"{len(in_image)} entries", f"{len(want)} entries"))
    return rows


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: verify_kernel.py <disc.bin> <dump tree>")
    tables = kernel_tables(read_kernel(sys.argv[1]))
    rows = diff_tables(tables, sys.argv[2])
    for fn, i, got, expected in rows[:40]:
        print(f"{fn} slot {i}\n  image {got!r}\n  tree  {expected!r}")
    total = sum(len(v) for v in tables.values())
    print(
        f"{total - len(rows)}/{total} kernel entries match {sys.argv[2]}"
        + ("" if not rows else f", {len(rows)} disagree")
    )
    if rows:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
