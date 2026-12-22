"""Probe: in the field after loading the summon save, hold UP via the MCP
bus and diff two halfword bands against a no-input baseline. Session 29
found field movement dead (pad word 0x80062D78 reads 0x0000 during holds
while the pad_alive probe reads 0xAA8A); this finds the word the field
loop actually consumes, if any. Read-only: no pokes (poke evidence is
void on dynarec).

Assumes DuckStation is already launched on the patched Disc 1 (see
dslaunch.launch). Run: python tools/qa/probe_padword.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, "tools/qa")
import dsepisode as ep
import dsinput
import dsmcp
import dssummon

BANDS = ((0x80062D60, 64), (0x80096600, 256))
HOLD_FRAMES = 600  # 10 s at 60 fps
SAMPLE_S = 0.033  # ~30 Hz


def sample(mcp, log, tag, count):
    """Sample both bands *count* times; return the last snapshot."""
    last = None
    for i in range(count):
        snap = {addr: mcp.read_mem(addr, size) for addr, size in BANDS}
        last = snap
        log.write(f"{tag} {i} " + " ".join(
            f"{addr:#x}={data.hex()}" for addr, data in snap.items()) + "\n")
        time.sleep(SAMPLE_S)
    return last


def diffs(base, held):
    out = []
    for addr, _size in BANDS:
        for off in range(0, len(base[addr]), 2):
            b = int.from_bytes(base[addr][off:off + 2], "little")
            h = int.from_bytes(held[addr][off:off + 2], "little")
            if b != h:
                out.append(f"{addr + off:#010x}: {b:#06x} -> {h:#06x}")
    return out


def main() -> int:
    out = Path("work/probe_padword")
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "probe.png"
    dsinput.offscreen(dsinput.find_hwnd())
    mcp = dsmcp.MCP()
    mcp.initialize()
    ep.set_mcp(mcp)
    with (out / "log.txt").open("w", encoding="utf-8", buffering=1) as log:
        if not ep.pad_alive(mcp, log):
            log.write("pad dead\n")
            return 1
        if not ep.skip_credits(mcp, log, probe, 150.0):
            log.write("credits never skipped\n")
            return 1
        if not dssummon.load_save(mcp, log, probe, 60.0):
            return 1
        log.write(f"field reached t={time.monotonic():.1f}\n")
        base = sample(mcp, log, "BASE", 30)
        mcp.call("press_button", button="up", duration_frames=HOLD_FRAMES)
        held = sample(mcp, log, "HELD", 60)
        mcp.call("release_button", button="up")
        after = sample(mcp, log, "AFTER", 10)
        log.write("held-vs-base diffs:\n" + ("\n".join(diffs(base, held)) or "  none") + "\n")
        log.write("after-vs-base diffs:\n" + ("\n".join(diffs(base, after)) or "  none") + "\n")
        mcp.shot(out / "field_held.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
