#!/usr/bin/env python3
"""Validate the RANGE certificate contribution (F-10 condition C4) by brute force and Monte Carlo.

Claim under test: for a model with segments C, R (byte range lo..hi), V and L (one length field), the probability
that a uniform random byte string of ANY length L is accepted is <= 2**-uniform_bits(model), where an R segment
contributes 8 - log2(hi - lo + 1) bits (learner.uniform_bits).
The acceptance function here is an INDEPENDENT numpy implementation (not learner.accepts); step 1 cross-checks the
two on random and constructed-positive strings. Step 2: every byte string of length 1..3 for small models,
including clipping at 0 and 255 and adjacent R/R and R/C segments. Step 3: Monte Carlo >= N (default 1e7) uniform
strings per sampled model at its worst-case length. numpy is used by this validation tool only.
usage: validate_range_cert.py OUT_JSON [N]
"""
import itertools
import json
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from transferx import learner  # noqa: E402


def accept_np(model, arr):
    N, Ln = arr.shape
    ok = np.ones(N, dtype=bool)
    o = 0
    for s in model["segs"]:
        k = s[0]
        if k == "C":
            if o + len(s[1]) > Ln:
                return np.zeros(N, dtype=bool)
            for i, b in enumerate(s[1]):
                ok &= arr[:, o + i] == b
            o += len(s[1])
        elif k == "R":
            if o + 1 > Ln:
                return np.zeros(N, dtype=bool)
            c = arr[:, o].astype(np.int64)
            ok &= (c >= s[1]) & (c <= s[2])
            o += 1
        elif k == "V":
            o += s[1]
            if o > Ln:
                return np.zeros(N, dtype=bool)
        elif k == "L":
            w, e, d = s[1], s[2], s[3]
            if o + w > Ln:
                return np.zeros(N, dtype=bool)
            v = np.zeros(N, dtype=np.int64)
            for i in range(w):
                idx = o + (i if e == "big" else w - 1 - i)
                v = v * 256 + arr[:, idx].astype(np.int64)
            ok &= v == (Ln - o - w + d)
            o += w
        elif k == "S":
            if o + 1 > Ln:
                return np.zeros(N, dtype=bool)
            ok &= np.isin(arr[:, o], list(s[1]))
            o += 1
    return ok


def min_len(model):
    o = 0
    for s in model["segs"]:
        o += {"C": lambda: len(s[1]), "R": lambda: 1, "S": lambda: 1, "V": lambda: s[1], "L": lambda: s[1]}[s[0]]()
    return o


def small_models():
    M = []
    for lo, hi in ((0, 0), (0, 5), (250, 255), (255, 255), (10, 200), (0, 255), (7, 8)):
        M.append({"segs": [("R", lo, hi)]})
    M.append({"segs": [("R", 0, 9), ("R", 250, 255)]})
    M.append({"segs": [("R", 3, 9), ("C", b"\x05")]})
    M.append({"segs": [("C", b"\x05"), ("R", 0, 40)]})
    M.append({"segs": [("R", 2, 4), ("V", 1)]})
    M.append({"segs": [("L", 1, "big", 0), ("R", 0, 15)]})
    M.append({"segs": [("R", 0, 15), ("L", 1, "big", -1)]})
    M.append({"segs": [("R", 0, 255), ("R", 0, 255), ("R", 0, 255)]})
    return _with_ell(M)


def bits(model):
    return learner.uniform_bits(model)


def _with_ell(models):
    for m in models:
        m["ell"] = min_len(m)
    return models


def brute(model, Ln):
    """Exact acceptance count over all 256**Ln strings (Ln <= 3), chunked."""
    total = 0
    if Ln == 1:
        arr = np.arange(256, dtype=np.uint8).reshape(-1, 1)
        return int(accept_np(model, arr).sum()), 256
    first = np.arange(256, dtype=np.uint8)
    rest = np.array(list(itertools.product(range(256), repeat=Ln - 1)), dtype=np.uint8)
    for f in first:
        arr = np.concatenate([np.full((rest.shape[0], 1), f, dtype=np.uint8), rest], axis=1)
        total += int(accept_np(model, arr).sum())
    return total, 256 ** Ln


def main():
    out_path = sys.argv[1]
    N = int(float(sys.argv[2])) if len(sys.argv) > 2 else 10 ** 7
    rng = np.random.default_rng(20261128)
    res = {"claim": "P_uniform(accept at length L) <= 2**-uniform_bits(model)", "N_mc": N}
    # step 1: cross-check numpy accept vs learner.accepts
    r = random.Random(5)
    mism = 0
    checked = 0
    for model in small_models():
        ml = min_len(model)
        for _ in range(3000):
            Ln = ml + r.randrange(0, 3)
            if r.random() < 0.5:
                m = bytes(r.randrange(256) for _ in range(Ln))
            else:    # constructed-positive attempt: bytes drawn near the model's constraints
                m = bytearray(r.randrange(256) for _ in range(Ln))
                o = 0
                for s in model["segs"]:
                    if s[0] == "R":
                        m[o] = r.randint(s[1], s[2]); o += 1
                    elif s[0] == "C":
                        m[o:o + len(s[1])] = s[1]; o += len(s[1])
                    elif s[0] == "V":
                        o += s[1]
                    elif s[0] == "L":
                        v = (Ln - o - s[1] + s[3]) % (256 ** s[1])
                        m[o:o + s[1]] = v.to_bytes(s[1], s[2]); o += s[1]
                m = bytes(m)
            a = learner.accepts(model, m)
            b = bool(accept_np(model, np.frombuffer(m, dtype=np.uint8).reshape(1, -1))[0])
            checked += 1
            mism += a != b
    res["cross_check"] = {"checked": checked, "mismatches": mism}
    # step 2: brute force lengths 1..3
    bf = []
    worst = 0.0
    for model in small_models():
        b = bits(model)
        for Ln in (1, 2, 3):
            if Ln < min_len(model):
                continue
            acc, tot = brute(model, Ln)
            p = acc / tot
            bound = 2.0 ** -b
            bf.append({"segs": repr(model["segs"]), "L": Ln, "accepted": acc, "total": tot, "p": p, "bound": bound,
                       "ok": p <= bound * (1 + 1e-12)})
    res["brute_force"] = bf
    res["brute_force_all_ok"] = all(x["ok"] for x in bf)
    # step 3: Monte Carlo on larger models, incl. those the learner fits (v4b) at lengths ell..ell+3
    mc = []
    models = [
        {"segs": [("C", b"\x16\x03"), ("R", 0, 3), ("L", 2, "big", 0), ("V", 2)]},
        {"segs": [("C", b"\x00"), ("R", 60, 130), ("R", 0, 31), ("V", 3)]},
        {"segs": [("R", 0, 0), ("R", 255, 255), ("R", 100, 103), ("R", 0, 7), ("C", b"\xff")]},
    ]
    for model in _with_ell(models):
        b = bits(model)
        for Ln in range(min_len(model), min_len(model) + 3):
            acc = 0
            chunk = 10 ** 6
            for _ in range(max(1, N // chunk)):
                arr = rng.integers(0, 256, size=(chunk, Ln), dtype=np.uint8)
                acc += int(accept_np(model, arr).sum())
            tot = max(1, N // chunk) * chunk
            p = acc / tot
            bound = 2.0 ** -b
            se = math.sqrt(max(bound, 1e-12) / tot)
            mc.append({"segs": repr(model["segs"]), "L": Ln, "accepted": acc, "n": tot, "p_hat": p, "bound": bound,
                       "ok": p <= bound + 4 * se})
    res["monte_carlo"] = mc
    res["monte_carlo_all_ok"] = all(x["ok"] for x in mc)
    res["pass"] = res["cross_check"]["mismatches"] == 0 and res["brute_force_all_ok"] and res["monte_carlo_all_ok"]
    json.dump(res, open(out_path, "w"), indent=1)
    print("cross-check mismatches", mism, "of", checked, "| brute force ok", res["brute_force_all_ok"],
          "| monte carlo ok", res["monte_carlo_all_ok"], "| PASS" if res["pass"] else "| FAIL")
    sys.exit(0 if res["pass"] else 1)


if __name__ == "__main__":
    main()
