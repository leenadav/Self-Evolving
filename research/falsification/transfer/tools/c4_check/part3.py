"""Part 3: models actually returned by the learner under v4b/v4c. usage: python3 -I part3.py PATH_TO_transfer_harness CASES_JSON"""
import json, math, os, random, sys
import numpy as np
H = sys.argv[1]; sys.path.insert(0, H)
from transferx import learner, kb as K, data
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c4lib import match, width
rng = random.Random(11)
fam = data.load_families(sys.argv[2])
print("families", sorted(fam))
models = []
for tag in ("v4b", "v4c"):
    learner.SET_RULE = "v2c"; learner.set_variant(tag)
    for name, msgs in fam.items():
        for n in (2, 3, 4, 6):
            for _ in range(40):
                smp = rng.sample(msgs, n)
                m, st = learner.learn(smp, K.KB())
                models.append((tag, name, n, m, st))
    for _ in range(400):    # synthetic low-entropy samples to force RANGE segments
        n = rng.choice([4, 6, 8]); ell = 24
        base = [rng.randrange(256) for _ in range(ell)]
        sp = [rng.choice([0, 0, 0, 2, 5, 20, 60]) for _ in range(ell)]
        smp = [bytes(min(255, max(0, base[i] + rng.randint(0, sp[i]))) for i in range(ell)) for _ in range(n)]
        m, st = learner.learn(smp, K.KB())
        models.append((tag, "synthetic", n, m, st))
tot = sum(1 for x in models if x[3]); withR = [x for x in models if x[3] and any(s[0] == "R" for s in x[3]["segs"])]
print("learned models", tot, "with RANGE", len(withR), "abstained", len(models) - tot)
bad = []; mc_rows = []
nprng = np.random.default_rng(5)
for tag, name, n, m, st in withR:
    segs = m["segs"]
    if width(segs) != m["ell"]: bad.append(("tiling", tag, name, n, segs)); continue
    b = learner.uniform_bits(m)
    prod = 1.0
    for s in segs:
        if s[0] == "R":
            prod *= sum(1 for v in range(256) if s[1] <= v <= s[2]) / 256
        elif s[0] == "C":
            prod *= 256.0 ** -len(s[1])
        elif s[0] == "L":
            prod *= 256.0 ** -s[1]
    if prod > 2 ** -b * (1 + 1e-12): bad.append(("bits", tag, name, n, segs, prod, 2 ** -b))
    if b < learner.CERT_BITS: bad.append(("below_cert", tag, name, n, b))
    arr = nprng.integers(0, 256, size=(2_000_000, m["ell"] + 2), dtype=np.uint8)
    mc_rows.append(int(match(segs, arr).sum()))
print("RANGE-bearing certified models checked", len(withR), "failures", len(bad))
print("MC acceptances over 2e6 uniform strings each: max", max(mc_rows) if mc_rows else None, "(bound 1e-3*2e6 = 2000)")
print("min bits of checked models", min(learner.uniform_bits(x[3]) for x in withR) if withR else None)
mis = 0; ch = 0
for tag, name, n, m, st in withR[:300]:
    for _ in range(50):
        L = m["ell"] + rng.randint(0, 2)
        s = bytes(rng.randrange(256) for _ in range(L))
        ch += 1; mis += learner.accepts(m, s) != bool(match(m["segs"], np.frombuffer(s, np.uint8).reshape(1, -1))[0])
print("accept cross-check", ch, "mismatches", mis)
