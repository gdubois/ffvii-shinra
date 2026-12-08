#!/bin/bash
# SUPERSEDED - do not run against the current tree: it folds changed FIELD .DATs into
# work/color_dats, the v1.3.1 baseline docs/status.md declares reference-only, and running
# it corrupts that baseline. The current wording build is tools/build_setB_colorfix.sh.
# Kept as the record of the v1.3.x wording pass (docs/history.md).
# Field wording pass, one disc: The Reunion 0.7.5 field text plus the drafted shorter wording for the
# rows that did not fit (docs/draft-brief.md), with field windows allowed to grow 32 px.
#   usage: bash tools/field_wording.sh DISC [DRAFT.tsv ...]      DISC = 1|2|3
#   work/draft/wide_all.tsv     refusals, one row per string (queued by tools/r07_field.py --audit)
#   work/draft/out_wide_*.tsv   drafted replacement wording, one file per 200-row chunk
#   work/overrides_dN.tsv       the merged table tools/r07_field.py reads; extra DRAFT.tsv args
#                               re-merge it against that disc's report, running without args keeps it
# The changed FIELD .DATs are folded into work/color_dats/dN, which tools/sac_atb.py collects into the
# release images. The last steps also pack a quick bootable QA disc (work/r07f_qa) without a full
# release rebuild.
# SAC carries the same field wording on all three discs (its per-disc FIELD .DATs differ only in the
# non-text parts), so the disc-1 drafted table applies verbatim to discs 2 and 3.
set -e
export PYTHONPATH=psxkit
cd /mnt/d/ai_workbench/translate/ffvii-shinra
d=$1; shift
NAME="Final Fantasy 7 (Shinra Archaeology Cut v1.0.5 + CTB Wait fix + Chicago font + R06g text colors + R07 kernel wording + damage cap 32000)"
export REL="archeology_ctb_chicago_color_r07/$NAME[Disc $d].bin"
export DST="work/rel_field_d$d" TREE="work/field_tree_d$d" CHANGED="work/field_changed_d$d"

echo "== pristine FIELD members out of the shipped disc"
rm -rf "$DST"; mkdir -p "$DST"
PYTHONPATH=psxkit python3 -X utf8 - <<'EOF'
import os
from psxkit import iso
rel = os.environ["REL"]
dst = os.environ["DST"]
for path, lba, size, *_ in iso.listing(rel):
    clean = path.strip("\\").replace("\\", os.sep)
    if not clean.upper().startswith("FIELD" + os.sep) or not clean.upper().endswith(".DAT"):
        continue
    out = os.path.join(dst, clean)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(rel, "rb") as f:
        data = iso.read_file(f, lba, size)
    with open(out, "wb") as g:
        g.write(data)
print(sum(len(x) for x in os.listdir(os.path.join(dst, "FIELD"))), "bytes listed")
EOF

if [ $# -gt 0 ]; then
  echo "== merge drafted wording into one overrides table"
  python3 -X utf8 tools/merge_drafts.py "work/r07f_d${d}w_report.tsv" "work/overrides_d$d.tsv" "$@"
fi

echo "== wording pass with a 32 px window budget"
rm -rf "work/field_dumps_d$d"; cp -a "work/color_dumps_d$d" "work/field_dumps_d$d"
python3 -X utf8 tools/r07_field.py R07_5_pc_patch/BASE/New_Translation/text "work/field_dumps_d$d" \
  --report "work/r07f_d${d}w_report.tsv" --write --windows "work/rel_field_d$d/FIELD" --widen 32 \
  --overrides "work/overrides_d$d.tsv"
python3 -X utf8 tools/r07_field.py --audit "work/field_dumps_d$d" | tail -1

echo "== encode"
rm -rf "$TREE"; cp -al "work/color_tree_d$d" "$TREE"
rm -rf "$TREE/FIELD"
# trans rewrites FIELD members in place, so they must not share an inode with the base tree
cp -a "work/rel_field_d$d/FIELD" "$TREE/FIELD"
find "$TREE" -name "*.orig" -delete
python3 tools/ff7tools/trans "work/field_dumps_d$d" "$TREE" > "work/trans_field_d$d.log" 2>&1
grep -ci "too wide" "work/trans_field_d$d.log" || true

echo "== collect members that differ from the shipped disc"
rm -rf "$CHANGED"; mkdir -p "$CHANGED"
PYTHONPATH=psxkit python3 -X utf8 - <<'EOF'
import os, shutil
from psxkit import iso
rel, tree_dir, out_dir = os.environ["REL"], os.environ["TREE"], os.environ["CHANGED"]
n = 0
with open(rel, "rb") as f:
    for path, lba, size, *_ in iso.listing(rel):
        clean = path.strip("\\").replace("\\", os.sep)
        if not clean.upper().startswith("FIELD" + os.sep) or not clean.upper().endswith(".DAT"):
            continue
        tree = os.path.join(tree_dir, clean)
        if not os.path.exists(tree) or iso.read_file(f, lba, size) == open(tree, "rb").read():
            continue
        dst = os.path.join(out_dir, clean)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(tree, dst)
        n += 1
print("FIELD members changed vs shipped:", n)
EOF
cp "$TREE/layout.json" "$CHANGED/layout.json"

echo "== fold into the release .DAT collection"
find "$CHANGED/FIELD" -name "*.DAT" -exec cp -t "work/color_dats/d$d/" {} +

echo "== quick QA disc (the release build is tools/sac_atb.py)"
mkdir -p work/r07f_qa
PYTHONPATH=psxkit python3 -m psxkit pack "$REL" "$CHANGED" "work/r07f_qa/r07f2_d$d.bin"
tools/fixedc "work/r07f_qa/r07f2_d$d.bin" | tail -1
sed "s|FILE \"[^\"]*\"|FILE \"r07f2_d$d.bin\"|" "archeology_ctb_chicago_color_r07/$NAME[Disc $d].cue" \
  > "work/r07f_qa/r07f2_d$d.cue"
echo "== done"
