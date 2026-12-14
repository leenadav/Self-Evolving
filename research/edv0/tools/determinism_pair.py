#!/usr/bin/env python3
"""DETERMINISM-PAIR (record only): are two or more EDv0 run ledgers identical after the reviewed normaliser?

  python3 -B determinism_pair.py RUN_A.jsonl:WORK_A RUN_B.jsonl:WORK_B [RUN_C.jsonl:WORK_C ...] [--norm LEDGER_NORM.py]

Each run is normalised with research/evo/edv0/dev_gaps/ledger_norm.py (or the copy given with --norm, e.g. the one at the
freeze head): the record fields entry_sha256 and prev and the named timing keys are dropped, the run's WORKDIR becomes
<WORK> and /tmp/evo_* becomes <TMP>; nothing else changes (see ledger_norm.py for the exact list). This tool adds no rule of
its own. It prints one JSON object:
  runs[i]       records, sha256 of the normalised lines (joined with "\\n"), the dropped-key counts, the kept timing-like keys,
                unlisted timing-like keys and wall_seconds values that are not the configured one (both should be empty)
  identical     true when every run's normalised sha equals run 0's
  first_diff[i] for a run that differs from run 0: the first differing record index, both records' kind and stage, and the
                top-level payload keys whose values differ (or "length" when one ledger is a prefix of the other)
  run_start     the run_start payload keys whose values differ between run 0 and each other run, after normalisation
                (expected: none for a same-seed pair; a PYTHONHASHSEED pair should differ in nothing either, because the
                hash seed is not a run_start key)
Exit 0 when identical, 1 otherwise. Determinism is a claim about the pair of runs given; this tool cannot tell whether
the runs were started with the same code, flags, traffic and seed: check that from their run_start records (printed).
Python 3.9, standard library only."""
import argparse
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_NORM = os.path.join(REPO, "research", "evo", "edv0", "dev_gaps", "ledger_norm.py")


def load_norm(path):
    spec = importlib.util.spec_from_file_location("determinism_pair_ledger_norm", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def normalise(N, path, work):
    work = work.rstrip("/")
    dropped, kept, wall, recs = {}, {}, set(), []
    with open(path) as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            for k in ("entry_sha256", "prev"):
                if k in r:
                    dropped[k] = dropped.get(k, 0) + 1
            r = {k: v for k, v in r.items() if k not in ("entry_sha256", "prev")}
            N.wall_seconds_not_configured(r, wall)
            recs.append(N.norm(r, work, dropped, kept))
    lines = [json.dumps(r, sort_keys=True) for r in recs]
    info = {"path": path, "records": len(recs), "norm_sha256": hashlib.sha256("\n".join(lines).encode()).hexdigest(),
            "dropped_keys": dict(sorted(dropped.items())), "kept_timing_like": dict(sorted(kept.items())),
            "unlisted_timing_like": sorted(k for k in kept if N.unlisted(k, "replay_timeout" if k == "seconds" else None)),
            "wall_seconds_not_configured": sorted(wall)}
    return recs, lines, info


def payload(r):
    p = r.get("payload")
    return p if isinstance(p, dict) else {}


def first_diff(a, b, la, lb):
    for i in range(min(len(la), len(lb))):
        if la[i] != lb[i]:
            pa, pb = payload(a[i]), payload(b[i])
            keys = sorted(k for k in set(pa) | set(pb) if pa.get(k) != pb.get(k))
            other = sorted(k for k in set(a[i]) | set(b[i]) if k != "payload" and a[i].get(k) != b[i].get(k))
            return {"index": i, "kind": [a[i].get("kind"), b[i].get("kind")], "stage": [pa.get("stage"), pb.get("stage")],
                    "payload_keys": keys, "record_keys": other}
    if len(la) != len(lb):
        return {"index": min(len(la), len(lb)), "length": [len(la), len(lb)]}
    return None


def run_start(recs):
    for r in recs:
        if payload(r).get("stage") == "run_start":
            return payload(r)
    return None


def compare(N, specs):
    runs = [normalise(N, *s) for s in specs]
    base_recs, base_lines, _ = runs[0]
    out = {"runs": [r[2] for r in runs], "first_diff": [], "run_start": []}
    out["identical"] = all(r[2]["norm_sha256"] == runs[0][2]["norm_sha256"] for r in runs)
    rs0 = run_start(base_recs) or {}
    for recs, lines, info in runs[1:]:
        out["first_diff"].append(first_diff(base_recs, recs, base_lines, lines))
        rs = run_start(recs) or {}
        out["run_start"].append(sorted(k for k in set(rs0) | set(rs) if rs0.get(k) != rs.get(k)))
    out["run_start_0"] = rs0
    return out


def parse_spec(s):
    if ":" not in s:
        raise argparse.ArgumentTypeError("expected RUN.jsonl:WORKDIR, got %r" % s)
    path, work = s.rsplit(":", 1)
    return path, work


def self_test():
    import tempfile
    N = load_norm(DEFAULT_NORM)
    with tempfile.TemporaryDirectory() as td:
        def write(name, work, recs):
            p = os.path.join(td, name)
            with open(p, "w") as f:
                for i, pl in enumerate(recs):
                    f.write(json.dumps({"kind": "verification", "entry_sha256": "x%d%s" % (i, name), "prev": name,
                                        "payload": dict(pl, path=work + "/f", wall_t=i * 7.5 + len(name))}) + "\n")
            return p, work
        base = [{"stage": "run_start", "seed": 0}, {"stage": "order", "ids": [1, 2, 3], "seconds": 3.2}]
        a = write("a.jsonl", "/w/a", base)
        b = write("bb.jsonl", "/w/bb", [dict(base[0]), dict(base[1], seconds=9.9)])
        c = write("c.jsonl", "/w/c", [dict(base[0]), dict(base[1], ids=[1, 3, 2])])
        d = write("d.jsonl", "/w/d", base[:1])
        r = compare(N, [a, b])
        assert r["identical"] and r["first_diff"] == [None] and r["run_start"] == [[]], r
        assert r["runs"][0]["dropped_keys"] == {"entry_sha256": 2, "prev": 2, "seconds": 1, "wall_t": 2}, r["runs"][0]
        r = compare(N, [a, c, d])
        assert not r["identical"]
        assert r["first_diff"][0]["index"] == 1 and r["first_diff"][0]["payload_keys"] == ["ids"], r["first_diff"]
        assert r["first_diff"][1] == {"index": 1, "length": [2, 1]}, r["first_diff"]
    print("determinism_pair self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("runs", nargs="*", type=parse_spec, help="RUN.jsonl:WORKDIR (two or more)")
    ap.add_argument("--norm", default=DEFAULT_NORM, help="the ledger_norm.py to use (default: this checkout's)")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if len(a.runs) < 2:
        ap.error("give at least two RUN.jsonl:WORKDIR")
    N = load_norm(a.norm)
    res = compare(N, a.runs)
    res["norm"] = {"path": a.norm, "sha256": hashlib.sha256(open(a.norm, "rb").read()).hexdigest()}
    print(json.dumps(res, indent=1, sort_keys=True, default=str))
    return 0 if res["identical"] else 1


if __name__ == "__main__":
    sys.exit(main())
