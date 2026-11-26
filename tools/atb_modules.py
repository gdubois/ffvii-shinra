r"""Compare the ATB mod's shipped BATTLE.X modules against the retail engine.

Answers "do our discs carry the main Comprehensive ATB Enhancement *and* the CTB Wait
addon": the author ships each configuration as a complete engine (Base ATB = main hack,
CTB Wait = main hack + wait behavior), so diffing each module against the retail engine
shows which hunks the chosen module contains.

usage: python3 -X utf8 tools/atb_modules.py [ZIP]
"""

import gzip
import hashlib
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify_final as VF

ZIP = "ctb_plus_patch/FF7 Comprehensive ATB Enhancement_v1.01 (1).zip"
CHOSEN = "work/atb_module/BATTLE.X"


def hunks(a: bytes, b: bytes) -> list[tuple[int, int]]:
    """[(offset, length)] maximal runs where a and b differ (equal lengths assumed)."""
    if len(a) != len(b):
        raise ValueError(f"lengths differ: {len(a)} vs {len(b)}")
    out: list[tuple[int, int]] = []
    start = None
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            if start is None:
                start = i
        elif start is not None:
            out.append((start, i - start))
            start = None
    if start is not None:
        out.append((start, len(a) - start))
    return out


def engine(blob: bytes) -> bytes:
    """Engine bytes of a mod BATTLE.X (same container as the on-disc module)."""
    return gzip.decompress(blob[8:])


def classify(
    base_hunks: list[tuple[int, int]],
    chosen_hunks: list[tuple[int, int]],
    changed: list[bool],
) -> tuple[list[tuple[int, int]], list[tuple[int, int]], list[tuple[int, int]]]:
    """Split the main hack's hunks: identical / same bytes edited differently / absent."""
    identical = [h for h in base_hunks if h in chosen_hunks]
    edited = [
        h
        for h in base_hunks
        if h not in chosen_hunks and all(changed[h[0] : h[0] + h[1]])
    ]
    missing = [
        h
        for h in base_hunks
        if h not in chosen_hunks and not all(changed[h[0] : h[0] + h[1]])
    ]
    return identical, edited, missing


def main() -> int:
    """CLI entry: compare every shipped module with retail and with the inserted one."""
    zip_path = sys.argv[1] if len(sys.argv) > 1 else ZIP
    retail = VF.read_bytes("work/r06g_engine.bin")
    mods = {label: engine(zf_read(zip_path, path)) for label, path in members(zip_path)}
    mods["<inserted>"] = engine(VF.read_bytes(CHOSEN))
    for label, mod in mods.items():
        hs = hunks(retail, mod)
        print(
            f"{label:13} engine {hashlib.sha1(mod).hexdigest()[:12]}"
            f" {len(hs):4} hunks, {sum(n for _, n in hs):5} B"
        )
    chosen = mods["<inserted>"]
    identical, rewritten, missing = classify(
        hunks(retail, mods["ATB"]),
        hunks(retail, chosen),
        [a != b for a, b in zip(retail, chosen)],
    )
    print(
        f"\nmain-hack (ATB) hunks vs the inserted module: {len(identical)} identical, "
        f"{len(rewritten)} rewritten by CTB Wait, {len(missing)} absent"
    )
    for offset, length in missing:
        row = " ".join(
            f"{label}={retail[offset]:02x}>" + f"{mod[offset]:02x}"
            if mod[offset] != retail[offset]
            else f"{label}=same"
            for label, mod in mods.items()
        )
        print(f"  {offset:#08x} +{length}: {row}")
    return 0


def members(zip_path: str) -> list[tuple[str, str]]:
    """[(label, zip path)] for every BATTLE.X module the archive ships."""
    with zipfile.ZipFile(zip_path) as z:
        return [
            (n.split("/")[-2], n)
            for n in sorted(z.namelist())
            if n.endswith("BATTLE.X")
        ]


def zf_read(zip_path: str, name: str) -> bytes:
    """One member of a zip as bytes."""
    with zipfile.ZipFile(zip_path) as z:
        return z.read(name)


if __name__ == "__main__":
    sys.exit(main())
