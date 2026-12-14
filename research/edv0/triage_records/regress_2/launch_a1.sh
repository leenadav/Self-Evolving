#!/bin/bash
# REGRESS-2 (a): set1 withheld dev loop, regenerated baseline on a070d02c (edv0 f10ae235), the harness loop_cmd (arm withheld), masked, no strace.
set -uo pipefail
H=/mnt/project-files/edv0/triage_plan/step8/harness
E=/home/user/regress2/src_old/research/evo/edv0
S=/home/user/regress2/scratch_a1
W=$S/h_set1_f10ae235_withheld
PY=$(command -v python3)
MASK_SHA=7275647f7efda90dbb3035ef008b772ad14a891d68fc5d437320549310b93708
rm -rf "$W" "${W}_dev"
export PYTHONHASHSEED=0 GOPROXY=off GOTOOLCHAIN=local
export MASK_NEED="$H/inputs/set1.jsonl:$H/inputs/set1_h.jsonl:$E:/home/user/protocol-detector:$S:$HOME/go/pkg/mod/golang.org:$PY"
cd "$E"
date -u +%FT%TZ > $S/started.txt
unshare -r -m "$PY" -B $H/mask_exec.py $H/MASK_LIST.txt $MASK_SHA ${W}_dev.mask.json -- \
  "$PY" -B $H/audit_wrap.py ${W}_dev.paths.jsonl $E/run/dev_run.py \
  --work ${W}_dev --traffic $H/inputs/set1.jsonl --holdout $H/inputs/set1_h.jsonl --labels withheld \
  --cand-cap 64 --expect-cand-cap 64 --need 99 --repo /home/user/protocol-detector --base e5c0f90 \
  > ${W}_dev.log 2>&1 && rc=0 || rc=$?
echo "rc=$rc" > $S/rc.txt
date -u +%FT%TZ > $S/ended.txt
