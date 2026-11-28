# Drafting shorter field wording (one queue chunk per worker)

Context: `tools/r07_field.py` puts The Reunion 0.7.5 field wording into the PS1 dumps. A string is
refused (`!WIDE`) when the Reunion wording needs more width or more drawn lines than the box the
PS1 script gives that string. Those refusals sit in `work/draft/wide_all.tsv`, split into 200-row
chunks `work/draft/wide_aa` … `wide_al`. A worker writes shorter English for its chunk; the build
then uses it as an override instead of the corpus block, subject to the same gates.

Chunk row format (TSV, tab-separated, no header): `map`, `string id`, **disc wording** (what the
disc shows today), **rejected Reunion wording** (the wording we want), status (`!WIDE`).

## Output

`work/draft/out_wide_<chunk>.tsv`, one row per chunk row, same order: `map<TAB>id<TAB>wording`.
Newlines are the two-character escape `\n`. No header, no comment lines, exactly as many rows as
the chunk has, no trailing tab. Write it with your file-edit tool, never with `sed`/a Python
`.replace()` - those mangle `\n` and quotes.

## Writing the wording

Take the rejected wording (column 4) and say the same thing in less space. Rules:

- Keep every code/macro that column 4 uses (`{CLOUD}`, `{AERITH}`, `{YELLOW}`, `{WHITE}`, `{NEW}`,
  `{CHOICE}`, `{ITEM …}`, button glyphs `①△☐✕`) and keep the **same number of `{CHOICE}`**.
- The party-name code on the first drawn line must stay on the first drawn line, unchanged.
- Names per `docs/names.md`: Cloud, Barret, Aerith, Red XIII, Cait Sith, Reno, Rude, Reeve,
  Ex-SOLDIER. Never write `Leno`, `Aeris`, `Barrett` or `Ex-Soldier` - the gate vetoes them.
- Never write PC-only words (`ESC CTRL SHIFT ALT MOUSE CLICK KEYBOARD SPACEBAR WASD F1`-`F12`)
  or PC macros `{AERIS}` `{C}` `{T}` `{S}` `{X}`; the PS1 forms are `{AERITH}` and `①△☐✕`.
- Punctuation like the rest of the disc: curly quotes `“ ”`, apostrophe `’`, ellipsis `…`.
- Shorten by rephrasing into fewer, plainer sentences. No telegraphic fragments, no abbreviations,
  no dropped character or joke. Only cut content if a shorter phrasing is impossible.
- Line breaks: put a `\n` where the sentence naturally breaks; the box wraps on its own, so prefer
  one sentence per line and let the engine wrap.

Copy columns 1-2 (`map`, `id`) from the chunk row verbatim - the gate matches on them, and a typo
makes the real row go undrafted. End the file with a newline, or `wc -l` counts one short.

## Gate (must pass for every row)

```
cd /mnt/d/ai_workbench/translate/ffvii-shinra
PYTHONPATH=psxkit python3 -X utf8 tools/fitcheck.py work/draft/wide_<chunk> work/draft/out_wide_<chunk>.tsv
```

Exit 0 means the build will take every row. It measures the drafted row against the disc's own
wording in `work/color_dumps_d1` with the disc's own glyph metrics, the same oracle `trans` uses.
Per-row reasons:

- `WIDE +Npx`: still `N` px too wide (a box may grow at most 32 px over what it draws today).
- Hard ceiling: no drawn line over 296 px, whatever the box says - `trans` rejects that as too wide
  for the screen, and a box already wider than that still has to come down under it.
- `WIDE … +N lines`: needs `N` more drawn lines than the box holds. No widening fixes that: fewer
  sentences, or fold two lines into one.
- `SPEAKER`, `CHOICES`, `RESIDUE Leno`, `ENCODE Unknown command 'X'`: you broke a rule above.
- `SAME`: you echoed the disc wording, so nothing would change - only leave a row like that when
  the string genuinely cannot be said shorter.
- A page break (`{NEW}`) restarts the drawn-line counter: the line budget is the tallest *page*,
  not the whole string. A row can pass on width and still fail `+N lines`.

Iterate until exit 0. Do not run `trans`, `pack`, `untrans`, any build, tests, pytest, git or an
emulator; do not edit any file except your own `out_wide_<chunk>.tsv`; do not write helper scripts.
