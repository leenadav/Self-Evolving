"""End-to-end calls test runner (Q-M-27 E2E): ACQ-1's arms plus the learned-order arms, each against its own capped,
logged loopback oracle, then the frozen-A0 P arm. Key-free; the key holder scores the output with acq1/score.py.

  python3 -B run_e2e.py --seeds 15,16,17 --out DIR [--no-p]

Per task DIR/s<seed>/<task>/ holds bundle/ (its .hidden key is moved to DIR/keys_for_key_holder/ unread, or deleted
with --drop-keys), <arm>.json and <arm>.calls.jsonl for each planner arm, and P.json with pwork/ for P. The manifest
DIR/manifest.json lists every file with its sha256."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
QM = os.path.dirname(HERE)
ACQ = os.path.join(os.path.dirname(QM), "acq1")
sys.path[:0] = [ACQ, QM, HERE]
import planner as PL  # noqa: E402
import run_dev as RD  # noqa: E402
import planner_learned as PLL  # noqa: E402

CAP = 64
FORBIDDEN = {11, 12, 13, 14}  # ACQ-1's evaluation seed and Q-M-27's test seeds


def arms():
    def wl(name):
        with open(os.path.join(HERE, name)) as f:
            return json.load(f)["w"]
    learned, nomass, notraffic = wl("weights_learned.json"), wl("weights_nomass.json"), wl("weights_notraffic.json")
    return [("A-learned", lambda b, p: PLL.run(b, p, CAP, learned, "A-learned")),
            ("A-nomass", lambda b, p: PLL.run(b, p, CAP, nomass, "A-nomass")),
            ("A-notraffic", lambda b, p: PLL.run(b, p, CAP, notraffic, "A-notraffic")),  # amendment A1
            ("A-pool-site", lambda b, p: PL.run(b, p, CAP, "pool", 0, "site")),
            ("A-rand-site", lambda b, p: PL.run(b, p, CAP, "rand", 0, "site"))]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-p", action="store_true")
    ap.add_argument("--drop-keys", action="store_true")
    a = ap.parse_args(argv)
    seeds = [int(x) for x in a.seeds.split(",")]
    if FORBIDDEN & set(seeds):
        sys.exit("seeds 11 to 14 are used elsewhere")
    gen = RD.GEN
    for s in seeds:
        for c, st, i in RD.tasks(s):
            d = os.path.join(a.out, "s%d" % s, "%s-s%d-i%d" % (c, st, i))
            b = os.path.join(d, "bundle")
            if not os.path.isdir(b):
                subprocess.run([sys.executable, "-B", os.path.join(gen, "discover.py"), "--condition", c, "--stage",
                                str(st), "--index", str(i), "--seed", str(s), "--beta", repr(RD.beta_for(c, st, i, s)),
                                "--traffic-n", "2000", "--with-labels", "--relabel-share", "1.0", "--n-labels", "128",
                                "--out", b], check=True, stdout=subprocess.DEVNULL)
                h = b + ".hidden"
                if a.drop_keys:
                    shutil.rmtree(h)
                else:
                    kd = os.path.join(a.out, "keys_for_key_holder", "s%d" % s)
                    os.makedirs(kd, exist_ok=True)
                    shutil.move(h, os.path.join(kd, os.path.basename(d) + ".hidden"))
            for name, fn in arms():
                rp = os.path.join(d, name + ".json")
                if os.path.exists(rp):
                    continue
                log = os.path.join(d, name + ".calls.jsonl")
                if os.path.exists(log):
                    os.remove(log)
                rep = RD.with_oracle(c, st, i, s, CAP, log, lambda port: fn(b, port), gen, 1.0)
                with open(rp, "w") as f:
                    json.dump(rep, f, indent=1, sort_keys=True)
            if not a.no_p and not os.path.exists(os.path.join(d, "P.json")):
                subprocess.run([sys.executable, "-B", os.path.join(ACQ, "passive_a0.py"), "--bundle", b, "--work",
                                os.path.join(d, "pwork"), "--out", os.path.join(d, "P.json")], check=True)
            print(d, flush=True)
    man = {}
    for root, _, files in os.walk(a.out):
        if "keys_for_key_holder" in root:
            continue
        for fn in files:
            p = os.path.join(root, fn)
            with open(p, "rb") as f:
                man[os.path.relpath(p, a.out)] = hashlib.sha256(f.read()).hexdigest()
    with open(os.path.join(a.out, "manifest.json"), "w") as f:
        json.dump(man, f, indent=0, sort_keys=True)


if __name__ == "__main__":
    main()
