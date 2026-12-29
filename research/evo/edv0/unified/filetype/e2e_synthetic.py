#!/usr/bin/env python3
"""UNI-FT end-to-end check on a MADE-UP sample (no real data, nothing from WiLI or Speech Commands): the old script and the unified replay run on
the same sample; their result.json must be byte-equal. Exit 0 only then.
  --ft 10 (default): code10/run.py vs unified/replay/ft10_replay.py (FILETYPE-10).
  --ft 11: code8/run.py vs unified/replay/ft11_replay.py (FILETYPE-8/11; needs Go and a mimetype v1.4.17 module directory, --module).
Kinds are invented word lists; texts are random words of a kind (85%) and of a known kind (15%); groups are random. About 10 + 30 minutes on 4 cores.

  python3 -B e2e_synthetic.py --old <PR #545 adapter/filetype> --work <fresh dir> [--seed 1]
"""
import argparse
import hashlib
import json
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPLAY = os.path.join(os.path.dirname(HERE), "replay")


def make(out, seed, ft=10):
    r = random.Random(seed)
    syll = ["ka", "lo", "mi", "te", "ra", "su", "po", "ne", "di", "fa", "go", "hu", "ji", "ve", "zo", "xa", "qu", "wy", "bl", "tr", "sch", "ou", "ae", "ñ", "ç", "ø", "ß", "th", "sh", "ng"]

    def vocab(k):
        rr = random.Random("v%s" % k); base = rr.sample(syll, 8)
        return ["".join(rr.choice(base) for _ in range(rr.randint(2, 4))) for _ in range(120)]
    known, new, never = ["k%02d" % i for i in range(10)], ["n%02d" % i for i in range(9)], ["z%02d" % i for i in range(3)]
    V, rows, files = {k: vocab(k) for k in known + new + never}, [], {}

    def add(k, when, role):
        i = "f%05d" % len(rows); g = "g%03d" % r.randrange(60)
        words = [r.choice(V[k]) if r.random() < .85 else r.choice(V[r.choice(known)]) for _ in range(r.randint(40, 160))]
        files[i] = " ".join(words).encode("utf-8"); rows.append(dict(id=i, y=k, group=g, when=when, role=role))
    if ft == 11:                                                           # code8's sample: rows with "half" 1 to 4 or "test"; every kind from the start
        for _ in range(4400):
            k = r.choice(known + new); add(k, r.choice((1, 2, 3, 4)), "known")
        for _ in range(1500):
            add(r.choice(known + new), "test", "known")
        for x in rows:
            x["half"] = x.pop("when"); x.pop("role")
        return write(out, rows, files)
    for c in range(1, 9):
        for _ in range(420):
            if c >= 5 and r.random() < .35:
                add(r.choice(new), c, "new")
            else:
                add(r.choice(known), c, "known")
    for _ in range(900):
        add(r.choice(known), "test", "known")
    for k in new:
        for _ in range(60):
            add(k, "test", "new")
    for _ in range(200):
        add(r.choice(never), "test", "never")
    write(out, rows, files)


def write(out, rows, files):
    os.makedirs(out + "/files")
    with open(out + "/rows.json", "w") as f:
        json.dump(rows, f)
    for i, b in files.items():
        with open(out + "/files/%s.bin" % i, "wb") as f:
            f.write(b)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", required=True); ap.add_argument("--work", required=True); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--procs", default="4")
    ap.add_argument("--ft", type=int, choices=(10, 11), default=10); ap.add_argument("--module")
    a = ap.parse_args()
    os.makedirs(a.work)                                                    # refuses an existing directory
    s, old, uni = os.path.join(a.work, "sample"), os.path.join(a.work, "old.json"), os.path.join(a.work, "unified.json")
    make(s, a.seed, a.ft)
    if a.ft == 10:
        runs = (([os.path.join(a.old, "code10", "run.py"), "--sample", s, "--out", old], "old.log"), ([os.path.join(REPLAY, "ft10_replay.py"), "--sample", s, "--out", uni, "--old", a.old], "unified.log"))
    else:
        go = lambda w: ["--module", a.module, "--work", os.path.join(a.work, w)]  # noqa: E731
        runs = (([os.path.join(a.old, "code8", "run.py"), "--sample", s, "--out", old] + go("work_old"), "old.log"),
                ([os.path.join(REPLAY, "ft11_replay.py"), "--sample", s, "--out", uni, "--old", a.old] + go("work_unified"), "unified.log"))
    for cmd, log in runs:
        with open(os.path.join(a.work, log), "w") as f:
            subprocess.run([sys.executable, "-B"] + cmd + ["--procs", a.procs], stdout=f, stderr=subprocess.STDOUT, check=True)
    h = [hashlib.sha256(open(x, "rb").read()).hexdigest() for x in (old, uni)]
    u = json.load(open(uni + ".unified.json"))
    print("old result.json %s\nunified result.json %s\nper arm: %s" % (h[0], h[1], {k: (v["used"], v["by_role"]) for k, v in u["arms"].items()}))
    print("RESULT: %s" % ("byte-equal" if h[0] == h[1] else "DIFFERENT"))
    sys.exit(0 if h[0] == h[1] else 1)


if __name__ == "__main__":
    main()
