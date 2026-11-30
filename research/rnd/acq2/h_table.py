"""ACQ-2 k-table: each task's static site count H_t and its per-task budget k_t = min(CAP, max(1, H_t)).

H_t is the ACQ-1 planner's own site count (planner.cells_of + site_cells): a pure function of T's code and the
unlabelled inputs in the visible bundle. It makes no oracle call and reads no key, labels or hidden file. The harness
writes the table before any oracle server starts for the seed, and hashes it. score_acq2.py recomputes H_t from the
bundle and refuses a task whose table entry differs.

  python3 -B h_table.py --bundles DIR --out k_table.json     (DIR holds one bundle directory per task)
  python3 -B h_table.py --self-test"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "acq1"))
import planner  # noqa: E402

CAP = 128


def h_of(bundle):
    _, cands, _ = planner.cells_of(bundle)
    return len(planner.site_cells(cands))


def k_of(h):
    return min(CAP, max(1, int(h)))


def table(bundles_dir):
    out = {}
    for name in sorted(os.listdir(bundles_dir)):
        b = os.path.join(bundles_dir, name)
        if os.path.isfile(os.path.join(b, "engine.py")):
            h = h_of(b)
            out[name] = {"H": h, "k": k_of(h)}
    return out


def write_bundle(b, engine, traffic, ordinary=()):
    os.makedirs(os.path.join(b, "inputs"))
    with open(os.path.join(b, "engine.py"), "w") as f:
        f.write(engine)
    for name, rows in (("traffic", traffic), ("ordinary", ordinary)):
        with open(os.path.join(b, "inputs", name + ".jsonl"), "w") as f:
            f.write("".join(json.dumps({"id": "%s%d" % (name[0], i), "hex": x.hex()}) + "\n"
                            for i, x in enumerate(rows)))


ENGINE = ("def classify(d):\n"
          "    if len(d) < 2:\n"
          "        return None\n"
          "    if d[0] == 1:\n"
          "        return 'a'\n"
          "    if d[0] == 2:\n"
          "        if d[1] <= 10:\n"
          "            return 'b'\n"
          "        return None\n"
          "    return None\n")
TRAFFIC = [bytes([1, 0]), bytes([2, 5]), bytes([2, 11]), bytes([2, 12]), bytes([3, 0])]


def self_test():
    d = tempfile.mkdtemp()
    try:
        write_bundle(os.path.join(d, "t1"), ENGINE, TRAFFIC)
        # decisive comparisons: [1,0] line 4 (d[0]==1), [2,5] and [2,11] and [2,12] line 7, [3,0] line 6 -> 3 sites
        assert h_of(os.path.join(d, "t1")) == 3, h_of(os.path.join(d, "t1"))
        write_bundle(os.path.join(d, "t2"), ENGINE, [bytes([9])])  # only the length test decides: 1 site
        assert table(d) == {"t1": {"H": 3, "k": 3}, "t2": {"H": 1, "k": 1}}, table(d)
        assert (k_of(0), k_of(95), k_of(500)) == (1, 95, 128)
        print("h_table self-test: ok")
    finally:
        shutil.rmtree(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundles")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    t = table(a.bundles)
    with open(a.out, "w") as f:
        json.dump({"schema": "acq2-k-table/1", "cap": CAP, "tasks": t}, f, indent=1, sort_keys=True)
    with open(a.out, "rb") as f:
        print(hashlib.sha256(f.read()).hexdigest(), len(t))
    return 0


if __name__ == "__main__":
    sys.exit(main())
