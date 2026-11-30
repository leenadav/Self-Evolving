"""E-CUM M3 pilot: the oracle-ceiling recompute on the pilot chain's own late tasks (PREREG_E_CUM §10), through the
math lane's frozen oracle.py, unchanged except for where it reads its tasks.

  python3 -B m3_ceiling.py --rows ORACLE_ROWS.json --cond E1|E2|E3|E4 [--out REPORT.txt]
  python3 -B m3_ceiling.py --self-test

oracle.py reads the #229 rows (research/rnd/knowledge_store/kprior/results) and draws each task at seed 13. This
adapter runs oracle.py's own source with exactly two substitutions, each asserted to match once:
- the rows line reads the pilot's oracle_rows.json (m3_chain.py), keeping the rows of the asked condition;
- the draw uses each row's own seed (the cycle's seed stream) instead of 13.
Every scorer, the ranks and the printed gains are oracle.py's. The report records oracle.py's sha256, which must equal
the frozen one (8d1d4fdd… in PREREG_E_CUM §10, re-hashed at merge) for the figures to count. The rows hold the
reference fix, so this runs on the key-holder side, never inside an arm."""
import argparse
import contextlib
import hashlib
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ORACLE = os.path.join(ROOT, "research", "theory", "math", "scripts", "m11", "oracle.py")
ROWS_LINE = 'R=json.load(open(ROOT+"/research/rnd/knowledge_store/kprior/results/rows%s.json"%("" if cond=="E1" else "_"+cond)))["rows"]'
DRAW = 't=K.draw(r["index"],13,cond)'


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def patched_source(rows_path):
    with open(ORACLE) as f:
        src = f.read()
    for old in (ROWS_LINE, DRAW):
        if src.count(old) != 1:
            raise SystemExit("oracle.py changed: %r found %d times" % (old, src.count(old)))
    src = src.replace(ROWS_LINE, 'R=[r for r in json.load(open(%r))["rows"] if r["condition"]==cond]' % rows_path)
    return src.replace(DRAW, 't=K.draw(r["index"],r["seed"],cond)')


def run(rows_path, cond):
    src = patched_source(os.path.abspath(rows_path))
    buf = io.StringIO()
    argv = sys.argv
    try:
        sys.argv = [ORACLE, cond]
        with contextlib.redirect_stdout(buf):
            exec(compile(src, ORACLE, "exec"), {"__name__": "__main__", "__file__": ORACLE})
    finally:
        sys.argv = argv
    return {"oracle_sha256": sha_file(ORACLE), "rows_sha256": sha_file(rows_path), "condition": cond,
            "output": buf.getvalue()}


def self_test():
    import tempfile
    sys.path.insert(0, HERE)
    import m3_chain as MC
    d = tempfile.mkdtemp()
    try:
        _, _, rows = MC.assemble("S", (3, 4), 55, "E3", os.path.join(d, "a"), n=3, K=3)
        p = os.path.join(d, "rows.json")
        with open(p, "w") as f:
            json.dump({"rows": rows}, f)
        r = run(p, "E3")
        assert "oracle all layers (own tables)" in r["output"] and r["condition"] == "E3", r["output"]
        assert len(r["oracle_sha256"]) == 64
        print("m3_ceiling self-test: ok (oracle.py %s, 3 rows)" % r["oracle_sha256"][:8])
    finally:
        import shutil
        shutil.rmtree(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows")
    ap.add_argument("--cond")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    r = run(a.rows, a.cond)
    if a.out:
        with open(a.out, "w") as f:
            json.dump(r, f, indent=1, sort_keys=True)
    print(r["output"], end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
