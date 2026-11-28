#!/bin/bash
# Field wording pass, disc 1: The Reunion 0.7.5 field text plus the drafted shorter wording for the
# rows that did not fit (docs/draft-brief.md), with field windows allowed to grow 32 px.
#   work/draft/wide_all.tsv   refusals, one row per string (queued by tools/r07_field.py --audit)
#   work/draft/out_wide_*.tsv drafted replacement wording, one file per 200-row chunk
#   work/overrides_d1.tsv     the merged table tools/r07_field.py reads
# The changed FIELD .DATs are folded into work/color_dats/d1, which tools/sac_atb.py collects into
# the release images. The last steps also pack a quick bootable QA disc (work/r07f_qa) without a
# full release rebuild. Discs 2 and 3 keep SAC's field text until their own queue is audited and
# drafted; then the same steps run against their color dumps.
# Directory names ending in _d2 are steps of this script, not disc 2.
set -e
export PYTHONPATH=psxkit
cd /mnt/d/ai_workbench/translate/ffvii-shinra
export REL="archeology_ctb_chicago_color_r07/Final Fantasy 7 (Shinra Archaeology Cut v1.0.5 + CTB Wait Plus v1.01 + Chicago font + R06g text colors + R07 kernel wording + damage cap 32000)[Disc 1].bin"

echo "== pristine FIELD members out of the shipped disc"
rm -rf work/rel_field_d1; mkdir -p work/rel_field_d1
PYTHONPATH=psxkit python3 -X utf8 - <<'EOF'
import os
from psxkit import iso
rel = os.environ["REL"]
for path, lba, size, *_ in iso.listing(rel):
    clean = path.strip("\\").replace("\\", os.sep)
    if not clean.upper().startswith("FIELD" + os.sep) or not clean.upper().endswith(".DAT"):
        continue
    dst = os.path.join("work/rel_field_d1", clean)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(rel, "rb") as f:
        data = iso.read_file(f, lba, size)
    with open(dst, "wb") as g:
        g.write(data)
print(sum(len(x) for x in os.listdir("work/rel_field_d1/FIELD")), "bytes listed")
EOF

echo "== wording pass with a 32 px window budget"
echo "== merge drafted wording into one overrides table"
python3 -X utf8 tools/merge_drafts.py work/draft/wide_all.tsv work/overrides_d1.tsv \
  work/draft/out_wide_a?.tsv work/draft/out_wide_aa_fix.tsv work/draft/fixes.tsv
rm -rf work/field_dumps_d1; cp -a work/color_dumps_d1 work/field_dumps_d1
python3 -X utf8 tools/r07_field.py R07_5_pc_patch/BASE/New_Translation/text work/field_dumps_d1 \
  --report work/r07f_d1w_report.tsv --write --windows work/rel_field_d1/FIELD --widen 32 \
  --overrides work/overrides_d1.tsv
python3 -X utf8 tools/r07_field.py --audit work/field_dumps_d1 | tail -1

echo "== encode"
rm -rf work/field_tree_d2; cp -al work/r07w_tree_d1 work/field_tree_d2
rm -rf work/field_tree_d2/FIELD
# trans rewrites FIELD members in place, so they must not share an inode with the base tree
cp -a work/rel_field_d1/FIELD work/field_tree_d2/FIELD
find work/field_tree_d2 -name "*.orig" -delete
python3 tools/ff7tools/trans work/field_dumps_d1 work/field_tree_d2 > work/trans_field_d2.log 2>&1
grep -ci "too wide" work/trans_field_d2.log || true

echo "== collect members that differ from the shipped disc"
rm -rf work/field_changed_d2; mkdir -p work/field_changed_d2
python3 -X utf8 - <<'EOF'
import os, shutil
from psxkit import iso
rel = os.environ["REL"]
n = 0
with open(rel, "rb") as f:
    for path, lba, size, *_ in iso.listing(rel):
        clean = path.strip("\\").replace("\\", os.sep)
        if not clean.upper().startswith("FIELD" + os.sep) or not clean.upper().endswith(".DAT"):
            continue
        tree = os.path.join("work/field_tree_d2", clean)
        if not os.path.exists(tree) or iso.read_file(f, lba, size) == open(tree, "rb").read():
            continue
        dst = os.path.join("work/field_changed_d2", clean)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(tree, dst)
        n += 1
print("FIELD members changed vs shipped:", n)
EOF
cp work/field_tree_d2/layout.json work/field_changed_d2/layout.json

echo "== fold into the release .DAT collection"
find work/field_changed_d2/FIELD -name "*.DAT" -exec cp -t work/color_dats/d1/ {} +

echo "== quick QA disc (the release build is tools/sac_atb.py)"
PYTHONPATH=psxkit python3 -m psxkit pack "$REL" work/field_changed_d2 work/r07f_qa/r07f2_d1.bin
tools/fixedc work/r07f_qa/r07f2_d1.bin | tail -1
cp "archeology_ctb_chicago_color_r07/Final Fantasy 7 (Shinra Archaeology Cut v1.0.5 + CTB Wait Plus v1.01 + Chicago font + R06g text colors + R07 kernel wording + damage cap 32000)[Disc 1].cue" work/r07f_qa/r07f2_d1.cue
python3 - <<'EOF'
import re
p = "work/r07f_qa/r07f2_d1.cue"
t = re.sub(r'FILE "[^"]*"', 'FILE "r07f2_d1.bin"', open(p, "rb").read().decode())
open(p, "wb").write(t.encode())
EOF
echo "== done"
