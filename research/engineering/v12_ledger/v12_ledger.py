"""Hash-chained append-only ledger for the V12 AMENDMENT_3 runs (seeds 4201-4203), CF/PI ruling 30 Nov.
Each line: seq, prev (entry_sha256 of the line before; the genesis prev is the sha256 of the old registry file as committed at e489b26),
at (UTC), event, seed, note, entry_sha256 = sha256(prev + canonical JSON of the line without entry_sha256).
  v12_ledger.py append --ledger F --event E --seed S [--note T] [--report-sha256 H]
  v12_ledger.py verify --ledger F
The old v12_seeds_used.jsonl is not edited. Standard library only."""
import argparse, hashlib, json, os, sys, time

GENESIS = "sha256-of-old-registry-at-e489b26:"


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"))


def entry_hash(prev, body):
    return hashlib.sha256((prev + canon(body)).encode()).hexdigest()


def read(path):
    return [json.loads(x) for x in open(path) if x.strip()] if os.path.exists(path) else []


def verify(path, genesis):
    prev, n = genesis, 0
    for i, r in enumerate(read(path), 1):
        body = {k: v for k, v in r.items() if k != "entry_sha256"}
        assert r["seq"] == i and r["prev"] == prev, "chain broken at line %d" % i
        assert r["entry_sha256"] == entry_hash(prev, body), "hash differs at line %d" % i
        prev, n = r["entry_sha256"], i
    return n, prev


def append(path, genesis, event, seed, note="", report_sha256=None, at=None):
    rows = read(path)
    prev = rows[-1]["entry_sha256"] if rows else genesis
    verify(path, genesis)
    body = {"seq": len(rows) + 1, "prev": prev, "at": at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "event": event, "seed": seed, "note": note}
    if report_sha256:
        body["report_sha256"] = report_sha256
    body["entry_sha256"] = entry_hash(prev, {k: v for k, v in body.items()})
    with open(path, "a") as f:
        f.write(canon(body) + "\n")
        f.flush(); os.fsync(f.fileno())
    return body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["append", "verify"])
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--genesis", default="c358c044d1566768e80f960456c268e3189fe6618399347d5f412712ab4d8ae8")
    ap.add_argument("--event"); ap.add_argument("--seed", type=int); ap.add_argument("--note", default=""); ap.add_argument("--report-sha256"); ap.add_argument("--at")
    a = ap.parse_args()
    g = GENESIS + a.genesis
    if a.cmd == "verify":
        print("ledger ok: %d entries, head %s" % verify(a.ledger, g))
    else:
        print(canon(append(a.ledger, g, a.event, a.seed, a.note, a.report_sha256, a.at)))


if __name__ == "__main__":
    main()
