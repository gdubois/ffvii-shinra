#!/bin/bash
# Set B on the fixed colors: R07 wording folded onto work/colorfix_dumps_dN (the two-pass colored
# SAC text), encoded on work/colorfix_tree_dN, folded into a copy of the set-A .DAT pool, then the
# release image with the R07 kernel member. Same steps as tools/field_wording.sh, with the pool as
# the fold baseline instead of the shipped disc. Needs work/r07_ov (R07 kernel member) to exist.
set -e
export PYTHONPATH=psxkit
cd "$(dirname "$0")/.."

rm -rf work/colorfix_r07_dats
cp -a work/colorfix_dats work/colorfix_r07_dats

for d in 1 2 3; do
  echo "== disc $d: wording pass on the colored dumps"
  rm -rf "work/field_dumps_d$d"; cp -a "work/colorfix_dumps_d$d" "work/field_dumps_d$d"
  python3 -X utf8 tools/r07_field.py R07_5_pc_patch/BASE/New_Translation/text "work/field_dumps_d$d" \
    --report "work/r07f_d${d}w_report.tsv" --write --windows "work/colorfix_tree_d$d/FIELD" --widen 32 \
    --overrides "work/overrides_d$d.tsv"
  python3 -X utf8 tools/r07_field.py --audit "work/field_dumps_d$d" | tail -1

  echo "== disc $d: encode"
  rm -rf "work/field_tree_d$d"; cp -al "work/colorfix_tree_d$d" "work/field_tree_d$d"
  rm -rf "work/field_tree_d$d/FIELD"
  # trans rewrites FIELD members in place, so they must not share an inode with the base tree
  cp -a "work/colorfix_tree_d$d/FIELD" "work/field_tree_d$d/FIELD"
  find "work/field_tree_d$d" -name "*.orig" -delete
  python3 tools/ff7tools/trans "work/field_dumps_d$d" "work/field_tree_d$d" > "work/trans_field_d$d.log" 2>&1
  echo "too-wide warnings: $(grep -ci 'too wide' "work/trans_field_d$d.log" || true)"

  echo "== disc $d: fold DATs that differ from the set-A pool"
  python3 - "work/field_tree_d$d/FIELD" "work/colorfix_r07_dats/d$d" <<'EOF'
import os, shutil, sys
from pathlib import Path
tree, pool = sys.argv[1], sys.argv[2]
n = 0
for fn in sorted(os.listdir(tree)):
    if not fn.upper().endswith(".DAT"):
        continue
    p = os.path.join(pool, fn)
    if os.path.exists(p) and Path(p).read_bytes() == Path(tree, fn).read_bytes():
        continue
    shutil.copyfile(os.path.join(tree, fn), p)
    n += 1
print("folded", n, "DATs; pool now", len([f for f in os.listdir(pool) if f.upper().endswith(".DAT")]))
EOF
done

echo "== set B release build"
DMGCAP=32000 python3 -X utf8 tools/sac_atb.py --font --dat work/colorfix_r07_dats --members work/r07_ov \
  --ffwd-amp --ffwd-amp-menu --out archeology_ctb_chicago_color_r07
echo "== set B done"