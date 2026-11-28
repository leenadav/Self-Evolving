"""Parts 1-2 of the falsifier's C4 check. usage: python3 -I my_c4.py PATH_TO_transfer_harness  (needs numpy)"""
import itertools, json, math, os, random, sys
import numpy as np
H = sys.argv[1]
sys.path.insert(0, H)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transferx import learner
from c4lib import match, width

grid = [0, 1, 2, 100, 254, 255]
slots = [("C", bytes([b])) for b in (0, 1, 128, 255)] + [("R", lo, hi) for lo in grid for hi in grid if lo <= hi] \
        + [("V", 1)] + [("L", 1, e, d) for e in ("big", "little") for d in (-2, -1, 0, 1, 2)]
bad = []; cnt = 0; tight = 0
arrs = {Ln: np.indices((256,) * Ln, dtype=np.uint8).reshape(Ln, -1).T for Ln in (1, 2)}
for k in (1, 2):
    for segs in itertools.product(slots, repeat=k):
        segs = list(segs); w = width(segs)
        b = learner.uniform_bits({"segs": segs})
        for Ln in (1, 2):
            if Ln < w: continue
            acc = int(match(segs, arrs[Ln]).sum()); p = acc / 256 ** Ln
            cnt += 1; tight += abs(p - 2 ** -b) < 1e-15
            if p > 2 ** -b * (1 + 1e-12): bad.append((segs, Ln, p, 2 ** -b))
print("part1 models x lengths", cnt, "violations", len(bad), "tight", tight)
rng = random.Random(7)
A3 = np.indices((256,) * 3, dtype=np.uint8).reshape(3, -1).T
bad3 = []; c3 = 0
for _ in range(250):
    segs = [rng.choice(slots) for _ in range(3)]
    if width(segs) > 3: continue
    p = match(segs, A3).sum() / 256 ** 3; b = learner.uniform_bits({"segs": segs}); c3 += 1
    if p > 2 ** -b * (1 + 1e-12): bad3.append((segs, p, 2 ** -b))
print("part2 sampled models at L=3", c3, "violations", len(bad3))
