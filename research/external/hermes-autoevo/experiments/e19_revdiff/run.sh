#!/usr/bin/env bash
# E19 driver. usage: run.sh SPLIT(dev|eval|natural|base2)   (scratch only; product repo read-only)
set -euo pipefail
S=~/.hermes/cache/scratch/e19; H=$(cd "$(dirname "$0")" && pwd)
export GOFLAGS=-mod=vendor GOTOOLCHAIN=local GOPROXY=off
GO=~/.local/go/bin/go; P=/home/hermes/projects/protocol-detector
mkdir -p $S/out
probe() { # worktree outfile
  cp $H/zz_revdiff_test.go $1/go/internal/engine/
  (cd $1/go && E19_CASES=$S/cases.json E19_OUT=$2 nice $GO test -count=1 -run TestE19RevDiff ./internal/engine/ >/dev/null 2>$2.err) \
    && echo ok || echo BUILD_OR_TEST_FAIL
}
case $1 in
dev|eval)
  F=$S/wt/go/internal/protocols/framed
  python3 $H/mutate.py list $F > $S/muts.json
  n=$(grep -c '"id"' $S/muts.json)
  for i in $(seq 0 $((n-1))); do
    python3 - "$S/muts.json" "$i" "$1" > $S/m.json <<'EOF' || continue
import json,sys
m=json.load(open(sys.argv[1]))[int(sys.argv[2])]
if m["split"]!=sys.argv[3]: sys.exit(1)
print(json.dumps(m))
EOF
    id=$(grep -o '"id": "[^"]*"' $S/m.json | cut -d'"' -f4)
    (cd $S/wt && git checkout -q -- go/internal/protocols/framed)
    python3 $H/mutate.py apply $F $S/m.json
    cp $S/m.json "$S/out/$id.mut.json"
    echo "$id $(probe $S/wt "$S/out/$id.txt")"
  done
  (cd $S/wt && git checkout -q -- go/internal/protocols/framed);;
base2) echo "base2 $(probe $S/wt $S/out/base2.txt)";;
natural)
  for r in 31318c3^1 31318c3 6c6d4dd^1 6c6d4dd; do
    w=$S/nat; git -C $P worktree add -q --detach $w $r
    echo "$r $(probe $w "$S/out/nat_${r/^/p}.txt")"
    git -C $P worktree remove --force $w
  done;;
esac
