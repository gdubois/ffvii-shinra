#!/usr/bin/env bash
# run_bit9sweep.sh X OUTDIR - PHASE-E bit-9 landing run (see probe header).
# Boots Disc 1 cold, drives the opening-battle route, pokes the SPD input byte
# every frame (SPD = f(x) at battle init), then forces status-word bit 9 on e0
# and samples the triple through the SIDE-flip recompute events.
set -euo pipefail
cd "$(dirname "$0")/../.."
X="$1"; OUT="$2"
SKILL="$(python3 tools/skill.py)"
CUE="$(find "$PWD/archeology_ctb_chicago_color" -maxdepth 1 -name '*[[]Disc 1[]].cue' -print -quit)"
[ -n "$CUE" ] || { echo "no Disc 1 cue found" >&2; exit 1; }
EMU="$PWD/tools/pcsx/squashfs-root/usr/bin/pcsx-redux"   # WSL extraction when present
[ -x "$EMU" ] || EMU="$PWD/tools/pcsx/pcsx-redux.exe"    # Windows-native fallback
exec python3 -X utf8 "$SKILL/scripts/emu.py" "$CUE" \
  --out "$OUT" --route tools/routes/disc1-opening-battle.txt \
  --script tools/qa/probe_timerrate.lua \
  --var 'PHASE="E"' --var "SPD_X=$X" \
  --frames 25200 --debugger --timeout 1200 \
  --emu "$EMU"