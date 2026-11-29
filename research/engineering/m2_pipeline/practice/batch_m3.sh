#!/bin/bash
# usage: batch_m3.sh REPO_ENGINEERING_DIR OUT_DIR first last   (task numbers 1-based in E1..E5 x s1..3 x i3,i8 order)
# visible parts only; never read *.hidden
set -o pipefail
R=$1; B=$2; first=$3; last=$4; S=$(cd "$(dirname "$0")" && pwd)
mkdir -p $B; n=0
for c in E1 E2 E3 E4 E5; do for st in 1 2 3; do for i in 3 8; do
  n=$((n+1)); [ $n -lt $first ] && continue; [ $n -gt $last ] && continue
  id=$c-s$st-i$i; d=$B/$id
  [ -f $d/done ] && continue
  rm -rf $d $d.hidden $d.if
  python3 -B $R/m3_generator/generate.py --condition $c --stage $st --index $i --seed 5 --part D --out $d --with-labels >/dev/null 2>$d.generr || { echo "$id generr"; continue; }
  python3 -B $S/m3_to_iface.py $d $d.if >/dev/null || { echo "$id converr"; continue; }
  python3 -B $R/m1_pipeline/m1.py --interface $d.if/interface.json --out $d.if/m1 --arm R-label >/dev/null 2>&1 || { echo "$id m1err"; continue; }
  python3 -B $R/m2_pipeline/m2.py --interface $d.if/interface.json --m1-report $d.if/m1/report.json --out $d.if/m2 --arm R-label --seed 0 --workers 4 >/dev/null 2>&1 || { echo "$id m2err"; continue; }
  python3 -B $S/score_visible.py $d $d.if >/dev/null && touch $d/done
done; done; done
echo finished
