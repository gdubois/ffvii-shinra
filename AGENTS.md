# ffvii-shinra - agent instructions

Human-facing spec, release tables, input sourcing and full reproduction: `README.md`. This file is
the agent's command list and pointer index. Current state and open items: `docs/status.md`.

## Commands (from the repo root; `python3 -X utf8` for anything that prints Japanese)

Build a disc set (both sets, same commands, different `--out`/stem - see README
"Reproducing the images"):

```
python3 -X utf8 tools/prepare_inputs.py                    # your inputs -> work/sac, work/r06g
DMGCAP=32000 python3 -X utf8 tools/sac_atb.py --font --dat work/colorfix_r07_dats --members work/r07_ov --ffwd-amp --ffwd-amp-menu --out archeology_ctb_chicago_color_r07   # set B; set A: --dat work/colorfix_dats, no --members, --out archeology_ctb_chicago_color
for N in 1 2 3; do python3 -X utf8 tools/verify_kernel.py archeology_ctb_chicago_color_r07/*"[Disc $N].bin" work/r07_dumps; done   # expect 1680/1680
python3 -X utf8 tools/verify_final.py && python3 -X utf8 tools/verify_field_text.py
tools/fixedc archeology_ctb_chicago_color/*.bin archeology_ctb_chicago_color_r07/*.bin   # normalize EDC before hashing
python3 -X utf8 tools/release_patch.py work/sac archeology_ctb_chicago_color_r07 dist sac-ctb-chicago-color-r07
python3 -X utf8 tools/check_release.py --roundtrip         # tables vs artifacts, deltas back to base
python3 -X utf8 tools/check_release.py --github TAG        # before and after publishing
```

Check (the hook runs it; per clone: `git config core.hooksPath tools/hooks`):

```
PYTHONPATH=psxkit python3 -X utf8 -m pytest -q tools/tests psxkit/tests \
  && python3 -m ruff check -q tools psxkit && python3 -m mypy tools
```

Boot QA (skill tools; `python3 tools/skill.py` prints the skill folder):

```
python3 "$(python3 tools/skill.py)/scripts/emu.py" "$(realpath archeology_ctb_chicago_color_r07/*"[Disc 1].cue")" --emu "$(realpath tools/pcsx/pcsx-redux.main)" --out work/qa_d1 --route tools/routes/disc1-opening-battle.txt --smoke
```

**DuckStation must never show on the user's desktop (user ruling 2026-12-19,
re-asserted 2026-12-21):** every launch parks the window offscreen at
(-32000, -32000) via `dslaunch.park_window()` inside `launch()` itself.
Never minimize — a minimized window drops pad keys (verified 2026-12-17);
never launch DS by hand or from a path that skips `launch()`; if a window
appears, park it with `dsinput.offscreen(find_hwnd(), activate=False)`
before continuing. MCP/GDB paths never need it on-screen.

## Pointers

- `docs/status.md` - state and open items. `docs/history.md` - the phase log, append-only; its
  TOC block at the top is the one maintained region - a new entry adds its own line there.
- `docs/skill-gotchas.md` - PS1/ff7tools/emulator traps; append the gotcha you just found.
- `psxkit/docs/` - the emulator QA references: `emulator-qa.md` (PCSX-Redux)
  and `duckstation-qa.md` (DuckStation, the ship target).
- RE/disassembly: Ghidra 12.2 at `C:\Ghidra` (WSL2 `/mnt/c/Ghidra`; headless via `cmd.exe` - no WSL
  JRE), plus capstone 6.0.0 / objdump on the WSL side. Live RE record: `docs/ffwd-re-findings.md`.
- FFWD animation-skip RE (feature #2 - NEVER shelved, user ruling 2026-12-14): fresh-session entry
  point `docs/ffwd-re-handoff.md` (verdict, dead-end map, address map, harness limits,
  reproduction); chronological evidence: `docs/ffwd-re-findings.md`.
- `docs/names.md` - the naming gate, enforced by `tools/namecheck.py`.
- `cave_map.json` - code-cave registry: which patch's function lives at which address of which
  module image; `tools/sac_atb.py`'s build gate repopulates it per hooked build (`psxkit.cave`).
- `docs/draft-brief.md` - the drafter's brief for shorter wording (`work/draft/`).
- `coding-standards.md` - review rules.
- Disc images, `.cue`, `.bin`, screenshots and patch archives are gitignored: the release ships
  xdelta deltas plus `SHA256SUMS` only. Publishing needs the user's go-ahead.
