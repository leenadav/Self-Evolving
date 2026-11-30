import os, subprocess, sys
sys.path.insert(0, "/tmp/wt_e1/research/rnd/acq1")
import run_dev as RD
GEN = "/tmp/wt_gen6875/research/engineering/m3_generator"
for s in (12, 13, 14):
    for c in ("E1", "E2", "E3", "E4", "E5"):
        for st in (1, 2, 3):
            for i in (3, 8):
                b = "/tmp/bv11/s%d/%s-s%d-i%d" % (s, c, st, i)
                if os.path.isdir(b):
                    continue
                subprocess.run([sys.executable, "-B", os.path.join(GEN, "discover.py"), "--condition", c, "--stage", str(st), "--index", str(i), "--seed", str(s), "--beta", repr(RD.beta_for(c, st, i, s)),
                                "--traffic-n", "2000", "--with-labels", "--relabel-share", "1.0", "--n-labels", "128", "--out", b], check=True, stdout=subprocess.DEVNULL)
print("GEN_DONE")
