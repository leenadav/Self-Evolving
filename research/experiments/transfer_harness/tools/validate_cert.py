#!/usr/bin/env python3
"""Validate the E certificate (ecert.prob_for_length) by brute force and Monte Carlo (F-7 condition 3).

Validation tool only: uses numpy for an INDEPENDENT vectorised acceptance function. The harness itself stays
stdlib. Steps: (1) cross-check the vectorised accept against the shipped python accept on random and on
constructed-positive strings; (2) brute force: every byte string of length 1, 2, 3 for small models; (3) Monte
Carlo: >= 1e7 uniform random strings per sampled template at its worst-case length, plus other lengths.
usage: validate_cert.py OUT_JSON [N]
"""
import json
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from transferx import ecert  # noqa: E402


def _int(arr, pos, w, endian):
    """Value of w bytes at per-row positions pos (pos+w must be <= L, caller masks)."""
    v = np.zeros(arr.shape[0], dtype=np.int64)
    rows = np.arange(arr.shape[0])
    for i in range(w):
        idx = np.minimum(pos + (i if endian == "big" else w - 1 - i), arr.shape[1] - 1)
        v = v * 256 + arr[rows, idx].astype(np.int64)
    return v


def accept_np(model, arr):
    N, L = arr.shape
    ok = np.ones(N, dtype=bool)
    o = 0
    for s in model["segs"]:
        k = s[0]
        if k == "C":
            if o + len(s[1]) > L:
                return np.zeros(N, dtype=bool)
            for i, b in enumerate(s[1]):
                ok &= arr[:, o + i] == b
            o += len(s[1])
        elif k == "V":
            o += s[1]
            if o > L:
                return np.zeros(N, dtype=bool)
        elif k == "E1":
            _, w, e, u, a, d = s
            if o + w > L:
                return np.zeros(N, dtype=bool)
            rem = (L - o - w) if a == "end" else L
            if rem % u:
                return np.zeros(N, dtype=bool)
            ok &= _int(arr, np.full(N, o), w, e) == rem // u + d
            o += w
        elif k == "E3":
            res = np.zeros(N, dtype=bool)
            for nb in range(1, 5):
                if o + nb > L:
                    continue
                v = np.zeros(N, dtype=np.int64)
                cont = np.ones(N, dtype=bool)
                for i in range(nb):
                    b = arr[:, o + i].astype(np.int64)
                    last = i == nb - 1
                    cont &= ((b & 0x80) == 0) if last else ((b & 0x80) != 0)
                    v |= (b & 0x7F) << (7 * i)
                if nb > 1:
                    cont &= (arr[:, o + nb - 1] & 0x7F) != 0      # canonical
                res |= cont & (v == (L - o - nb) + s[1])
            return ok & res
        elif k == "E4":
            _, cw, e, kk, t, trailer = s
            if o + cw + t > L:
                return np.zeros(N, dtype=bool)
            rem = L - o - cw - t
            if rem % kk:
                return np.zeros(N, dtype=bool)
            ok &= _int(arr, np.full(N, o), cw, e) == rem // kk
            for i, b in enumerate(trailer):
                ok &= arr[:, L - t + i] == b
            return ok
        elif k == "E2":
            _, tw, lw, e, wh = s
            pos = np.full(N, o)
            alive = np.ones(N, dtype=bool)
            done = np.zeros(N, dtype=bool)
            hdr = tw + lw
            for c in range(ecert.MAX_ELEMS):
                active = alive & ~done
                if not active.any():
                    break
                fits = pos + hdr <= L
                v = _int(arr, np.minimum(pos + tw, L - lw), lw, e)
                size = (hdr + v) if not wh else v
                bad = active & (~fits | (wh & (size < hdr)))
                alive &= ~bad
                newpos = np.where(active & ~bad, pos + size, pos)
                alive &= ~(active & ~bad & (newpos > L))
                pos = np.where(active & alive, newpos, pos)
                done |= active & alive & (pos == L)
            return ok & done
    return ok & (o <= L)


def models():
    M = []
    for w, e in ((1, "big"), (2, "big"), (2, "little")):
        for u in (1, 2):
            for a in ("end", "start"):
                for d in (0, 1, -2):
                    M.append({"segs": [("E1", w, e, u, a, d)]})
    M.append({"segs": [("C", b"\x01"), ("E1", 1, "big", 1, "end", 0)]})
    M.append({"segs": [("E1", 1, "big", 1, "end", 0), ("E1", 1, "big", 1, "start", -1)]})
    for cw, kk, t in ((1, 1, 0), (1, 2, 0), (1, 1, 1), (2, 1, 0)):
        M.append({"segs": [("E4", cw, "big", kk, t, b"\x00" * t)]})
    M.append({"segs": [("E3", 0)]})
    M.append({"segs": [("E3", 1)]})
    M.append({"segs": [("V", 1), ("E3", 0)]})
    for wh in (False, True):
        M.append({"segs": [("E2", 1, 1, "big", wh)]})
    return M


def cross_check(rng_np, rng):
    bad = 0
    n_pos = 0
    pool = models() + [
        {"segs": [("C", b"\xca\xfe"), ("E1", 2, "big", 1, "end", 0)]},
        {"segs": [("V", 2), ("E2", 1, 2, "big", False)]},
        {"segs": [("E2", 2, 1, "little", True)]},
        {"segs": [("E4", 2, "big", 4, 2, b"\xaa\xbb")]},
        {"segs": [("C", b"\x07"), ("E3", -1)]},
    ]
    for model in pool:
        for L in (3, 4, 5, 6, 8, 12, 20, 40):
            arr = rng_np.integers(0, 256, size=(2000, L), dtype=np.uint8)
            # construct positives for some models by fixing fields, to exercise the accept branch
            arr = _construct(model, arr, L, rng)
            a = accept_np(model, arr)
            b = np.array([ecert.accepts(model, bytes(r)) for r in arr])
            n_pos += int(a.sum())
            bad += int((a != b).sum())
    return {"mismatches": bad, "positives_checked": n_pos, "strings": 2000 * 8 * len(pool)}


def _construct(model, arr, L, rng):
    """Overwrite fields so that a share of rows is accepted (tests the accept branch of both implementations)."""
    arr = arr.copy()
    half = arr.shape[0] // 2
    o = 0
    for s in model["segs"]:
        k = s[0]
        if k == "C":
            if o + len(s[1]) <= L:
                arr[:half, o:o + len(s[1])] = np.frombuffer(s[1], dtype=np.uint8)
            o += len(s[1])
        elif k == "V":
            o += s[1]
        elif k == "E1":
            _, w, e, u, a, d = s
            if o + w <= L:
                rem = (L - o - w) if a == "end" else L
                if rem % u == 0:
                    v = rem // u + d
                    if 0 <= v < 256 ** w:
                        arr[:half, o:o + w] = np.frombuffer(v.to_bytes(w, e), dtype=np.uint8)
            o += w
        elif k == "E4":
            _, cw, e, kk, t, trailer = s
            rem = L - o - cw - t
            if rem >= 0 and rem % kk == 0 and rem // kk < 256 ** cw:
                arr[:half, o:o + cw] = np.frombuffer((rem // kk).to_bytes(cw, e), dtype=np.uint8)
                if t:
                    arr[:half, L - t:] = np.frombuffer(trailer, dtype=np.uint8)
            return arr
        elif k == "E3":
            for nb in range(1, 5):
                rem = L - o - nb
                v = rem + s[1]
                if rem >= 0 and v >= 0 and ecert.varint_bytes(v) == nb:
                    bs = bytearray()
                    x = v
                    for i in range(nb):
                        b = x & 0x7F
                        x >>= 7
                        bs.append(b | (0x80 if i < nb - 1 else 0))
                    arr[:half, o:o + nb] = np.frombuffer(bytes(bs), dtype=np.uint8)
                    break
            return arr
        elif k == "E2":
            _, tw, lw, e, wh = s
            # one element covering the rest: length = rest of value
            rest = L - o
            vlen = (rest - tw - lw) if not wh else rest
            if vlen >= 0 and vlen < 256 ** lw:
                arr[:half, o + tw:o + tw + lw] = np.frombuffer(vlen.to_bytes(lw, e), dtype=np.uint8)
            return arr
    return arr


def brute_force():
    out = []
    for model in models():
        for L in (1, 2, 3):
            if ecert.min_length(model) > L:
                continue
            idx = np.arange(256 ** L, dtype=np.int64)
            arr = np.zeros((idx.size, L), dtype=np.uint8)
            for i in range(L):
                arr[:, i] = (idx >> (8 * (L - 1 - i))) & 0xFF
            got = int(accept_np(model, arr).sum())
            exp = ecert.prob_for_length(model, L) * 256 ** L
            out.append({"model": repr(model["segs"]), "L": L, "enumerated": got, "formula": exp,
                        "ok": abs(got - exp) < 1e-6})
    return out


def monte_carlo(model, L, N, rng_np):
    p = ecert.prob_for_length(model, L)
    hits = 0
    chunk = 1_000_000
    done = 0
    while done < N:
        n = min(chunk, N - done)
        arr = rng_np.integers(0, 256, size=(n, L), dtype=np.uint8)
        hits += int(accept_np(model, arr).sum())
        done += n
    mean = N * p
    sd = math.sqrt(N * p * (1 - p))
    return {"L": L, "N": N, "p_formula": p, "hits": hits, "expected": mean,
            "z": (hits - mean) / sd if sd > 0 else (0.0 if hits == 0 else float("inf"))}


def main():
    out = sys.argv[1]
    N = int(sys.argv[2]) if len(sys.argv) > 2 else 10_000_000
    rng_np = np.random.default_rng(20261128)
    rng = random.Random(20261128)
    res = {"cross_check": cross_check(rng_np, rng)}
    print("cross-check:", res["cross_check"])
    bf = brute_force()
    res["brute_force"] = bf
    print("brute force: %d cases, all ok = %s" % (len(bf), all(b["ok"] for b in bf)))
    tmpl = [
        {"segs": [("E2", 1, 1, "big", False)]},                       # TLV, 1-byte tag and length
        {"segs": [("E2", 1, 2, "big", True)]},
        {"segs": [("C", b"\x30"), ("E2", 1, 1, "big", False)]},
        {"segs": [("V", 2), ("E2", 2, 2, "little", False)]},
        {"segs": [("E1", 1, "big", 1, "end", 0)]},                    # high-p E1 (resolution)
        {"segs": [("E1", 2, "big", 1, "end", 0)]},
        {"segs": [("C", b"\x00\x00"), ("E1", 2, "big", 1, "end", -2)]},
        {"segs": [("E1", 2, "little", 4, "start", 3), ("V", 4)]},
        {"segs": [("E4", 1, "big", 1, 0, b"")]},
        {"segs": [("E4", 1, "big", 8, 1, b"\x00")]},
        {"segs": [("E3", 0)]},
        {"segs": [("C", b"\x01"), ("E3", 2)]},
    ]
    mc = []
    for model in tmpl:
        pm, Lstar = ecert.accept_prob_max(model)
        r = monte_carlo(model, Lstar, N, rng_np)
        r["model"] = repr(model["segs"])
        r["role"] = "worst-case length"
        mc.append(r)
        print("MC %-60s L*=%d p=%.3e hits=%d expected=%.1f z=%+.2f" % (r["model"][:60], Lstar, r["p_formula"], r["hits"], r["expected"], r["z"]))
        for L in (max(ecert.min_length(model), 6) + 3, 64):
            r2 = monte_carlo(model, L, 1_000_000, rng_np)
            r2["model"] = repr(model["segs"])
            r2["role"] = "other length"
            mc.append(r2)
    res["monte_carlo"] = mc
    res["summary"] = {
        "cross_check_mismatches": res["cross_check"]["mismatches"],
        "brute_force_all_ok": all(b["ok"] for b in bf),
        "mc_templates": len(tmpl), "mc_N_per_template_at_worst_case_length": N,
        "mc_max_abs_z_worst_case": max(abs(r["z"]) for r in mc if r["role"] == "worst-case length"),
        "mc_max_abs_z_other": max(abs(r["z"]) for r in mc if r["role"] == "other length"),
    }
    json.dump(res, open(out, "w"), indent=1, sort_keys=True)
    print(res["summary"])


if __name__ == "__main__":
    main()
