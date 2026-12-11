#!/usr/bin/env python3
"""Probe-replay determinism check (report-only, dev, opt-in; imported by no loop, harness or adapter code).
Question: does replaying the same input through the same probe build give the same status and the same printed guard values
every time, with and without GODEBUG=asyncpreemptoff=1? Fixed before running: subset = every 8th dev input by sorted id; 3 replays
per condition (default, asyncpreemptoff=1); a replay is identical to another when each input's status and each guard's sorted value list match.
usage: probe_determinism.py EDV0 OUTDIR   (DK5 D0 tree, R2 guard set; counts only in summary.json)
compare() is pure and unit-tested (tests/test_probe_determinism.py); the Go build and replays run only from the command line."""
import json
import os
import sys


def compare(runs):
    """runs: list of {input_id: (status, {probe: sorted values})}. Returns {"inputs": n, "differing": number of inputs whose
    (status, values) is not the same in every run}. An input missing from a run counts as differing."""
    ids = sorted(set().union(*[set(r) for r in runs])) if runs else []
    bad = sum(1 for i in ids if len({json.dumps(r.get(i), sort_keys=True) for r in runs}) > 1)
    return {"inputs": len(ids), "differing": bad}


def summarise(per_cond):
    """per_cond: {condition: [run, ...]}. Within each condition and across all runs (values and statuses)."""
    out = {c: compare(rs) for c, rs in per_cond.items()}
    out["across_all"] = compare([r for rs in per_cond.values() for r in rs])
    return out


def main(edv0, outd):
    sys.path.insert(0, edv0)
    os.chdir(edv0)
    import difflib
    import subprocess
    import time
    R2 = "/mnt/project-files/edv0/triage_plan/step10/r2"
    from adapter.protocol import adapter as A, clone as CL   # noqa
    from run import threshold as TS   # noqa
    os.makedirs(outd, exist_ok=True)
    led = lambda **k: open(os.path.join(outd, "ledger.jsonl"), "a").write(json.dumps(dict(k, t=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))) + "\n")   # noqa
    cfg = [s for s in json.load(open(R2 + "/config.json"))["sets"] if s["name"] == "dk5"][0]
    prev = json.load(open(R2 + "/dk5.json"))
    w = os.path.join(outd, "work"); clone = os.path.join(w, "clone")
    CL.materialize(clone, cfg["repo"], cfg["base"])
    for pf in cfg["patches"]:
        assert subprocess.run(["patch", "-p1", "--forward", "--batch", "-s", "-d", clone, "-i", pf], capture_output=True).returncode == 0, pf
    ad = A.ProtocolAdapter(clone, os.path.join(w, "adapter"), [cfg["traffic"]], m1_arm="R-label")
    assert ad.tree_id().startswith(cfg["tree"])
    files = {p: ad.file_text(p) for p in sorted({g["path"] for g in prev["guards"]})}
    want = {(g["path"], g["line"], g["term"]) for g in prev["guards"]}
    gs = []
    for pth in sorted(files):
        ls = files[pth].split("\n")
        gs += [x for x in TS.guards(pth, ls, range(1, len(ls) + 1)) if (x["path"], x["line"], x["term"]) in want]
    new = TS.probe_edits(files, gs)
    uni = lambda p, a, b: "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + p, "b/" + p))   # noqa
    b = ad.build("".join(uni(p, files[p], new[p]) for p in sorted(new)))
    assert b.get("ok")
    ids = sorted(ad.by_id)[::8]
    led(event="start", n=len(ids), artifact=b.get("artifact_sha256"), recorded=prev.get("probe_artifact_sha256"))
    per = {}
    for cond, env in (("default", None), ("asyncpreemptoff", "asyncpreemptoff=1")):
        if env:
            os.environ["GODEBUG"] = env
        else:
            os.environ.pop("GODEBUG", None)
        runs = []
        for k in range(3):
            st = {}
            errs = TS.replay_stderr(ad, b["artifact"], ids, status=st)
            runs.append({i: (st.get(i), {p: sorted(v) for p, v in TS.parse_hits(errs.get(i) or "").items()}) for i in ids})
            led(event="replay", cond=cond, run=k, status_counts=TS.status_counts(st))
        per[cond] = runs
    res = {"label": "dev, D0 tree of DK5, counts only", "subset": "every 8th dev input by sorted id", "result": summarise(per)}
    json.dump(res, open(os.path.join(outd, "summary.json"), "w"), indent=1, sort_keys=True)
    subprocess.run(["rm", "-rf", w])
    print(json.dumps(res, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:3])
