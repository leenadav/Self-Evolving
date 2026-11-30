"""ACQ-2 k-table: each task's static site count H_t and its per-task budget k_t = min(CAP, max(1, H_t)).

H_t is the ACQ-1 planner's own site count (planner.cells_of + site_cells): a pure function of T's code and the
unlabelled inputs in the visible bundle. It makes no oracle call and reads no key, labels or hidden file. The harness
writes the table before any oracle server starts for the seed, and hashes it. score_acq2.py recomputes H_t from the
bundle and refuses a task whose table entry differs.

  python3 -B h_table.py --bundles DIR --out k_table.json     (DIR holds one bundle directory per task)
  python3 -B h_table.py --blind-check DIR                    (the key holder, once per seed; PREREG_ACQ2 §2)
  python3 -B h_table.py --self-test

--blind-check proves label-blindness on the real bundles: the table's sha256 must be identical on DIR, on a copy
without any labels.json or *.hidden file (they are never copied), and on that copy with every labels.json replaced
by a shuffled one. It prints the three hashes and exits 1 if they differ."""
import argparse
import hashlib
import json
import fnmatch
import os
import random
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


def table_sha(bundles_dir):
    return hashlib.sha256(json.dumps(table(bundles_dir), sort_keys=True).encode()).hexdigest()


def _relabel(x, rng):
    if isinstance(x, dict) and "label" in x:
        x = dict(x, label=rng.choice(["shuffled-a", "shuffled-b", None]))
    return x


def shuffled_labels(labels, rng):
    """A shuffled, relabelled copy of a labels.json value: a list is permuted, a dict keeps its keys and has its
    values permuted, and every entry that carries a "label" gets a random one. Any other format raises, so the
    third hash of blind_check can never equal the second just because nothing was shuffled."""
    if isinstance(labels, list):
        out = [_relabel(x, rng) for x in labels]
        rng.shuffle(out)
        return out
    if isinstance(labels, dict):
        keys = sorted(labels)
        vals = [_relabel(labels[k], rng) for k in keys]
        rng.shuffle(vals)
        return dict(zip(keys, vals))
    raise ValueError("labels.json: unrecognised format %s" % type(labels).__name__)


def blind_check(bundles_dir, seed="acq2-blind"):
    """(sha on DIR, sha without labels or hidden files, sha with shuffled labels): all three must be equal."""
    d = tempfile.mkdtemp()
    try:
        bare = os.path.join(d, "bare")
        shutil.copytree(bundles_dir, bare, ignore=lambda _, names: [n for n in names if n == "labels.json"
                                                                     or fnmatch.fnmatch(n, "*.hidden")])
        shas = [table_sha(bundles_dir), table_sha(bare)]
        rng = random.Random(seed)
        for name in sorted(os.listdir(bare)):
            src = os.path.join(bundles_dir, name, "labels.json")
            if os.path.isfile(src):
                with open(src) as f:
                    labels = json.load(f)
                labels = shuffled_labels(labels, rng)
                with open(os.path.join(bare, name, "labels.json"), "w") as f:
                    json.dump(labels, f)
        shas.append(table_sha(bare))
        return shas
    finally:
        shutil.rmtree(d)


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
        # label-blindness: labels.json and a *.hidden file change nothing, and are never copied by the check
        with open(os.path.join(d, "t1", "labels.json"), "w") as f:
            json.dump([{"id": "t0", "hex": "0100", "label": "a"}, {"id": "t2", "hex": "020b", "label": "b"}], f)
        with open(os.path.join(d, "t1", "key.hidden"), "w") as f:
            f.write("{}")
        a, b, c = blind_check(d)
        assert a == b == c, (a, b, c)
        # a dict-format labels.json is shuffled too: its values move, its keys stay
        rng = random.Random(1)
        lab = {"t%d" % i: {"label": "x%d" % i} for i in range(6)}
        sh = shuffled_labels(lab, rng)
        assert sorted(sh) == sorted(lab) and sh != lab and all(v["label"] in ("shuffled-a", "shuffled-b", None)
                                                              for v in sh.values()), sh
        assert shuffled_labels({"a": 1, "b": 2, "c": 3, "d": 4}, random.Random(3)) != {"a": 1, "b": 2, "c": 3, "d": 4}
        with open(os.path.join(d, "t1", "labels.json"), "w") as f:
            json.dump(lab, f)
        assert len(set(blind_check(d))) == 1
        # any other format fails loudly instead of passing unshuffled
        with open(os.path.join(d, "t1", "labels.json"), "w") as f:
            json.dump("a string", f)
        try:
            blind_check(d)
            raise AssertionError("an unrecognised labels.json format must raise")
        except ValueError:
            pass
        os.remove(os.path.join(d, "t1", "labels.json"))
        os.makedirs(os.path.join(d, "t3"))  # a directory without engine.py is not a task
        assert blind_check(d)[0] == a
        print("h_table self-test: ok")
    finally:
        shutil.rmtree(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundles")
    ap.add_argument("--out")
    ap.add_argument("--blind-check")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if a.blind_check:
        shas = blind_check(a.blind_check)
        print(json.dumps({"as_is": shas[0], "no_labels_no_hidden": shas[1], "shuffled_labels": shas[2],
                          "identical": len(set(shas)) == 1}))
        return 0 if len(set(shas)) == 1 else 1
    t = table(a.bundles)
    with open(a.out, "w") as f:
        json.dump({"schema": "acq2-k-table/1", "cap": CAP, "tasks": t}, f, indent=1, sort_keys=True)
    with open(a.out, "rb") as f:
        print(hashlib.sha256(f.read()).hexdigest(), len(t))
    return 0


if __name__ == "__main__":
    sys.exit(main())
