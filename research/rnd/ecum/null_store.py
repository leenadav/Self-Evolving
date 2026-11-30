"""E-CUM null-store test (PREREG_E_CUM §7), for one store representation: with an empty store, SELF equals FRESH byte for
byte on 30 development tasks. It runs before the pilot and again on the frozen tree.

  python3 -B null_store.py --pool DIR [--rep NAME] [--n 30] [--cap Q] [--out REPORT.json]   (public dev tasks only)
  python3 -B null_store.py --self-test

FRESH is solver.solve(task, b"", Q): empty store bytes, which give the COLD order directly. SELF with an empty store
is solver.solve(task, build(empty log), Q): the named representation's store for a log with no entries (for
kentries/1, a JSON store with n_entries 0), which goes through the store path. The test passes when the canonical
JSON of the two results is identical on every task: cost, censoring, candidate, template, dev record and the sha256 of the checked order. Tasks are the first n
task directories of the pool in sorted order, so the choice cannot depend on the outcome. The report holds the
per-task shas only."""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import representations as R  # noqa: E402
import solver as SV  # noqa: E402


def empty_store(rep):
    d = tempfile.mkdtemp()
    try:
        p = os.path.join(d, "empty.log")
        open(p, "wb").close()
        return rep.build(p)
    finally:
        shutil.rmtree(d)


def canon(r):
    return json.dumps(r, sort_keys=True, separators=(",", ":")).encode()


def run(pool, n=30, cap=4096, rep_name="kentries/1"):
    rep = R.get(rep_name)
    tasks = [t for t in sorted(os.listdir(pool)) if os.path.isfile(os.path.join(pool, t, "engine.py"))][:n]
    es = empty_store(rep)
    assert rep.n_entries(es) == 0
    rows, ok = [], True
    for t in tasks:
        d = os.path.join(pool, t)
        f, s = canon(SV.solve(d, b"", cap, rep_name)), canon(SV.solve(d, es, cap, rep_name))
        same = f == s
        ok = ok and same
        rows.append({"task": t, "fresh_sha256": hashlib.sha256(f).hexdigest(),
                     "self_empty_sha256": hashlib.sha256(s).hexdigest(), "identical": same})
    return {"schema": "ecum-null-store/1", "representation": rep.NAME,
            "k_schema_sha256": rep.schema_sha256(), "empty_store_sha256": hashlib.sha256(es).hexdigest(),
            "solver_sha256": sha_file(os.path.join(HERE, "solver.py")),
            "interleave_sha256": sha_file(os.path.join(HERE, "interleave.py")),
            "representations_sha256": sha_file(os.path.join(HERE, "representations.py")),
            "cap": cap, "n": len(rows), "identical": sum(r["identical"] for r in rows), "pass": ok and len(rows) == n,
            "tasks": rows}


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def self_test():
    d = tempfile.mkdtemp()
    try:
        for i in range(3):
            SV.write_toy(os.path.join(d, "t%d" % i))
        rep = run(d, n=3)
        assert rep["pass"] and rep["identical"] == 3, rep
        assert run(d, n=4)["pass"] is False  # fewer tasks than asked is not a pass
        print("null_store self-test: ok (3 toy tasks, SELF with the empty kentries/1 store == FRESH byte for byte)")
    finally:
        shutil.rmtree(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--cap", type=int, default=4096)
    ap.add_argument("--rep", default="kentries/1")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    rep = run(a.pool, a.n, a.cap, a.rep)
    if a.out:
        with open(a.out, "w") as f:
            json.dump(rep, f, indent=1, sort_keys=True)
    print(json.dumps({k: rep[k] for k in ("representation", "n", "identical", "pass", "empty_store_sha256")}))
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
