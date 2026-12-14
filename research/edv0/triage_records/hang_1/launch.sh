#!/bin/sh
# HANG-1 launcher: one cell at a time (K=0 regen, then 1..13), masked, rc per cell. Usage: launch.sh FIRST LAST [REASON]
S=/tmp/claude-0/-home-user/69e7c708-5f70-4dc0-8e62-a6247b9666e6/scratchpad
H=/mnt/project-files/edv0/triage_plan/hang_1
W=$S/hang1_work; O=$H/out; mkdir -p $W $O
HN=/mnt/project-files/edv0/triage_plan/step8/harness
NEED=$HN/inputs/dk5.jsonl:/home/user/wt_main/research/evo/edv0:/home/user/wt_main/research/edv0/tools:/home/user/protocol-detector:$S:/root/go/pkg/mod/golang.org:/usr/local/bin/python3:/mnt/project-files/edv0/dev_knockouts_5:/mnt/project-files/edv0/triage_plan/step10/r2/config.json:/mnt/project-files/edv0/build_sprint1/prB/ab_off_run.jsonl:/mnt/project-files/edv0/triage_plan/step10/g05_timeout_census/regen.py:$H
for K in $(seq $1 $2); do
  RC=$O/rc_$K.txt
  [ -n "$3" ] && echo "reason=$3" >> $O/reruns.txt && echo "rerun K=$K reason=$3 at $(date -u +%H:%M:%SZ)" >> $O/reruns.txt
  echo "free_gb=$(df -BG --output=avail / | tail -1 | tr -dc 0-9)" > $RC
  echo "start=$(date -u +%H:%M:%SZ) load=$(cut -d' ' -f1 /proc/loadavg)" >> $RC
  PYTHONHASHSEED=0 GOPROXY=off GOTOOLCHAIN=local MASK_NEED=$NEED timeout -k 30 3600 unshare -r -m /usr/local/bin/python3 -B $HN/mask_exec.py $HN/MASK_LIST.txt 7275647f7efda90dbb3035ef008b772ad14a891d68fc5d437320549310b93708 $O/mask_$K.json -- /usr/local/bin/python3 -B $H/hang_run.py /home/user/wt_main/research/evo/edv0 /home/user/wt_main/research/edv0/tools $W $O $K
  echo "rc=$? end=$(date -u +%H:%M:%SZ) load=$(cut -d' ' -f1 /proc/loadavg)" >> $RC
  echo "survivors=$(pgrep -fc 'hang_run.py')" >> $RC
done
