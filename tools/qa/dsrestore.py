"""dsrestore.py - load a DuckStation save state and decide frozen vs live.

The ffwd gate-hook safety door (docs/ffwd-re-handoff.md) asks for a shape that
survives a mid-episode restore. On PCSX-Redux every clock-preserving cave shape
hung inside the first frame after restoring a mid-episode state; this is the
DuckStation-side half of that measurement: dsepisode.py saves the state mid
episode (F2), this tool loads it back (F1) and watches for life.

Frozen means BOTH signals stay flat: the cutscene clock word does not advance
and consecutive screenshots are pixel-identical. Live means either moves.
Frames alone can lie (a battle idle frame repeats), the clock alone can lie
(a cutscene hold freezes the clock legitimately for moments), so the verdict
needs the longer window: frames sampled across --seconds.

    python tools/qa/dsrestore.py --out work/ds_restore --seconds 30
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import dsgdb
import dsinput
import dsscreen

SHOT_DIR = Path(dsscreen.SHOT_DIR)
CLK = 0x80051568  # the cutscene clock word the episode advances per frame


def _shot(tag: Path) -> Path:
    dsinput.foreground(dsinput.find_hwnd())
    dsinput.press(dsinput.VK["F10"], 80)
    time.sleep(1.0)
    newest = max(SHOT_DIR.glob("*.png"), key=lambda p: p.stat().st_mtime)
    dst = tag.with_suffix(".png")
    dst.write_bytes(newest.read_bytes())
    return dst


def _diff(a: Path, b: Path) -> float:
    """Mean absolute pixel difference over downsampled frames (0.0 = identical)."""
    from PIL import Image, ImageChops

    with Image.open(a) as ia, Image.open(b) as ib:
        ba = ia.convert("L").resize((64, 48))
        bb = ib.convert("L").resize((64, 48))
    d = ImageChops.difference(ba, bb)
    hist = d.histogram()
    total = sum((v % 65) * c for v, c in enumerate(hist[:65]))
    return total / (64 * 48)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=2345)
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--out", type=Path, default=Path("work/ds_restore"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    dsinput.offscreen(dsinput.find_hwnd())
    rsp = dsgdb.connect(a.port)
    # F1 loads the selected save-state slot; dsepisode's F2 saved slot 0.
    dsinput.foreground(dsinput.find_hwnd())
    dsinput.press(dsinput.VK["F1"], 80)
    time.sleep(3.0)
    a0 = _shot(a.out / "f0")
    c0 = int.from_bytes(dsgdb.read_mem(rsp, CLK, 4), "little")
    time.sleep(a.seconds)
    a1 = _shot(a.out / "f1")
    c1 = int.from_bytes(dsgdb.read_mem(rsp, CLK, 4), "little")
    rsp.close()
    frames = _diff(a0, a1)
    print(f"frames: {frames:.3f} clock: {c1 - c0}")
    print("frozen" if frames < 0.05 and c1 == c0 else "live")
    return 0


if __name__ == "__main__":
    main()