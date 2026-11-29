# status - ffvii-shinra (current, 2026-11-29)

Released **v1.3.1** (`gdubois/ffvii-shinra`, tag `v1.3.1`): two alternative patch sets, three
`xdelta` deltas each over the user's own SAC v1.0.5 (hack-9352) disc images. Set A is the v1.2.0
stack, byte-identical, re-verified by applying it back to the base; set B is that stack plus the R07
(The Reunion 0.7.5) kernel and field wording on all three discs. Hashes, sizes, apply commands and
the two expected-output tables: README "Release". Images on disk: `archeology_ctb_chicago_color/`
(set A) and `archeology_ctb_chicago_color_r07/` (set B), each `.cue` naming its own `.bin`.

## Gates that stay green

- After any image build, in this order: `tools/verify_kernel.py` per disc (must print `1680/1680`),
  `tools/verify_final.py`, `tools/verify_field_text.py`, `tools/fixedc`, then
  `tools/release_patch.py` and `tools/check_release.py --roundtrip`. The README tables are the
  published claim; `check_release` re-derives every one of those numbers from the files.
- Kernel landmine: a stale `work/r07_ov` member puts SAC's kernel wording back and the build still
  "succeeds" - `verify_kernel` is the catch (log entry 2026-11-28).
- Color macros: the field wording pass carries `{BLUE}…{WHITE}` and `{YELLOW}…{WHITE}` across; a
  build that drops them is a regression (log entry 2026-11-29).
- Names: `docs/names.md` is canonical, `tools/namecheck.py` vetoes misses.
- Docs-only commits run `tools/check_release.py`; code commits run pytest + ruff + mypy (hook and
  `.github/workflows/check.yml`).

## Open

- On-screen QA of the disc 2 and disc 3 field wording: no scripted route reaches those scenes from a
  cold boot, so it needs a save state or memory card from the user's playthrough. Their wording is
  currently proven only at the image level (`verify_field_text`).
- Nothing else pending: the drafting queue (`work/draft/`) is merged - 469 of 474 maps reworded per
  disc, 10,055 strings replaced, 2,385 of them shortened to fit.

## Where the detail lives

`docs/history.md` - the whole phase log: the Chicago font swap, the R06g color port, the damage-cap
BATINI port, `psxkit` as its own submodule, the kernel wording pass, the field wording pass and its
window growth, the drafting queue, and both releases. `docs/skill-gotchas.md` - the PS1/ff7tools/
emulator traps worth remembering. `docs/draft-brief.md` - the drafter's brief.
