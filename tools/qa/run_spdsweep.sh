#!/usr/bin/env bash
# run_spdsweep.sh X OUTDIR - PHASE-C input-byte sweep run (see probe header).
# Boots Disc 1 cold, drives the opening-battle route, pokes the SPD input byte
# every frame, samples the consumption chain for 900 battle frames.
set -euo pipefail
cd "$(dirname "$0")/../.."
X="$1"; OUT="$2"
SKILL="$(python3 tools/skill.py)"
CUE="$(find "$PWD/archeology_ctb_chicago_color" -maxdepth 1 -name '*[[]Disc 1[]].cue' -print -quit)"
[ -n "$CUE" ] || { echo "no Disc 1 cue found" >&2; exit 1; }
exec python3 -X utf8 "$SKILL/scripts/emu.py" "$CUE" \
  --out "$OUT" --route tools/routes/disc1-opening-battle.txt \
  --script tools/qa/probe_timerrate.lua \
  --var 'PHASE="C"' --var "SPD_X=$X" \
  --frames 25200 --debugger \
  --emu "$PWD/tools/pcsx/squashfs-root/usr/bin/pcsx-redux"