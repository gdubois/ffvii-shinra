# Official FFVII name spellings (this build's authority)

Rule: the **official English names of the PS1-era release** are canonical, because every dump this
build ships (field, battle, world, scene, kernel, menu) already uses them and the engine's own name
table prints them. Anything else is a leftover and gets folded or vetoed.

| canonical | also seen in sources | in this project |
|---|---|---|
| Cloud, Barret, Tifa, Aeris, Red XIII, Cait Sith, Yuffie, Vincent, Cid | Barrett / Aerith in the Remake-era Compilation | keep PS1 spelling (the disc's name table prints `Aeris`, `Barret`) |
| Reno | **Leno** (The Reunion 0.7.5 field text), Reno (PS1, all dumps) | fold Leno -> Reno |
| Rude | Roadhouse/Rude variants | Rude |
| Reeve | Reeve | Reeve |
| Palmer, Biggs, Wedge, Jessie, Elder | PS1 names | as on disc |
| Tseng, Hojo, Lucrecia, Elena, Rufus, Heidegger | - | as on disc |
| Ex-SOLDIER (battle name plate) | Ex-Soldier (Reunion) | keep the disc's `Ex-SOLDIER` |

Sources: Wikipedia *Characters of the Final Fantasy VII series* and the Final Fantasy wiki list the
modern official spelling as *Aerith Gainsborough*, noting *Aeris* as the original English release
spelling; the same pages give *Barrett* for the Remake-era and *Barret* for the original. Since this
is an original-English-script PS1 base, the PS1 spellings win.

Enforcement: `tools/r07_field.py` `FOLD` carries the text substitutions (add `"Leno": "Reno"`), and
`RESIDUE` carries the names that must never reach a disc (`Ex-Soldier`, `Barrett`, `Leno`, …) so any
miss is vetoed to the disc's own line and reported in `--report` / `--audit`.
