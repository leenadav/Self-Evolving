#!/bin/sh
# Operator launcher for cycle 2 (arms 0, K and P). The falsifier runs it (D-059); the Engineer does not.
#   P0_REPORT=<path of the falsifier's P0 pass report> P0_REPORT_SHA256=<its sha256> sh launch_cycle2.sh CONFIG HARNESS_ROOT [--preflight-only]
# It refuses unless: it runs as root; no MISSING value is left in CONFIG; a P0 report hash is given (arms run only
# after P0 confirms the first-failure site: the report file must exist and hash to P0_REPORT_SHA256; a preflight-only
# dry run does not need one). Runs go in a fixed order,
# seed-major and the config's arms in config order (0, K, P0..P4) within a seed, one harness run each; nothing is chosen or skipped by the operator.
set -eu
CONFIG=$1
ROOT=$2
MODE=${3:-}
HERE=$(cd "$(dirname "$0")" && pwd)
HARNESS="$HERE/../arm_harness/arm_harness.py"
[ "$(id -u)" = 0 ] || { echo "REFUSED: run as root (the isolation claims hold only for a root-run harness)"; exit 3; }
if grep -q '"MISSING' "$CONFIG"; then
  echo "REFUSED: CONFIG still has MISSING values:"; grep -o '"MISSING[^"]*' "$CONFIG" | cut -c2-120; exit 3
fi
if [ "$MODE" != "--preflight-only" ]; then
  [ -n "${P0_REPORT:-}" ] && [ -f "$P0_REPORT" ] && [ -n "${P0_REPORT_SHA256:-}" ] || {
    echo "REFUSED: set P0_REPORT to the falsifier's P0 pass report file and P0_REPORT_SHA256 to its sha256; arms run only after P0"; exit 3; }
  GOT=$(sha256sum "$P0_REPORT" | cut -d' ' -f1)
  [ "$GOT" = "$P0_REPORT_SHA256" ] || { echo "REFUSED: P0 report hash $GOT != P0_REPORT_SHA256 $P0_REPORT_SHA256"; exit 3; }
fi
# Before any run, in both modes: every file in check_cmd_sha256 (the falsifier's gate) must match its hash, and the
# environment fingerprint (a disclosed substitute for an OCI digest) is re-computed by the hash-checked
# env_fingerprint.sh and must equal container_image_sha256.
python3 -I - "$CONFIG" <<'PY' || exit 3
import hashlib, json, os, subprocess, sys
c = json.load(open(sys.argv[1]))
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
if not c.get("check_cmd_sha256"):
    sys.exit("REFUSED: check_cmd_sha256 is empty; the gate must be pinned")
for p, want in sorted(c["check_cmd_sha256"].items()):
    if not os.path.isfile(p) or h(p) != want:
        sys.exit("REFUSED: gate file %s missing or its hash differs from check_cmd_sha256" % p)
    if p not in c["check_cmd"]:
        sys.exit("REFUSED: check_cmd does not run the pinned file %s" % p)
fp = c["environment_fingerprint"]
if not os.path.isfile(fp["script"]) or h(fp["script"]) != fp["script_sha256"]:
    sys.exit("REFUSED: env_fingerprint.sh missing or its hash differs")
env = dict(os.environ, **fp.get("env", {}))
got = subprocess.run(["bash", fp["script"]], env=env, stdout=subprocess.PIPE).stdout.decode().strip()
if got != c["container_image_sha256"]:
    sys.exit("REFUSED: environment fingerprint %s != container_image_sha256 %s" % (got, c["container_image_sha256"]))
print("gate pinned (%d file(s)); environment fingerprint %s matches" % (len(c["check_cmd_sha256"]), got))
PY
mkdir -p "$ROOT"; chmod 700 "$ROOT"
N=$(python3 -I -c 'import json,sys; print(len(json.load(open(sys.argv[1]))["seeds"]))' "$CONFIG")
ARMS=$(python3 -I -c 'import json,sys; print(" ".join(a["name"] for a in json.load(open(sys.argv[1]))["arms"]))' "$CONFIG")
[ "$MODE" = "--preflight-only" ] || [ "$N" -ge 10 ] || { echo "REFUSED: at least 10 seeds required, got $N"; exit 3; }
INDEX="$ROOT/cycle2_index.jsonl"
python3 -I -c 'import json,sys,time,hashlib
h=lambda p: hashlib.sha256(open(p,"rb").read()).hexdigest()
print(json.dumps({"kind":"launch","at":round(time.time(),3),"config_sha256":h(sys.argv[1]),"harness_sha256":h(sys.argv[2]),
 "p0_report_sha256":sys.argv[3],"mode":sys.argv[4] or "run"},sort_keys=True))' "$CONFIG" "$HARNESS" "${P0_REPORT_SHA256:-}" "$MODE" >> "$INDEX"
i=0
while [ "$i" -lt "$N" ]; do
  for ARM in $ARMS; do
    set +e
    OUT=$(python3 -B "$HARNESS" run --config "$CONFIG" --arm "$ARM" --seed-index "$i" --harness-root "$ROOT" $MODE 2>&1)
    RC=$?
    set -e
    printf '%s\n' "$OUT" | tail -3
    python3 -I -c 'import json,sys; print(json.dumps({"kind":"run","arm":sys.argv[1],"seed_index":int(sys.argv[2]),"rc":int(sys.argv[3]),
     "log":[l[5:] for l in sys.argv[4].splitlines() if l.startswith("log: ")][-1:]},sort_keys=True))' "$ARM" "$i" "$RC" "$OUT" >> "$INDEX"
  done
  i=$((i + 1))
done
echo "index: $INDEX"
