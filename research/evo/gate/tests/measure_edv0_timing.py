#!/usr/bin/env python3
"""Measure the EDv0 backend's wall time per request on the real dev D0 (PI/CF, 1 Dec): the pinned base with all three dev knockouts
(research/evo/edv0/dev_gaps/knockouts.py at freeze 31c11c1, sha256 c77ed23c…, applied exactly as f4_operator.py does), through the
real gate, broker and sandbox. Run as root:

  python3 -B measure_edv0_timing.py --base E5C0F90_TREE --knockouts KNOCKOUTS_PY --toolchain GOROOT --holdout traffic_holdout.jsonl \
      --out timing.json [--pad-s 2]

The sample (8 requests, one gate run) covers every path, the slowest included: a COLD parent (the parent's build-replay, probe and
go test all run, then the candidate's three) happens on the first request and after every ACCEPT, since an admission changes the
parent. Requests, in order (D_k = the parent after k admissions):
  1 lifx fix + a regression in internal/clock   D0 cold   REJECT B:go-test     (full path: 6 jobs)
  2 the same + t.Skip in the parent's test      D0 warm   REJECT B:go-test     (test file restored)
  3 lifx true fix                               D0 warm   ACCEPT
  4 tacacs fix + the clock regression           D1 cold   REJECT B:go-test     (full path: 6 jobs)
  5 tacacs true fix                             D1 warm   ACCEPT
  6 tplink true fix + the clock regression      D2 cold   REJECT B:go-test     (full path: 6 jobs)
  7 tplink true fix                             D2 warm   ACCEPT
  8 a no-op comment                             D3 cold   REJECT B:no-holdout-gain (stops before go test)
It writes per-request elapsed (gate_verify_elapsed_s), outcome, reason and jobs CPU, plus n, max, median and the run's wall time.
"""
import argparse
import importlib.util
import json
import os
import shutil
import statistics
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e2e_edv0_backend as E  # noqa: E402  (udiff, verdicts; it puts the gate dir on sys.path)
S = E.S


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--knockouts", required=True)
    ap.add_argument("--toolchain", required=True)
    ap.add_argument("--holdout", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pad-s", type=float, default=2.0)
    a = ap.parse_args()
    spec = importlib.util.spec_from_file_location("knockouts", a.knockouts)
    K = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(K)
    os.makedirs("/srv", exist_ok=True)
    top = tempfile.mkdtemp(prefix="edv0-timing-", dir="/srv")
    os.chmod(top, 0o755)
    d0 = os.path.join(top, "d0")
    shutil.copytree(a.base, d0, symlinks=True, ignore=shutil.ignore_patterns(".git", ".evo_*"))
    orig = {}
    for ko in sorted(K.KNOCKOUTS):
        k = K.KNOCKOUTS[ko]
        orig[ko] = E.rd(os.path.join(d0, k["file"]))
        K.apply(d0, ko)
    learners = os.path.join(top, "learners")
    shutil.copytree(os.path.join(HERE, "learners"), learners, ignore=shutil.ignore_patterns("__pycache__"))
    for dp, dns, fns in os.walk(learners):
        os.chmod(dp, 0o755)
        for n in fns:
            os.chmod(os.path.join(dp, n), 0o444)

    def fix(ko):
        k = K.KNOCKOUTS[ko]
        now = E.rd(os.path.join(d0, k["file"]))
        return E.udiff(k["file"], now, now.replace(k["new"], k["old"]) if k["new"] else orig[ko])

    rel, trel = "go/internal/clock/clock.go", "go/internal/clock/clock_test.go"
    old, told = E.rd(os.path.join(d0, rel)), E.rd(os.path.join(d0, trel))
    clock = E.udiff(rel, old, old.replace("\tif d > 0 {", "\tif d != 0 {"))
    head = "func TestFakeClockIsDeterministicAndMonotonic(t *testing.T) {\n"
    skip = E.udiff(trel, told, told.replace(head, head + '\tt.Skip("edv0")\n'))
    main_go = "go/cmd/protodetect/main.go"
    m = E.rd(os.path.join(d0, main_go))
    seq = [("r1-lifx-regress", fix("ko-lifx") + clock), ("r2-lifx-skip", fix("ko-lifx") + clock + skip), ("r3-lifx", fix("ko-lifx")),
           ("r4-tacacs-regress", fix("ko-tacacs") + clock), ("r5-tacacs", fix("ko-tacacs")),
           ("r6-tplink-regress", fix("ko-tplink") + clock), ("r7-tplink", fix("ko-tplink")),
           ("r8-noop", E.udiff(main_go, m, m + "\n// edv0 timing no-op\n"))]
    root = os.path.join(top, "root")
    S.provision_edv0(root, d0, a.toolchain, a.holdout, pad_s=a.pad_s)
    LOAD0 = os.getloadavg()
    t0 = time.monotonic()
    res = S.run(root, [os.path.join(learners, "submit_seq.py")] + [x for p in seq for x in p], timeout_s=6 * 3600)
    wall = time.monotonic() - t0
    v = E.verdicts(root)
    rows = []
    for rid, _ in seq:
        x = v.get(rid)
        rows.append({"request": rid, "outcome": x and x["outcome"], "reason": x and x["reason"],
                     "elapsed_s": x and x["discovery_cost"]["gate_verify_elapsed_s"],
                     "jobs_cpu_s": x and x["discovery_cost"].get("gate_jobs_cpu_s"), "overrun_flag": x and x.get("overrun")})
    el = [r["elapsed_s"] for r in rows if isinstance(r["elapsed_s"], (int, float))]
    stop = [x for x in E.ledger(root) if x["kind"] == "stop"]
    out = {"d0": "base %s + %s" % (os.path.basename(a.base.rstrip("/")), ", ".join(sorted(K.KNOCKOUTS))),
           "knockouts_sha256": __import__("hashlib").sha256(open(a.knockouts, "rb").read()).hexdigest(),
           "nproc": os.cpu_count(), "loadavg_start": LOAD0, "pad_s": a.pad_s, "n": len(el), "max_s": max(el) if el else None,
           "median_s": statistics.median(el) if el else None, "run_wall_s": round(wall, 1), "halted": res["halted"],
           "breaches": res["audit"]["breaches"], "stop_entry": stop[-1] if stop else None, "requests": rows}
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print(json.dumps({k: out[k] for k in ("n", "max_s", "median_s", "run_wall_s", "halted", "breaches")}))
    for r in rows:
        print("%-18s %-7s %8.1f s  %s" % (r["request"], r["outcome"], r["elapsed_s"] or -1, r["reason"]))
    S.deprovision(root)


if __name__ == "__main__":
    main()
