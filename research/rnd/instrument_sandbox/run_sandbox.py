#!/usr/bin/env python3
"""Run the sandbox instrument + decoder (instrument.py) on a dev set: dev only, labels supplied, not counted, not part of
the EDv0 loop. For every M1 gap of the knocked-out clone: one probe build of every rejecting guard in the files of the
gap's M1 sites, the readings, and the typed claim of the decoded single-constant edits. Every build and replay is metered.

  EVO_GOROOT=... python3 -B run_sandbox.py --work DIR --traffic T.jsonl --repo PD --base e5c0f90 [--knockout-patch F ... | --builtin-knockouts]
                 [--max-keep 0] [--out result.json]

Files it reads: the protocol-detector clone (--repo at --base, plus the knockout patches), the dev traffic (--traffic),
the EDv0 adapter and run modules (research/evo/edv0, plus dev_gaps/knockouts.py with --builtin-knockouts), and nothing else (no holdout, no sealed data).
"""
# ruff: noqa: UP031
import argparse
import difflib
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import instrument as I   # noqa: E402
sys.path.insert(0, I.EDV0)
from adapter.protocol import adapter as A, clone as CL, frames as FR, observe as OB   # noqa: E402
from run import edv0 as E   # noqa: E402


def unified(path, a, b):
    if a is None:
        return "".join(difflib.unified_diff([], b.splitlines(True), "/dev/null", "b/" + path))
    return "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + path, "b/" + path))


def replay_alone(ad, artifact, ids, timeout=60, flip=""):
    """{id: (stderr, projection)} replaying each input alone (each reading belongs to one input)."""
    out = {}
    with open(OB.content_for(artifact), "rb") as f:
        pack = f.read()
    with tempfile.TemporaryDirectory(prefix="evo_sb_") as tmp:
        with open(os.path.join(tmp, "content.json"), "wb") as f:
            f.write(pack)
        cp, rp = os.path.join(tmp, "cases.json"), os.path.join(tmp, "r.json")
        for iid in ids:
            c = FR.to_session_case(iid, ad._input_bytes(iid))
            if c is None:
                continue
            with open(cp, "w") as f:
                json.dump({"schema": 1, "canonicalization": {}, "reference": {}, "cases": [c]}, f)
            try:
                p = subprocess.run([artifact, "replay", "--cases", cp, "--out", rp], capture_output=True, text=True, timeout=timeout,
                                   check=False, env=dict(os.environ, EVOFLIP=flip))
                with open(rp) as f:
                    res = json.load(f)["results"].get(iid)
                out[iid] = (p.stderr, OB.project(res) if res is not None else "!error")
            except (subprocess.TimeoutExpired, OSError, ValueError, KeyError):
                out[iid] = ("", "!error")
    return out


def forced(ad, artifact, flip, ids):
    """{id: projection} with EVOFLIP=flip (one batch replay)."""
    old = os.environ.get("EVOFLIP")
    os.environ["EVOFLIP"] = flip
    try:
        return OB.project_bytes(artifact, [(i, ad._input_bytes(i)) for i in ids])
    finally:
        if old is None:
            del os.environ["EVOFLIP"]
        else:
            os.environ["EVOFLIP"] = old


def run_gap(ad, files, gap, others, max_keep, scope="tree"):
    meters = {"builds": 0, "replays": 0, "forced_runs": 0}
    gin = sorted(i for i in ad._gap_ids(gap) if i in ad.by_id)
    # scope "tree": every rejecting guard of the editable tree (M1's sites can miss the family's file: dev set 2's bound gap);
    # scope "sites": the files of the gap's M1 sites only
    paths = sorted(files) if scope == "tree" else sorted({st.get("path") for st in gap.get("sites") or [] if st.get("path") in files})
    gs = [g for p in paths for g in I.guard_lines(p, files[p].split("\n"))]
    out = {"gap": gap.get("gap_id"), "n_gap_inputs": len(gin), "n_files": len(paths), "n_guards": len(gs), "family": I.FAMILY,
           "meters": meters}
    if not gin or not gs:
        out["claim"] = {"claim": "abstain", "reason": "no gap input or no rejecting guard in the gap's site files"}
        return out
    cur = ad.projections(ad.current_build())
    # correctly handled inputs: those carrying a gap input's label first (the same family's inputs reach the same guards),
    # then the rest by id; capped (labels supplied: dev only)
    labs = {ad.by_id[i].get("label") for i in gin}
    ok = [i for i, m in ad.by_id.items() if i not in others and i not in gin and m.get("label") is not None and cur.get(i) == m.get("label")]
    keep = sorted(ok, key=lambda i: (ad.by_id[i].get("label") not in labs, i))[:max_keep or None]
    new = I.probe_files(files, gs)
    diff = "".join(unified(p, files.get(p), new[p]) for p in sorted(new))
    b = ad.build(diff)
    meters["builds"] += 1
    if not b.get("ok"):
        out["claim"] = {"claim": "abstain", "reason": "probe build failed", "error": str(b.get("error"))[-400:]}
        return out
    art = b["artifact"]
    base = replay_alone(ad, art, gin + keep)
    meters["replays"] += len(gin) + len(keep)
    readings = {i: I.parse_readings(e) for i, (e, _) in base.items()}
    base_ok = {i: (p == ad.by_id[i].get("label")) for i, (_, p) in base.items()}
    # the probe build must not change any outcome (the flip is off): a check of the instrument itself
    out["probe_changed_outcomes"] = sum(1 for i, (_, p) in base.items() if p != cur.get(i))
    relax, tight = {}, {}
    gap_reached = {k for i in gin for k in readings.get(i, {})}
    for g in gs:
        if g["gid"] not in gap_reached:   # a guard no gap input reaches cannot fix the gap: no forced run
            continue
        rej = [i for i in readings if any(I.guard_value(g, ev) is not False for ev in readings[i].get(g["gid"], []))]
        pas = [i for i in readings if readings[i].get(g["gid"]) and i not in rej]
        if rej:   # never rejects: replayed alone, so the later evaluations it uncovers are read per input
            for i, (e, pj) in replay_alone(ad, art, rej, flip=g["gid"] + ":relax").items():
                relax[(g["gid"], i)] = (I.parse_readings(e).get(g["gid"], []), pj == ad.by_id[i].get("label"))
            meters["replays"] += len(rej)
            meters["forced_runs"] += 1
        if pas:   # rejects at the first evaluation: outcomes only, one batch
            fp = forced(ad, art, g["gid"] + ":tight", pas)
            for i in pas:
                tight[(g["gid"], i)] = fp.get(i) == ad.by_id[i].get("label")
            meters["replays"] += len(pas)
            meters["forced_runs"] += 1
    # diagnostics (dev only): for each gap input, the guards it reaches, how often, its current guard value, whether the forced
    # outcome is right, and the guard's int terms
    byg = {g["gid"]: g for g in gs}
    out["diag"] = {i: [{"gid": k, "evals": len(v), "cur": I.guard_value(byg[k], v[0]) if v else None, "relax_ok": (relax.get((k, i)) or (None, None))[1], "tight_ok": tight.get((k, i)),
                        "values": v[:2], "ints": {t: [x["op"], x["k"]] for t, x in byg[k]["ints"].items()}}
                       for k, v in sorted(readings.get(i, {}).items())] for i in gin}
    out["diag_projection"] = {i: [base[i][1], ad.by_id[i].get("label")] for i in gin if i in base}
    cons, und = I.decode(gs, readings, base_ok, relax, tight, gin, keep)
    out.update(n_keep=len(keep), n_guards_reached=len({g for r in readings.values() for g in r}), undecided=und,
               n_consistent=len(cons), claim=I.type_claim(cons))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--knockout-patch", action="append", default=[])
    ap.add_argument("--builtin-knockouts", action="store_true", help="apply the first dev set's built-in knockouts (dev_gaps/knockouts.py)")
    ap.add_argument("--max-keep", type=int, default=0, help="0 (default) = every correctly handled input; a cap can hide a binding negative (dev set 1: a false EXACT at 400)")
    ap.add_argument("--scope", choices=["tree", "sites"], default="tree")
    ap.add_argument("--only", action="append", default=[], help="run only these gap ids (repeatable)")
    ap.add_argument("--out")
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    clone = os.path.join(a.work, "clone")
    if not os.path.exists(clone):
        CL.materialize(clone, a.repo, a.base)
        for pf in a.knockout_patch:
            r = subprocess.run(["patch", "-p1", "--forward", "--batch", "-s", "-d", clone, "-i", os.path.abspath(pf)], capture_output=True, text=True)
            if r.returncode != 0:
                sys.exit("%s does not apply" % pf)
        if a.builtin_knockouts:   # the first dev set: the same D0 as run/dev_run.py without --knockout-patch
            from dev_gaps.knockouts import KNOCKOUTS
            for ko, k in sorted(KNOCKOUTS.items()):
                p = os.path.join(clone, k["file"])
                with open(p) as f:
                    s = f.read()
                if s.count(k["old"]) != 1:
                    sys.exit("%s does not apply" % ko)
                with open(p, "w") as f:
                    f.write(s.replace(k["old"], k["new"]))
    ad = A.ProtocolAdapter(clone, os.path.join(a.work, "adapter"), [a.traffic], m1_arm="R-label")
    rep = ad.observe()
    files = E.library_files(ad)
    gaps = rep.get("gaps") or []
    every = {i for g in gaps for i in (g.get("input_cluster") or {}).get("input_ids") or []}
    res = []
    for g in gaps:
        if a.only and g.get("gap_id") not in a.only:
            continue
        others = every - set((g.get("input_cluster") or {}).get("input_ids") or [])
        r = run_gap(ad, files, g, others, a.max_keep, a.scope)
        res.append(r)
        print(json.dumps({k: r[k] for k in ("gap", "n_gap_inputs", "n_guards", "meters") if k in r} | {"claim": r["claim"].get("claim"),
                          "n_behaviours": r["claim"].get("n_behaviours")}), flush=True)
    if a.out:
        with open(a.out, "w") as f:
            json.dump(res, f, indent=1, sort_keys=True, default=list)


if __name__ == "__main__":
    main()
