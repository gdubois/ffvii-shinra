# Official FFVII name spellings (this build's authority)

Rule (user ruling 2026-11-28): the **official English names as documented today** are canonical,
everywhere - text and the engine's own name tables. This disc already uses them: `kernel/init_name.txt`
and `menu/default_name.txt` print `Cloud, Barret, Tifa, Aerith, Red XIII, Yuffie, Cait Sith, Vincent,
Cid`, and the battle name plate is `Ex-SOLDIER`. So the ruling costs no disc-side name edits; it only
stops this build from rewriting them. (An earlier ruling said "PS1-era spellings win" and folded
`Aerith`->`Aeris`; that was based on the disc printing `Aeris`, which it does not - reverted.)

| canonical | also seen in the corpus | in this project |
|---|---|---|
| Cloud, Barret, Tifa, **Aerith**, Red XIII, Cait Sith, Yuffie, Vincent, Cid, Zack, Sephiroth, Jenova | `Aeris` (original English PS1 script), `{AERIS}` macro (PC encoder name) | `Aerith`; the macro folds to `{AERITH}`, and the literal `Aeris` is vetoed |
| Barret | `Barrett` (Remake-era) | veto `Barrett` (the gun names `Silver Barrette` are unaffected: word boundary) |
| Reno | **Leno** (The Reunion 0.7.5 field text) | fold Leno -> Reno |
| Rude, Reeve, Elena, Tseng, Hojo, Lucrecia, Rufus, Heidegger, Palmer, Biggs, Wedge, Jessie, Elder Hargo, Don Corneo, Marlene, Johnny, Shalua | - | as on disc (verified against the dumps) |
| Ex-SOLDIER (battle name plate) | Ex-Soldier (Reunion) | fold `Ex-Soldier` -> `Ex-SOLDIER` |
| Midgar's areas: `Sector 1/5/6/7/8`, the key item `Sector 5 Gate Key` | **District N** (Reunion) | fold `District` -> `Sector` (58 `Sector N` hits in the dumps, 0 `District`; `kernel/key_item.txt` and the signposts say Sector) |

Sources: Wikipedia, *Characters of the Final Fantasy VII series*
<https://en.wikipedia.org/wiki/Characters_of_the_Final_Fantasy_VII_series> (local copy
`work/wiki_ff7_chars.wikitext`): section headings give Cloud Strife, Barret Wallace, Tifa Lockhart,
Aerith Gainsborough, Red XIII, Yuffie Kisaragi, Cait Sith, Vincent Valentine, Cid Highwind, Zack Fair,
Reno and Rude, Elena, Tseng, Sephiroth, Jenova, Rufus Shinra, Professor Hojo, AVALANCHE, Reeve Tuesti,
Marlene, Lucrecia Crescent. Cross-checked against this disc: every one of those spellings is already
in the dumps; the corpus-side variants are `Aeris`, `Barrett`, `Leno`, `Ex-Soldier`, `District N`.

Enforcement: `tools/r07_field.py` `FOLD` carries the substitutions (`{AERIS}`->`{AERITH}`,
`Leno`->`Reno`, `Ex-Soldier`->`Ex-SOLDIER`, `District`->`Sector`); `RESIDUE` carries the spellings
that must never reach a
disc (`Aeris`, `Barrett`, `Leno`, PC keys/touchpad), so a miss is vetoed to the disc's own line and
reported in `--report` / `--audit`.
