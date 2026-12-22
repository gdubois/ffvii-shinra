# skill gotchas (ffvii-shinra)

- `references/platform-ps1.md`: FF7 PSX `INIT/WINDOW.BIN` is NOT LZSS on-disc - it is a plain
  archive of gzip members with `u16 cmpSize, u16 rawSize, u16 dirID` headers (index implicit by
  order per dirID); ff7tools `trans`/`untrans` parse it straight. Font = member (0,1): 32 B header
  + 256 cells x 128 B (16x16 px, 4bpp); per-char metrics (width | kern<<5) = member (1,0); window
  strings = (0,0). fan-translation font swaps are a member-level job, never a whole-file swap
  (the strings member carries the translation).
- `scripts/sheet.py`: `--crop x,y,w,h` with the rect reaching past the image edge dies with
  `struct.error: 'I' format requires 0 <= number <= 4294967295` while writing a zero/negative-sized
  PNG; clamp or validate the rect. Emulator shots here are 320x240, so crop rects from a
  full-size reference frame must be halved.
- `ff7tools/untrans` on a repacked 740 MB FF7 image takes ~20 min (it re-scans the disc per
  file), not the ~30 s quoted for a stock image; let its stdout go to a file - piping it
  through `tail` inside a supervised command left the process sleeping on a full pipe with
  the dumps already complete.
- `references/platform-ps1.md`: FF7 `FIELD/*.DAT` = u32 cmpSize + LZSS(payload with a
  7-section pointer table). ff7tools `trans` shrinking the raw file (MD1_1.DAT
  16432 -> 14121 B) is re-compression, NOT dropped data; check roundtrips on the
  decompressed sections, never on raw bytes.
- `references/platform-ps1.md`: `ff7.textExtent` is not a screen-fit oracle - it reserves
  the widest player-entered name for {NAME}/{CHOICE} (ff7tools README ~527), returning
  486-800 for strings whose actual window in the same map is 209-309. `trans`'s 296
  "too wide" is a style constant; the real box is the WSIZE instruction operands
  (`code[instr+6:instr+10]`).
- `references/platform-ps1.md`: `ff7.encodeFieldText()` on an `untrans` dump string does
  not reproduce the stored bytes on every map (absent in EALIN_2, TIN_1) - verify the
  encoded bytes occur in the .DAT before any byte-level field string edit.
- `references/platform-ps1.md`: the `data/WINDOW.*.bin` that `extract_data.py` writes holds
  only two archive members - dirID 0 = font texture (32800 B), dirID 1 = metrics (1302 B).
  Indexing them as on-disc `(0,0)=strings, (0,1)=font, (1,0)=metrics` picks the metrics
  when you wanted the font; check member sizes, not IDs.
- `references/platform-ps1.md`: PS1 button glyphs (`0xF7` triangle, `0xF8` square,
  `0xF9` cross, `0xE6`) have no ink in the `WINDOW.BIN` font texture at all - the engine
  draws them as sprites, so a font swap cannot lose them. Only `0x80` (heart) is a real
  font cell. Item icons in menus/battle are engine-drawn too, never text codes.
- `references/platform-ps1.md`: `shutil.copytree(..., ignore=ignore_patterns("field"))`
  matches any path *component* named `field` - a file called `field` disappears with the
  directory. Name the ignore and check the tree afterwards, don't trust the call.
- `references/platform-ps1.md`: `ff7tools trans` rewrites a section from the whole dump
  directory - a tree holding only the changed `.txt` maps fails (`world/world.txt` style
  missing-file errors) and can half-write the section. Copy the source section dirs
  wholesale and overwrite only the maps whose text changed.
- `references/platform-ps1.md`: `trans` rewrites every section dir it is given
  (kernel, menu, executables, world, minigames) and its field text path is lossy on some
  SAC maps - ship only the section you actually edited (collect the changed `FIELD/*.DAT`
  and overlay those), leave the rest of the disc bytes alone.
- `references/platform-ps1.md`: dump-tree map counts differ between mods of the same game
  (SAC disc 1: 474 field maps with text, R06g: 697), so port text properties by the action
  label in the dump header (`(earith action 5)`), never by file index or block position.
- `references/emulator-qa.md`: `emu.py --emu`/`--bios` are resolved against the emulator
  child's cwd, not the shell's - a `../tools/...` relative path dies with
  `FileNotFoundError` in `Popen`. Pass absolute paths.
- `references/emulator-qa.md`: with `--route` but no `--shot-every`/`--shots`, `emu.py`
  writes zero frames yet still exits 0 and reports `smoke ok` from `final.png` alone.
  Check the `shots N` line, not just the smoke verdict.
- `references/platform-ps1.md`: FF7 PSX per-file compression differs - `BATTLE/BATINI.X`
  is `u32 decomp size + u32 0 + gzip member` (member header XFL=00, OS=00; zlib level 6
  reproduces the retail member byte-for-byte). LZSS-decoding it yields 19,718 B of garbage, so
  every "wholesale rewrite" conclusion drawn from that decode is wrong. Check the member magic
  before choosing a codec.
- `references/platform-ps1.md`: PAL and USA `BATINI.X` are the same length (10,164 B) with
  identical code offsets, but every RAM-address immediate in PAL is shifted +0x14
  (PAL engine is 342,208 B vs USA 342,188). Align mod ports by instruction context, and
  diff a mod against its own region's clean base - not against another region.
- `references/emulator-qa.md`: to prove a constant really is the thing you patched without
  grinding to a scenario that exercises it, build a variant with the constant set to a
  visible value (e.g. damage cap 8), run the identical route on both builds, and diff the
  `L.dump_ram` frames (`emu.py --script probe.lua`); the diff shows the live value.
- `references/emulator-qa.md`: route shots are only comparable with everything else identical
  (image bytes, session, emulator portable dir/memcards). Two runs of the *same* image can agree to
  frame ~12000 then diverge (battle RNG / portable state). Run a control of the reference image in
  the same session before blaming a patch for a late-frame diff.
- `references/emulator-qa.md`: `scripts/emu.py` chdir's before spawning, so `--emu`/`--bios` need
  absolute paths - a repo-relative path fails with FileNotFoundError on a file that exists.
- `references/platform-ps1.md`: disc-image bases carry bad EDC sectors from the rip, and a repack
  only fixes the sectors it rewrites. Run the EDC repair (`fixedc`: 4 sectors per FF7 disc) before
  hashing/shipping - that pass is what made two different SAC bases yield byte-identical discs.
- `references/patch-packaging.md`: `xdelta3 -D` is a window/compression parameter, not encode.
  Encode `-f -e -s base target delta`; decode `-f -d -s base delta out`. Wrong flags exit 1, and
  `capture_output=True` hides the message unless you print stderr.
- `references/platform-ps1.md`: a submodule dir named `psxkit` holding the package `psxkit/psxkit`
  shadows it for `python3 -m psxkit` run from the superproject root (namespace package wins) - use
  `PYTHONPATH=psxkit` or run inside the submodule.
- `references/platform-ps1.md`: porting another build's wording by table index works, but its blank
  padding is not the anchor - The Reunion's `Kernel2.txt` blocks drop some of the PS1's unused slots
  (`# Armour descriptions` text starts 2 slots earlier than PS1 `armor_help`), so align on the first
  entry that holds text and fail loudly when the offsets disagree instead of shifting onto wrong slots.
- `references/platform-ps1.md`: PC-side corpora use bare placeholders (`{ITEM}`, `{CHAR}`); the PS1
  kernel encoder needs the operand-pair form (`{ITEM ff ff}`, `{CHAR ff ff}`) or it raises
  `Syntax error in command`.
- `references/platform-ps1.md`: PS1 kernel corpora also carry PC typography the disc font has no glyph
  for (curly quotes, en/em dash, ellipsis as one char) - fold to ASCII before the encode check or the
  line is simply unencodable.
- `references/platform-ps1.md`: ff7tools' kernel encoder *accepts* field markup (`{RED}`) and emits
  a byte the kernel decoder reads back as `Ù` - validate inserted kernel text by encoding then
  `decodeKernelText`-ing and comparing, never by "encode did not raise". The Reunion corpus's 161
  `{RED}` prefixes line up 1:1 with the PS1 kernel's 161 `{COLOR 02}` prefixes.
- `references/patch-packaging.md`: ff7tools `trans` leaves a `<file>.orig` copy next to everything it
  rewrites, and rewrites files whose text did not change (BATTLE.X, SCENE.BIN, MENU/*.MNU,
  MINI/CHOCOBO.BIN, MINI/SNOBO2.BIN churn on an untouched dump). Delete `**/*.orig` before
  `iso_pack.pack`, or they become new ISO directory entries.
- `references/platform-ps1.md`: ff7tools' kernel encoder maps capital letters to compact codes
  (0x23 `C`, 0x26 `F`, 0x2D `M`, 0x30 `P` ...) and `/` to 0x0F, so a Reunion status list
  ("Poison/Confusion/Sleep/...") stays one unbreakable 43-glyph run: it is text, not icons, and a
  wrap check has to charge it the whole width (275 px) - it cannot fit any PS1 help box.
- `references/platform-ps1.md`: PS1 kernel help boxes are much narrower than the PC ones. Brackets
  measured off SAC v1.0.5's own wording (2-line tables, px): ability_help [167,168),
  item_help [171,174), accessory_help [166,167), armor_help [148,151), materia_help [178,181),
  weapon_help [153,187), command_help [165,186), battle [191,210). Name tables give only a lower
  bound (the widest name already on the disc), so a too-wide name is flagged, never vetoed.
- `references/platform-ps1.md`: a kernel string wider than its box cannot wrap (no space to break
  at) and one that needs a third line runs over the window below it, so porting PC corpus wording
  needs a per-table fit gate; strings that fail it keep the disc's own wording instead of shipping
  clipped text.
- `references/platform-ps1.md`: a corpus block and the dump table it lands in are *not* index
  aligned when the table was padded by a different tool than the engine pads its name table - the
  alignment offset shifts every index (here by one). Patching imported wording by table index
  therefore writes the neighbour's row: rewrite descriptions by matching the corpus text, and let
  the fit gate report which rows changed.
- `references/platform-ps1.md`: status/effect names shown by the game live in their own dump file
  (`battle/status.txt`), not in the help tables being edited. Reworded help text has to use those
  names (this disc's menu says Fury, Sadness, Paralyze, Petrify), or the help line and the status
  menu name the same effect differently on two screens.
- `references/platform-ps1.md`: separator choice decides whether a string can wrap at all. A
  slash-joined list with no spaces ("Fire/Ice/Lightning/Earth") is one unbreakable token and
  overflows the box however short the parts are; the same words comma-separated wrap inside it.
- `references/platform-ps1.md`: ff7tools `trans` refuses a partial image directory - it probes
  `MINT/DISKINFO.CNF` for the disc ID, then walks its own fixed list of members, so it fails with
  "Cannot find DISKINFO.CNF" or a missing `menu/main.txt`/`SCUS_941.63`. Translating one member still
  needs a complete unpacked tree and the complete dump set; collect the member you want afterwards.
- `references/platform-ps1.md`: ff7 kernel string tables are fixed-length offset tables. Building one
  with fewer rows than the format declares makes the reader assert inside its offset parse
  (`endOfString`); pad to the slot count the disc uses, even for blank slots.
- `references/platform-ps1.md`: the *field* name codes in ff7tools are the PS1 spellings
  `{AERITH}`, `{RED XIII}`, `{CAIT SITH}`, `{CID}`, `{PARTY #1..3}` - PC corpora write `{AERIS}`,
  so a PC->PS1 macro fold is required (91 strings here). `{RED}` is a *color* code in field text,
  never the character name: folding it corrupts colors.
- `references/platform-ps1.md`: field button glyphs encode only as the literal chars 〇 △ ☐ ✕
  (0xF6-0xF9); ① is not in the charset and `encode` fails through a
  `ValueError: substring not found` from `charset.index`.
- `references/platform-ps1.md`: `ff7text.extent(text, metrics)` is the field-string oracle - widest
  hard line and hard-line count, name codes charged 9 characters, `{CHOICE}` its 10 spaces - and it
  encodes first, so a fit gate built on it cannot disagree with what `trans` later refuses. Hand-
  rolling field widths from `charWidth` re-implements it worse.
- `references/platform-ps1.md`: a PC remake's field corpus holds only the *used* strings of a scene
  in string-table order (`NNNN_<name>.txt`, `------` separators, `#` annotation lines, a trailing
  separator that is not a string); pair them with the dump's used slots only, then refuse the map
  when the counts differ. 134 of 474 SAC maps disagree here (mostly +1..+3 strings) because the PC
  version restructured those scripts.
- `references/platform-ps1.md`: PC scene file names shift a leading digit after the letter prefix
  (`5MIN1_2` -> `min51_2`, `4SBWY_1` -> `sbwy4_1`).
- `references/platform-ps1.md`: a field string slot is referenced by a message instruction in that
  scene's script bytecode (the dump header `(ti action 4, ti talk)` is that instruction). A translation
  with more lines than the PS1 script has calls cannot be text-patched in, and pairing by position
  shifts every following line onto the wrong trigger/speaker. Align on the speaker sequence, port the
  1:1 pairs, and treat the count difference as a script change, not a text change.
- `references/platform-ps1.md`: when two versions' scene scripts differ in string count, classify
  before patching: same cast order with extra beats (alignable) vs different `{CHOICE}` structure or
  cast order (real interaction difference - leave it alone).
- `references/platform-ps1.md`: a PC remake's wording can rename characters the PS1 dump spells
  elsewhere (Reunion writes Leno for Reno), so porting field text alone makes two screens name the same
  man differently; settle a name list across field/battle/world/menu dumps first.
- `references/platform-ps1.md`: FF7 field `trans` rewrites each message instruction's `WSIZE`
  operand to fit what it encodes (217 -> 238 px for a wider line), so ported wording wider than the
  shipped box does not need a separate window-growth patch - but check the boxes that *shrink* when
  wording gets shorter, that is where clipping shows up.
- `references/platform-ps1.md`: some FF7 field maps (2 KB stubs like `BLACKBGA.DAT`, plus odd ones
  like `DUMMY`/`FALLP`) have event string-offset tables running past the section: `ff7tools` prints
  the map name, then dies - a disc build aborts mid-run with only a bare `unpack_from` message.
  Probe the event section per map inside `translateFields` and print a skip line; ~86 of 787 maps
  need it.
- `references/platform-ps1.md`: a flag that takes a list (`--map A B C`) must come last in the
  command line; a hand-built probe with `--windows`/`--widen` after it silently parsed as map names
  and reported the widening gate as broken.
- `references/platform-ps1.md`: neither ff7tools width oracle is a clip test - `ff7text.extent` and
  `ff7.textExtent` both exceed the box an untouched FF7 disc draws in 2319 of 13895 field windows
  (16.7%), because brace codes are charged nine characters. Gate new wording on *growth* over the
  string the box already holds, never on absolute measured extent.
- `references/translation.md`: a wording drafter with no measurement loop misses the box on ~19% of
  rows (37 of 200); give the worker the build's own veto as a one-command checker (see
  `tools/fitcheck.py` in ffvii-shinra) and make its exit code the worker's acceptance test.
- `references/platform-ps1.md`: in `ff7text.extent`, a real `\n` encodes 0xE7 (line break) while
  `{NEW}` encodes 0xE8 = NEW PAGE, which resets the line counter: the returned height is the tallest
  page x 16 px, capped at 13 lines, and a `{NEW}\n` pair opens the next page with a blank line. A
  wording's line budget is therefore per page, not per string.

- `references/translation.md` §Names: check what the disc actually prints before writing a name
  `FOLD`/`RESIDUE` rule - grep the dump tree for both spellings and read the engine's own tables
  (`kernel/init_name.txt`, `menu/default_name.txt`, battle name plates). Here a doc asserted the
  disc's name table printed `Aeris`, and the tool folded the official `Aerith` -> `Aeris`, so every
  accepted override row spelled the name differently from the engine's own table (`Aerith`).

- `references/translation.md` §Replacing whole strings: a wording pass that swaps a string wholesale
  also deletes the color macros the color pass had put inside it (ffvii-shinra: 7039 of the 10398
  replaced field strings lost `{BLUE}item{WHITE}` or `{YELLOW}name{WHITE}`, only 68 gained). Carry
  them at the write site: re-wrap the span each color macro enclosed when that span survives verbatim
  and occurs exactly once in the new text, leave the rest uncolored instead of guessing, and print a
  `colors carried` count in the pass summary so the next regression shows up in one number.

- `references/platform-ps1.md` §Archives: measure cross-disc text identity before planning per-disc
  drafting. FF7 SAC v1.0.5 ships the same field wording on all three discs (471 of 474 extracted
  field texts byte-identical) while 469 of 474 FIELD `.DAT` members differ per disc in their non-text
  parts, so one drafted overrides table covers every disc and the drafting cost is not ×3.
- `references/translation.md` §Color gates: a text gate that strips color macros before comparing
  (ffvii-shinra's `verify_field_text`) proves wording only - a color regression passes it silently.
  Hold coverage at the dump level (macro occurrences per pool against the R06g census) instead.
  Related: color pairing restricted to one map at a time silently drops every R06g label whose
  partner lives on another map (ffvii-shinra disc 1: 453 colored first lines were only reachable
  through a cross-map second pass); "speaker names render white" playtest reports are coverage
  findings, not build losses - check dumps before images.

- `references/platform-ps1.md` §Tooling: growing a buffer with `out += chunk` on bytes is quadratic
  in file size - `psxkit.iso.read_extent` did it per sector, so `tools/img_diff.py` lost three 1 h
  budgets on disc 3 (ffvii-shinra, 2026-12-06). psxkit `c80c029` reads the contiguous raw span once
  and slices at the 2352-byte stride: the same comparison is 27 s straight from /mnt. When a
  full-image tool "hangs", check the append pattern first - the cost is often memcpy, not I/O.
- FF7's `INIT/YAMADA.BIN` is a table of (lba, size) pairs the engine resolves by absolute LBA,
  ignoring the ISO directory for the files named there (BATTLE.X proven by a directory-canary boot,
  ffvii-shinra 2026-12-07). A repack that moves or resizes a member must rewrite its pair
  (`psxkit.iso.yamada_sync`, called by `pack`); a stale pair silently loads the vacated slot's old
  bytes and every image-level gate still passes.
- A relocated member sitting ~15 sectors from the disc end stalls the engine's load before any code
  runs; the same bytes mid-disc load fine. Zero-padding the tail with raw bytes does not help - the
  pad sectors are not valid MODE2. Keep relocated members away from EOF or pad with valid sectors.
- `emu.py` converts `.psx` screenshots to `.png` only on a clean exit: a run killed by its own
  timeout leaves `.psx` files behind. Convert them with `emu.to_png(path)` instead of re-running.
- `references/platform-ps1.md` §ISO9660: SAC images carry stale duplicate directory sectors the
  PVD-rooted walk never reaches (disc 1: BATTLE.X has a record in the live tail tree, BATTLE
  extent lba 316102, and a second copy mid-disc at sector 17577 that no walk touches). `unpack`'s
  layout.json recorded the stale copy, so `pack` patched a record the game never reads: new bytes
  placed, directory still pointing at the old slot, and the image-level gates read the same stale
  record as the layout instead of the walk. Patch dir records by the offsets `listing`'s PVD-rooted
  walk reaches, never by layout offsets (`psxkit.iso.pack`'s `live` map, 2026-12-08); regression:
  `test_pack_patches_the_walk_record_not_a_stale_duplicate`.
- A packed disc has no free run at all (ffvii-shinra disc 1: largest free run 2 sectors), so
  `pack`'s in-slot check must count the file's own old extent as free - the rewrite starts over it.
  Counting it as an obstacle sends every same-size rewrite through the relocate path, which on a
  run-less disc evicts dir extents to steal space: WINDOW.BIN (7 sectors) took 7 of the 71-sector
  run FIELD/'s extent freed, leaving 53 for the 64-sector yamada-resolved BATTLE.X and a build
  raise (2026-12-08). `psxkit.iso.pack`'s `slot_room` `own` argument; regression:
  `test_pack_keeps_same_size_rewrites_off_the_free_runs`.
- The PCSX-Redux AppImage needs FUSE, which this WSL2 box lacks: it exits 127 with an extraction
  hint. QA runs use the extracted copy `tools/pcsx/squashfs-root/usr/bin/pcsx-redux`.
- A QA probe shares the box with the build: run beside a rebuild chain the opening-battle probe
  crawled at ~55 fps (idle: ~330 fps) and its wall timeout fired mid-battle, looking like a stall.
  Probe on an idle CPU or raise `--timeout` past the frame count at the observed fps. A stalled
  game shows as frames *stopping* (emulator at 0% CPU, no new shots) plus a flat final shot - not
  a busy loop.
- The opening battle triggers on the post-walk `3000 up` walk, not on circle inputs, and the
  command menu auto-opens at battle start: a QA route that goes silent too early never reaches the
  battle (every shot is the pre-battle alley), which reads exactly like a freeze. Confirm the
  battle rendered (HP plate, menu) before reading a hold as a verdict.
- RAM chunk hashes do not discriminate freeze: the same ambient chunk set changes during title,
  field walk and battle alike. Judge freeze from the shots (HP, cursor, enemy poses across the
  hold), hashes only as corroboration.
- A module-loaded engine (merged or the author's module as-is) black-stalls at the first battle
  load on this emulator with the probe log frozen at ~F18000-F18060 and the run hitting its wall
  timeout (exit 124); the vanilla SAC base completes the same route. A frozen probe log at that
  frame is the stall signature, not a slow load.
- `emu.py --emu` must be an absolute path (`realpath`): the emulator is spawned with a different
  cwd, so a relative `--emu` dies with `FileNotFoundError` before the run starts, after the disc
  has already been packed.
- PS1 engine code on these discs is little-endian in file and RAM. Big-endian disassembly or
  word scans of BATTLE.X produce plausible garbage (a `jal` that "doesn't exist", instructions
  that decode to nonsense). capstone: `CS_MODE_LITTLE_ENDIAN`; word scans: `struct.unpack("<I",…)`.
- On this WSL box the PCSX-Redux AppImage cannot be FUSE-mounted and `emu.py`'s tools/ lookup
  wants `pcsx-redux.exe`; launch the extracted copy with an absolute path:
  `--emu "$(realpath tools/pcsx/squashfs-root/usr/bin/pcsx-redux)"`.

## CTB Wait: the pause is one jump-table word, and bands lie (2026-12-08)
- SAC's Wait-mode pause is a 28-entry jump table at BATTLE.X file 0x1B0 (guest 0x800A01B0),
  consulted when ATB mode@0x800F7DAA==2. Entry 1 (the main command menu) shipped pointing at the
  no-pause stub 0x800A38B0, so Wait "does nothing" on the main menu while submenus pause. The fix
  retargets that one word to the pause stub 0x800A38AC; `tools/verify_final.py` pins it per image.
  Do not graft whole third-party battle engines (CTBplus) onto SAC's assets: they black-stall at
  the first battle load (history, 2026-12-08).
- `flow_check` bands: the LIMIT gauge (x~280-310, y~176-181) blinks whenever Limit is ready and
  the command-menu cursor blinks too - a naive status-window band reports false FLOW on a frozen
  clock. Use the HP-digit band `112,174,180,194`, or compare the window start-vs-end.
- The menu halfword 0x800F3896 reads 1 with the command menu open and 0/FFFF closed (corrected
  probe). An earlier probe reading it inverted sent the w43 analysis chasing a non-bug.
- `work/` is gitignored: a finding that must survive the clone lives in `docs/history.md`, not in
  a `work/*.md` - and nothing tracked may reference a `work/` path as its record.
- PCSX-Redux read breakpoints fire on access-width match, not overlap: a 1-byte read bp on
  0x800F7DA6 never fired on the 2-byte `lhu` there (the v1 hunk harness logged `readHits=0`), while the
  matching 2-byte bp fired on that `lhu` (pc 0x800AE9F8) and on the other battle-speed readers. Match
  the bp width to the instruction's access (`lhu` = 2 bytes) or a live reader reads as dead.
- `tools/check_release.py --roundtrip` mkstemp's a full-size `.bin` in `work/sac` per delta and
  unlinks it on success; a run killed mid-way (timeout) leaves a 728 MB orphan there - delete it
  before rerunning. On this DrvFs box the run itself swings 2x-5x with page-cache state (119 s
  warm, >10 min cold): give it a long timeout, do not read the first slow run as a hang.
- `--debugger` boot segfaults on this box are INTERMITTENT and are NOT a hook-range alignment
  bug. probe_skip3 (unaligned 0x800F50B0-0x800F50BC) crashed twice, but run7 (probe_skip6, the
  ALIGNED 0x800F50B0-0x800F50C0 range run4 handled fine) also segfaulted at boot with an empty
  log; run4 and run5a (debugger, no hooks / five hooks + on_frame) booted fine. So aligning the
  range does not fix it - it is a flaky PCSX-Redux boot crash. Practical rule: retry a debugger
  run 2-3x before believing a segfault, and treat any one successful run's data (run4's writer
  PCs) as valid. Never conclude "the patch broke boot" from a single crash.
- A Start press during a battle animation does NOT skip anything in vanilla (or in our images):
  it stalls the animation driver mid-play - the per-frame battle words freeze in one phase and the
  battle never resumes (runs 5c/5d, 2026-12-09). Never put `start` in a QA route mid-animation
  expecting a skip; and never build a skip feature on top of the engine's own Start handling.

## Emulator QA: the verdict comes from FFI probes, not screenshots (2026-12-10)
- **Verify runtime state with FFI probes, not screenshots.** A full screenshot cannot answer
  "is the clock frozen / did the timer tick / is the pause gate set": FF7 battles animate
  sprites even when the clock is frozen (the only visual proxy is a cropped static band -
  flow_check's HP band `112,174,180,194`), and RAM chunk hashes cannot discriminate freeze
  either (title/field/battle all change alike). The ground truth is the control words in
  RAM. Attach a probe with `emu.py --script` using the skill's `L.*` API (`L.on_frame`,
  `L.on_read`/`on_write`/`on_exec` with `--debugger`, `L.dump_ram`) + `require("ffi")` /
  `PCSX.getMemPtr()` (references/emulator-qa.md:114). Screenshots corroborate; the probe decides.
- FF7 control words (guest): pause halfword `0x800F7DE8` (bit0 = clock frozen), ATB mode
  `0x800F7DAA` (2 = Wait), command-menu word `0x800F3896`, battle-speed modifier
  `0x800F7DA6`. The generic probe home is the skill's `scripts/lua/probes/` (ramdump.lua,
  watch.lua) + `scripts/` (ramsearch.py, qa_gate.py); FF7-specific probes live in `tools/qa/`.
- **A route line's number is the button HOLD duration** (`L.press(buttons, frames)`): `6 circle`
  holds 6 frames, `150 -` idles 150. A Start tap for menu requests wants a short hold (4 frames);
  a long hold keeps the engine's pause path re-triggering (qa_limitrun5).
- **Probe `L.shot` names need the `.png` suffix**: the driver writes `<name>.psx` and converts
  only `*.psx` at exit; a name without the extension is left raw and invisible to the sheet.
- **The entity gauge bytes gate the LIMIT row but are not the consumed gauge**: they stay 0xFF
  after a legitimate limit break (qa_limitrun3/4/5 `CONSUMED false`). Never use them for a
  consumption verdict; the cinematic + damage numbers + victory are the execution proof.
- **Recreate save states from a clean boot after any ISO change** (user note, 2026-12-10): a
  state older than the image carries the old build's pointers; `emu.py` warns but runs anyway.
- **Start during a limit cinematic is the engine's native Pause badge + stall**, not a skip
  (qa_limitrun5): the episode never completes while Start is held/requested. Any skip feature
  (status.md #2) must hook the animation driver's step state, not the Start path.
- **The PCSX-Redux AppImage will not exec on this box** (exit 127 / FUSE-less WSL kernel):
  use the already-extracted `tools/pcsx/squashfs-root/usr/bin/pcsx-redux` with an ABSOLUTE
  path - `emu.py` resolves a relative `--emu` against the skill's own directory, so a
  repo-relative path fails with FileNotFoundError (2026-12-10, work/qa_ffwd).
- **Read cave data slots as `CAVE + slot`, never a remembered base**: the ffwd hook's debug
  counters read 0 for two runs because the probe hard-coded `0x800D162C` instead of the cave's
  `0x800D152C` (2026-12-10, work/qa_ffwd4/5). Derive probe addresses from the patcher's
  constants (`tools/ffwd_port.py`), or paste them from the same source.
- **A probe's per-window delta is not a rate**: `probe_ffwd.lua` logs deltas per 60 frames, so
  "~91/window" means the battle tick is near-idle (Wait mode on an open menu), not "one tick per
  frame". State rates per frame, or the clock cannot confirm/deny a pump (2026-12-10).
- **A function with no static callers is not dead**: jal/branch/pointer-byte scans found no
  caller for either battle-tick candidate, yet the tick at `0x800A3828` runs (its CTB gate is in
  the shipped image and works in play) - the engine reaches it through a runtime pointer. Prove
  liveness with a shipped, play-verified patch in the function, never with caller scans
  (2026-12-10, work/qa_ffwd8-11: the ffwd hook sat in an unused variant at 0x800A38FC and never
  fired; the site word showing the jal proves the image is patched, not that the code runs).
- **`--debugger` + `--state-in` hangs with an empty Lua log** (exit 124, no frames logged): the
  watchpoint-probe route from a battle state is unusable on this build; the dynarec cold route
  with per-line-flushed `L.log` is the working harness (2026-12-10, work/qa_ffwd12).
- **RAM pokes prove nothing on PCSX-Redux's dynarec**: cached blocks are not invalidated
  against raw writes, so a poked jal fires only on retranslation while the original code keeps
  running (qa_ffwd16/18's single D_ENT). Hook evidence must be baked in at build time; use pokes
  only to force a retranslation deliberately.
- **A probe script must not advance frames itself**: top-level `while true do emu.frameadvance()`
  nests inside the driver's own advance and deadlocks the run (0% CPU, empty log, timeout -
  qa_ffwd20). Log through `L.log` inside `L.on_frame`; `io.open("/dev/tty", "a")` inside
  emulator Lua is silently dropped, so probes that log there produce empty runs.
- **Hand-encoded branch targets must keep the rs field**: masking a resolved beqz/bnez with
  0xFC000000 (the j/jal mask) zeroes rs, so the branch reads $r0 and becomes a constant
  (always/never taken) - the ffwd cave's gates silently inverted and the run phantom-pumped and
  hung (qa_ffwd22, 2026-12-10). Branches need 0xFFE00000. Decode every emitted branch word in
  the unit tests (`test_branches_keep_their_register_field`), never trust the assembler loop.
- **The battle module's "zero padding" is game scratch at runtime**: the ffwd cave's debug
  counters wrote 16 bytes at 0x800D1634 every gated entry and the run froze (qa_ffwd22). A file
  region the linker left zero is not free RAM; keep patches code-only or find scratch by proof.
- **MIPS branch offsets are relative to the delay slot**: the target is `(PC+4) + off*4` with
  PC the branch word, i.e. `off = tgt - i - 2`. A resolver and a unit interpreter that share a
  house convention (`PC+8`, or `pc + off*4` with pc past the delay slot) agree with each other
  while every branch on hardware lands one word early - 9/9 tests green, cave spins forever
  (qa_ffwd26, 2026-12-10). Encode and interpret with the hardware formula, and pin it with a
  test that must time out on the wrong convention.
- **A hold window that replaces walk input prevents the scripted first-battle trigger**: the
  opening battle's trigger frame is non-deterministic across runs, and a code/hold window over
  the walk killed it even on the deterministic `work/qa_limitforce/route_ext.txt` (battle
  ~F17880-25608) (qa_ffwd37-42, 2026-12-10). Measure in-battle behavior with the hold starting
  strictly after the actor word flips, never over the walk.
- **`release_patch.py`'s stem does not pick the image dir**: it encodes whatever `<our-images-dir>`
  you pass under the stem you name, so set A's dir with the `-r07` stem silently ships set A
  deltas; `check_release --roundtrip` then reports "does not reproduce" and the applied size is
  the wrong set's (2026-12-10: 742,923,888 vs 742,900,368 on set B disc 1). Read the target
  name on release_patch's own `dN: ... -> <image>` line; it is the only place the pair is shown.
- **The PCSX-Redux AppImage dies with exit 127 when FUSE is unavailable** (WSL2 without a FUSE
  mount: "You might still be able to extract the contents of this AppImage"): every scripted run
  failed at exec with 0 shots and `final NO` (2026-12-11, qa_ffwd_u first launch). The extracted
  tree ships beside it: run `tools/pcsx/squashfs-root/usr/bin/pcsx-redux` via `--emu` instead.
  The AppImage is the fallback only when the extracted tree is missing.
- **PCSX-Redux hardware watchpoints on per-frame words are fatal**: an `L.on_write` on a word the
  GPU rewrites every frame (display word `0x8009665C`) pays a pause/resume round-trip per hit and
  drops a headless `--debugger` run from ~140 fps to ~1.3 fps - the episode/target is never reached
  (qa_ffwd_cutwriter died at ~f840, 2026-12-11). Watch only rare addresses: the episode-specific
  word `0x800782F4` is quiet outside the episode (0 hits / 1200 frames) and runs ~138 fps.
  Registration itself is cheap (~11%: 138 vs 155 fps at 0 wp); the per-hit cost on a hot address is
  what kills the run. Detail: `docs/ffwd-re-findings.md` §Tracing-tool characterization.

## Pre-commit hook on Windows: `python3` can be a Store stub (2026-12-13)

- The skill hook (`tools/hooks/pre-commit`) invoked bare `python3` in three places; on a Windows
  host whose only `python3` on PATH is the Microsoft Store alias stub
  (`%LOCALAPPDATA%\Microsoft\WindowsApps\python3.exe`, exits with "Python was not found"), every
  docs-only commit died in the hook with the generic "README/release notes disagree" echo -
  `check_release.py` never ran, and the release tables were in fact consistent (manual run with
  the host `python`: "6 images, 6 deltas, 0 mismatch(es)"). `py -3` was stale too (pointed at a
  removed Python313). Fix in the hook: resolve `PY` once (`python3` if it runs, else `python`,
  else `py`) and use it in the NUL check, `$CHECK`, and `check_release`; hosts where `python3`
  works are unchanged. Symptom to recognize: a docs-only commit failing the release check while a
  manual `check_release.py` passes - suspect the interpreter, not the tables.
- **The same host cannot run the pytest half of the check natively**: `tools/bios/` (the
  gitignored `scph5500.bin` QA dir, README repository map) is a WSL symlink; Windows Python
  cannot stat WSL symlinks (`OSError: [WinError 1920]`), and pytest 9 collection stats every
  candidate under `tools/`, so `pytest tools/tests` dies at collection no matter which file is
  targeted (`--ignore=tools/bios` does not help). The full check is green under WSL python3
  (167 passed + ruff + mypy, 2026-12-13) - treat WSL as the check runtime on Windows hosts and
  do not "fix" the repo for it.
- **`sac_atb` image builds are not byte-reproducible across runs**: two same-day rebuilds of the
  same set (same inputs, same tools) produced different image sha1s, so a table sha1 can only be
  met by the original bytes - never by "rebuild and hope". A partial cycle (the 2026-12-13
  experimental overwrite of the r07 release folder) desyncs the folder from the published deltas
  silently; `verify_final` + `check_release` are the catchers, and the recovery is to apply the
  published deltas back onto the SAC base (`xdelta3 -d -s base delta image`), not to rebuild.
  xdelta3 is not shipped: build it from jmacd/xdelta with `cmake -DXD3_LIB_LZMA=ON` (the deltas
  use LZMA secondary - a plain build fails to decode with "unavailable secondary compressor");
  on Windows hosts the ELF binary lives at the gitignored `tools/xdelta3` and runs under WSL, so
  `check_release --roundtrip` needs WSL python3 too.
- **A boot run that stalls to `--timeout` with 0 shots and no `final.png` is a disc-image problem,
  not a probe bug**: on 2026-12-14 the repo-root `[Disc 1].cue/.bin` copies were deleted mid-run by
  workspace cleanup (the build-dir copies under `archeology_ctb_chicago_color_r07/` survived) and
  every emulator launch against the vanished path hung silently - 40-frame control runs timed out
  at 240 s and 500 s with identical signatures. Before debugging probes, re-run the bare library
  (`emu.py <cue> --frames 40`, no `--script`) against the same image: a clean `final frame 40`
  clears the image; a stall means point QA at the build-dir image (the root copies are convenience
  duplicates, gitignored, and not protected by anything).
- **Code bytes on disk are little-endian; live RAM is big-endian - manual scans must match the
  disk order and the kseg0 target formula**: the boot EXE text and every `.X` gunzip stream store
  instructions LE (the loader swaps to BE in RAM); `tools/psx_disasm.py` decodes the disk order
  with LE capstone, so its windows are trustworthy. Hand-rolled scans that read `>I` words, or that
  compute a `jal`/`j` target as module-base + field<<2, produce false negatives and false positives
  (2026-12-15: a BE-read census "missed" three real `jal 0x801B0000` sites). Correct manual form:
  LE words, target = `0x80000000 | (field << 2)` absolute; `work/battle_x_dec.bin` is the gunzip of
  `BATTLE.X[8:]` verbatim (LE order). Validate any window against a live RAM capture before
  trusting it.
- **PCSX-Redux dynarec: loads executed from an injected cave region lose register write-back -
  the trap that killed two hook shapes (2026-12-16, ffwd session 8).** A cave at `0x8004B97C`
  whose `lw`/`lhu` sit in the middle of hand-assembled code silently fails to update the
  destination register on PCSX-Redux (JIT): the old shape stored `lui`+1 (`0x80050001`) instead
  of the loaded clock, and the new shape's gate/pad verdict loads misread so the chord never
  fired. Retail code at the same addresses with the same delay-slot class works fine, so the
  failure follows the execution location, not the encoding - do not blame delay slots. Consequences:
  any store/load you hand-assemble in a cave must be assumed write-back-dead on PCSX-Redux; keep
  the clock-critical path load-free (carry the value across the jump in a register), and treat
  "cave executes but verdict misreads" traces as this quirk, not as a logic bug. DuckStation's
  dynarec is a separate codebase and was never shown to have it - ship-target proof still needs
  a real DuckStation run.
- **PS1 boot EXE "zero padding" is not dead space - and a save state carries the clobber with
  it (2026-12-17, ffwd session 9).** The boot EXE region around `0x8004B97C` looks like nop
  padding between tables but is indexed live data: the game rewrites words 3 and 6 during the
  New Game intro, so a hook cave placed there executes garbage and the game black-screens
  (DuckStation report). Two traps compound: (1) a DuckStation/PCSX save state restores the
  full 2 MB RAM including loaded code, so a state captured after the clobber drags the
  clobbered cave into every later run - shape bisects against such states measure the
  clobber, not the shapes; (2) cold-boot monitors that stop before the intro never see the
  write. Protocol: pick candidate zero runs, monitor them with `tools/qa/probe_cavefree.lua`
  across cold boot + intro + battle + field + episode before building; prove a freeze
  offline by parsing the state's RAM with `tools/qa/parse_duckstate.py` (container header at
  0xA8, zstd core, host-order u32 words, RAM base located by marker word).
- **Module/EXE file images carry instruction words little-endian; a big-endian census silently
  misses references (2026-12-17, cave tool).** Every image in this repo's pipeline (module
  extracts, boot EXE) stores each instruction word in little-endian byte order, and the
  census/validate decoders must be told: `tools/sac_atb.py` `gate_caves` passed `endian="big"`,
  so the two live `jal 0x800D1530` at the old cave head (`4c45030c`) decoded as a non-`jal`
  opcode, the census saw zero references, and an invalid cave was waved through. Same bytes,
  little-endian: `jal`, 2 refs, reject. Rule: scan these images with `endian="little"`
  explicitly. Pinned by `tools/tests/test_sac_atb.py`.

## Emulator QA: injected pad input is blind during the FF7 credits on PCSX-Redux (2026-12-17)

- Scripted overrides never reach the credits scene: pad word `0x80062D78` reads `00000000`
  through 6-frame taps and 380-frame near-continuous holds alike, while the cutscene clock keeps
  advancing +1/frame (`qa_credits_pad`, `qa_credits_hold`). DuckStation honors a gamepad START
  skip; PCSX-Redux honors no injected input shape there. Never build a clean-boot capture chain
  on PCSX-Redux; ride state-in (on a matching build) or DuckStation. Log the pad word mid-hold
  (`probe_capture.lua` `PAD` lines) to tell an unseen press from a no-effect one.

## Save states carry the capturing build's code and layout (2026-12-17)

- Restoring `d3_junon.state` onto a current repack yields garbage RAM (state word `2492` at f120,
  clk frozen): pack offsets depend on member names, and a stem change moves every file behind it,
  so the restored code matches nothing the rebuilt image expects (`qa_gatehook_si0/_si16`). A
  state is valid only on a build whose layout matches the capture; sanity-check the state word in
  the first frames before trusting any state-in run, and recreate states after any ISO change.

## Engine files load per scene: cave-span RAM reads mean nothing outside battle (2026-12-17)

- BATTLE.X is not resident during credits/field: `0x800F1E78` holds another module's bytes
  (`cc0220ed`/`62f014ba` through credits). Span-residency polling (the GV line) is only
  meaningful in-battle; a non-cave sum there is not corruption.

## FF7 title screen: credits never end; menu confirm is CIRCLE; PCSX-Redux takes injected input past the logo (2026-12-17)

- Corrects the "injected pad input is blind during the credits" entry above: that probe tapped
  before the FF7 logo card (f2164). A 300-frame START hold at f5000 (past the logo) skips the
  credits on PCSX-Redux and lands on the title menu (`qa_navfix14` s1 at f5600). An input-free
  timeline is still in credits at f14500 (`qa_navfix13`) - the credits truly never end, so the
  skip press is the only way in.
- The Squaresoft card (~f10500-11300) sits mid-credits and the menu is preceded by a black fade:
  "dark background" pixel gates fire on both, and a hand-glyph gate misfires on the Squaresoft
  text. Scene-gating the title menu by pixels is a trap; use the fixed-frame route instead (the
  boot sequence is deterministic per build: logo f2164 in every run).
- Title menu buttons: UP moves the hand (Continue -> New Game); **confirm is CIRCLE only** -
  300-frame START holds at f6200/f8000 and CROSS at f9200 left the menu untouched
  (`qa_navfix14`/`qa_navfix15`); CIRCLE at f9200 -> starfield (`qa_navfix16` s4). The repo's own
  `tools/routes/disc1-opening-battle.txt` already used circle. Verified recipe:
  `tools/routes/disc1-title-menu.txt`, run `qa_route1` reaches prologue gameplay (Aerith scene,
  f11000) with no human input.
- `L.shot` writes raw `.psx`: header `[w lo, w hi, h lo, h hi, 0]`; 16bpp on menu/field scenes,
  24bpp BGR on movie/prologue scenes - converters must branch on pixel depth (153600 vs 230400
  bytes at 320x240), not assume 16bpp.

## Lua `L.save_state` with a relative path lands in the emulator's CWD, not `--out` (2026-12-17)
A capture probe that writes `save_state("name.state")` drops the file next to the PCSX-Redux
binary (`tools/pcsx/`), because the Lua script's CWD is the emulator process's, not emu.py's
`--out` directory. Pass an absolute path or move the file afterwards; a capture run that
"finished" with an empty `--out` is the tell.

## Save states carry the capturing build's code: shape bisects must capture per build (2026-12-17)
A PCSX-Redux state includes the 2 MB of RAM, EXE text included. Restoring a state captured on
build X onto a rebuilt image Y runs X's code, not Y's: a bisect over hook shapes that reuses one
state measures nothing but X, and a pre-hook state erases a hook on restore. Capture the state
FROM the build under test (boot to the episode, `save_state`, restore that same build) before
drawing any conclusion from a restore run.

## FF7 battle menu: confirm is circle; a mash that stops at menu open stalls the battle (2026-12-17)
In the command menu circle confirms and cross does not: an 8000-frame cross mash left the menu
word parked at 0001 (`work/qa_diag`). An open menu waits for input by design, so any auto-mash
that stops pressing when the menu opens freezes the battle forever - mash through the menu or
never open it. The limit bar charges +8 per opening battle once attacks are circle-confirmed
(`work/qa_charge4`: 7A -> 82); cross-mashing never charged it.

## Saved-state zones can be encounter-less safe zones (2026-12-17)
`d3_junon_hook2` (coastal) and `d1_after_open` produced zero encounters in 30k/43k frames of
four-direction walking while input was verified live (`qa_move`: the party walks). Blind walking
cannot farm encounters from an arbitrary state: verify the zone actually has encounters (or use
a state from one) before building a charge-to-full-bar plan on it.

## PCSX-Redux: save_state in the boot/menu context crashes with 0xC0000005 (2026-12-17)

- Unmapped RAM words read as mode 2 in the first seconds, so a naive "mode 2 = battle" gate
  fires a false BATTLE at f301 and the following `save_state` takes the emulator down. Guard any
  state-capture path with `f >= 1200` plus a menu-word sanity check (`probe_capture.lua`).

## PCSX-Redux Lua cannot read scratchpad/IRAM (2026-12-17)
`PCSX.getMemPtr()` exposes the 2 MB main RAM only; there is no scratchpad reader in the Lua API
(`readMemory(0x1F800000, 4)` returns nil). A scratchpad/IRAM code census mid-run is impossible
from a probe; the only routes are parsing a save-state blob (format RE) or DuckStation's
debugger. Do not budget a probe run for a scratch dump.

## Data-poke closure for per-frame reader/writer doors (2026-12-17)
When a resident machine is suspected of ticking per-frame on a RAM word, poke the word
mid-episode and log frame-exact: a held poke plus zero reaction (words and screen) proves
neither a per-frame writer nor a per-frame reacting reader exists. This closed the
beat-machine counter-build door for free (findings Session 15) - prefer it over building a
resident-side counter diagnostic.

## DuckStation-Qt: `[InputSources] RawInput = true` makes injected keys dead to the pad (2026-12-17)
With RawInput on, DuckStation reads the keyboard through Windows raw input, which never sees
PostMessageW or SendInput keys - only Qt hotkeys (F10 screenshot etc.) still fire, so the
emulator looks alive while every pad press is ignored (a full evening of "dead keyboard"
probes: menu hand frozen, slot screen inert, SendInput inert). Set `RawInput = false` in
`settings.ini` (line under `[InputSources]`; the file is CRLF - plain `s/true/false/` sed
misses it) and DuckStation's Qt key path feeds the pad instead: PostMessageW taps then drive
the game, minimized or not, no focus needed. Verified end-to-end: credits skip (start),
menu up + circle, New Game into the opening movie (`work/qa_dsroute`).

## DuckStation save states carry loaded code: hook QA states must come from the hooked build (2026-12-18)
A DS save state is the full main RAM, including the EXE and every loaded module
(BATTLE.X among them): restoring a state captured from build X onto a build Y runs
X's code, not Y's. A hook baked into Y's disc is therefore invisible after any
restore of an un-hooked capture - the ffwd hook A/B on DS has to reach a battle
loaded fresh from the hooked disc (win the state's battle, walk into the next
encounter) before the gate hook is live, and a mid-episode capture for the
restore-safety half of the door must come from the hooked build itself.

## DuckStation ffwd L2 key and save-slot hotkeys (2026-12-18; trigger simplified to L2 alone 2026-12-20)
L2 binds to keyboard "1" (`[InputProfile]` in settings.ini: `L2 = Keyboard/1`);
inject with `dsinput._send(vk, True/False)` posts (press/hold are single-key).
Save-state hotkeys: F1 load, F2 save,
F3/F4 slot select - F2 writes the *selected* slot, so pick slot 2 before any
dsepisode/dsrestore run (the user's playtest save lives in slot 1) and verify by
savestates-dir mtimes.

## DuckStation: winning a state-resumed battle freezes the post-battle screens (2026-12-18)
Two independent DS sessions that loaded the limit-available state and then won that battle
ended in a dead post-battle flow: one session's field read a 0x0 pad word with the loop still
presenting at 29.9 fps (START dead, walk dead), the other sat on the "Gained Gil" victory
screen ignoring every injected tap for minutes. A cold-booted battle's post-battle flow is
not implicated; treat any QA that must continue past a state-resumed battle's victory as
broken on DS and reach the next battle by another route (session 13: the saved zones are
encounter-less anyway). Related but unproven as causal: a DS session whose first pad tap
lands ~10 s after launch read a dead pad for its whole life, and a cold run whose first START
tap landed ~6 s in never reached the title menu at all ("title menu never came up; abort");
a 60 s settle before the first tap showed a live pad word in field and battle.

The runtime IVT is not readable through the main-RAM probe API: `tools/qa/probe_ivt.lua` (f300,
cold boot) reads the vector slots as non-address words (`0x800000B0` -> `3C080000`, `0x80000100`
-> `A000E004` - instruction-looking values, not kseg0 handlers), so the VBlank-handler door for
the post-set-phase hook cannot be opened by dumping vectors through `getMemPtr`. If that door is
ever revisited, get the handler address another way (trace, or the kernel's own table in EXE
data) - not this probe.

## DuckStation MCP control plane (2026-12-18)
The QA fork's MCP server (Streamable HTTP, 127.0.0.1:2346) is the reliable control plane: every
press_button / set_speed / read_memory / take_screenshot call landed across four cold driver runs
the same day, where PostMessageW injection goes dead per session. Transport traps, all measured:
`initialize` hands the session id in the MCP-Session-Id response header and every later call must
carry it; sessions expire between runs (re-initialize per run); `take_screenshot` rejects relative
paths with a non-JSON error body - resolve screenshot paths client-side. Game gates the server
does not solve for you: the boot logo's white glyphs score inside the title-menu hand bands (a
hand-only gate false-positives at ~10 s; discriminate with the sword-blade band,
`dsscreen.menu_sword`), the title menu ignores input while fading in (the first tap lands on
nothing - re-read the hand and re-tap), and a stray Continue confirm lands on the save-select
screen (scene 'slot'; Start backs out). With `set_speed` 4/6 the cold sequence is menu 12.4 s +
confirm 15.3 s + route-cycle battle ~87 s = 150 s total (`tools/qa/dsmcp.py`); the ~15-minute
boot-to-battle figure is the speed-1 shape.

## PCSX-Redux probes and MIPS cave traps (2026-12-19)
Probe `L.log(...)` output lands in `<out>/log.txt`, not the emulator stdout log - grep the run
dir, never the `.log` you redirected. Lua globals reach probes via `--var NAME=VALUE`; the host
environment is invisible to them. PCSX-Redux's Lua is 5.1: no `//` integer division (use
`math.floor`). MIPS I load delay slot bites cave code and its models alike: the instruction after a
load reads the OLD register, so a delay-slot `addiu` on a just-loaded scratch sees whatever the
load's producer left in it - the ffwd guard's `lui` base 0x80090000, minus 2 = the 0x8008FFFE
Session 20/21 misread as a VBlank handler clobber; any interpreter
model must apply a pending load at the next instruction's execution. FFWD lesson: amplifying the
cutscene clock (`0x80051568`) by any step >= 2 hangs episode termination - the cinematic consumes
the clock with unit-step assumptions - through both in-patch stores and lua pokes; do not rebuild
an AMPLIFY>1 shape (findings Session 24). SUPERSEDED same day by Session 25: that matrix read
`0x80095DD4`, a word that never resets; the episode end is the command-menu word `0x800F3896`
(FFFF window). With it, +4/+2 amplification ends the episode at 358/408 frames vs 466 control -
amp works, partially. Detect episode end only on the menu word (`tools/qa/probe_epend.lua`).

## DuckStation install traps (2026-12-19)
The official build's auto-updater overwrites the project-local install in place: a user click on
its popup replaced `tools/duckstation/` mid-session. The QA fork (MCP server) is canonical at
`tools/duckstation-mcp/`; `dslaunch.py` boots that tree only, and `[Logging] AutoUpdaterDialog =
false` in the shared `settings.ini` keeps the popup away. A port-only readiness probe is
satisfiable by a STALE instance holding the GDB port: the 2026-12-18 "cold" smoke actually drove
a days-old fork process. Readiness now = the spawned pid owning the port's LISTENING row
(`dslaunch.port_owner`); a held port fails loudly instead. Windows shell: `ls`/glob patterns with
`[Disc 1]` brackets fail ("invalid filename") - use `find -name "*Disc 1*.cue"`.

## FF7 run non-determinism and video ingestion (2026-12-19)

- Encounter and episode frame offsets shift per run, from the same state file and route (the Junon
  four-circle route produced no encounter at all inside 7000 frames in one run and a full episode
  in another). Derive measurement windows per-run from probe words; run A/B arms back to back in
  one session; never trust a fixed frame offset across runs.
- Probe logs print the frame counter in decimal and every word in hex: a census script that
  hex-parses the frame field yields silently absurd windows (this session's first pass spanned
  "17373-18027" as 270 frames). Sanity-check any span against a window you already know.
- This host has no ffmpeg/ffprobe: `read` on a video file is blocked. Assemble mp4 with
  `cv2.VideoWriter` (fourcc `mp4v`) for artifacts; for model viewing build a contact-sheet grid
  (cv2/PIL) and read that image instead.

## DuckStation MCP pad and memory traps (2026-12-19)

- The fork's `press_button` starts a hold lasting `duration_frames`; `release_button` truncates
  it the moment it arrives. Releasing immediately after the press cuts the tap to ~1 frame and
  the game drops it silently (measured 2026-12-19: 6-frame field taps void with an immediate
  release, land with the release held back); never releasing latches the pad. `dsmcp.press`
  waits the hold out, then releases; any new driver code must too.
- Concurrent MCP requests jam the server: a second client reading while a walk loop taps returned
  HTTP 400 and killed the loop mid-run. One client, sequential calls, per DS lifetime.
- `export_memory_card_save` rejects relative `output_path` ("must be absolute").
- The exported memcard file is a 128-byte prefix + 512-byte PSX header + the slot table (base 640
  in `work/qa_sum/save01.bin`); `tools/ff7save.py` scans every offset and validates the slot
  (character levels in range, preview gil == party gil) instead of assuming a base.
- RAM pad-word observability is dead on a live scene: holding each button and diffing the
  0x80062C00-0x80062D00 window (`tools/qa/padmap.py`) shows the SAME animation-counter diff for
  every button and nothing for others - scene motion swamps the decoded word. Verify injection
  emulator-side (`get_controller_state` during a hold), never from game RAM.
- A stray Start press leaves the FIELD menu open; every later direction tap then moves the menu
  cursor instead of walking, so a "walk for encounters" loop burns 190 taps indoors and in the
  menu with zero encounters and the mode word pinned. The 2026-12-19 save point is inside the
  Icicle Lodge: indoor maps never roll encounters at all - exit the building first. Assert the
  scene (screenshot) before and after any input recipe, not just the word you expect to change.
- Tap-length folklore (face buttons need ~60 frames, directions survive 6) was the truncation
  artifact above: with the release held back for the duration, 6-frame taps move the field
  walker (pixel diff 7496 vs 1716 idle drift) and the menu takes them. Measure tap lengths with
  release-after-duration, never release-immediately.
- NEVER `taskkill /IM duckstation-qt-x64-ReleaseLTCG.exe` (or any image-name kill) during QA:
  it kills the user's own playtest instance too (same exe, same settings.ini/GDB port), and
  the user has flagged this repeatedly (2026-12-21). `dslaunch.kill_stale()` reaps only PIDs
  recorded by `_record_pid()` (verified via tasklist image match), and `launch()` refuses
  before spawning if the GDB port is held by an unrecorded PID. Probes must not shell out
  to taskkill themselves; use `dslaunch.launch()` and let its atexit handler reap its own
  instance. If a probe leaves a zombie, kill it by the PID in `work/qa/ds_pids.json` only.
