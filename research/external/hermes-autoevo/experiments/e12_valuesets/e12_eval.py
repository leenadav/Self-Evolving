#!/usr/bin/env python3
"""E12: value-set vocabulary (Q4b). See PREREG.md (frozen, commit 0e1cd52). Stdlib only, deterministic."""
import sys, json, math, collections, pathlib, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "e11_units"))
import e11_eval as E

LOG2 = math.log2


def pc(x):
    return bin(x).count("1")


def gamma(d):
    return 2 * int(LOG2(d + 1)) + 1


def exc(k):
    return gamma(k) + E.lcomb(256, k)


def mask(vals):
    m = 0
    for v in vals:
        m |= 1 << v
    return m


def load():
    """family -> list of fixtures; fixture = list of S masks in offset order. Also non-S param bits, offsets."""
    fx = collections.defaultdict(dict); fam = {}
    for line in open(E.R / "e1_probe.jsonl"):
        r = json.loads(line); p = r["base"].split("|")[1]; acc = set()
        for k, bm in r["outcomes"].items():
            a, q, _ = k.split("|", 2)
            if a == "identified" and q == p:
                acc |= E.bits(bm)
        t, pb, _ = E.tokenize(acc, r["orig"])
        fx[r["id"]][r["off"]] = (t, pb, mask(acc)); fam[r["id"]] = r["family"]
    S = collections.defaultdict(list); nonS = collections.Counter(); offs = collections.Counter()
    Xbits = collections.Counter()
    for i in sorted(fx):
        f = fam[i]; seq = []
        for o in sorted(fx[i]):
            t, pb, m = fx[i][o]; offs[f] += 1
            if t == "S":
                seq.append(m); Xbits[f] += pb
            else:
                nonS[f] += pb
        S[f].append(seq)
    return S, nonS, offs, Xbits


def hand_vocab():
    R = lambda a, b: set(range(a, b + 1))
    cls = [set(), R(0, 255), R(0x20, 0x7E), R(0x30, 0x39), R(0x41, 0x5A), R(0x61, 0x7A),
           R(0x41, 0x5A) | R(0x61, 0x7A), R(0x30, 0x39) | R(0x41, 0x5A) | R(0x61, 0x7A),
           R(0x30, 0x39) | R(0x41, 0x46) | R(0x61, 0x66), {9, 10, 13, 32}, R(0, 0x7F), R(0x80, 0xFF),
           set(range(0, 256, 2)), set(range(1, 256, 2)), set(range(0, 256, 4)), {1 << k for k in range(8)},
           {0} | {1 << k for k in range(8)}] + [R(0, 2 ** k - 1) for k in range(1, 8)]
    full = (1 << 256) - 1
    ms = set()
    for c in cls:
        m = mask(c); ms.add(m); ms.add(full ^ m)
    return {m: 1.0 / len(ms) for m in ms}


def learned_vocab(S, fams, perm=None):
    fc = collections.Counter()
    for g in fams:
        seen = set()
        for seq in S[g]:
            for m in seq:
                if perm is not None:
                    m = mask(perm[v] for v in range(256) if (m >> v) & 1)
                seen.add(m)
        for m in seen:
            fc[m] += 1
    tot = sum(fc.values())
    return {m: c / tot for m, c in fc.items()}, fc


def vocab_desc_bits(fc):
    return sum(9 + E.lcomb(256, pc(m)) + gamma(c) for m, c in fc.items())


def code_fixture(seq, vocab, nmodes, use_cache=True):
    bits = 0.0; cache = []
    vlist = [(m, -LOG2(p)) for m, p in vocab.items()] if vocab else []
    for A in seq:
        n = pc(A)
        best = 8 + E.lcomb(255, n - 1)
        if use_cache and cache:
            cb = LOG2(len(cache))
            for V in cache:
                c = cb + exc(pc(A ^ V))
                if c < best:
                    best = c
        for V, vb in vlist:
            if vb >= best:
                continue
            c = vb + exc(pc(A ^ V))
            if c < best:
                best = c
        bits += best + LOG2(nmodes)
        cache.append(A)
    return bits


def main():
    S, nonS, offs, Xbits = load()
    fams = sorted(S)
    sf = [f for f in fams if any(S[f])]
    H = hand_vocab()
    e11x = json.load(open(E.R / "e11_explore.json"))["per_family"]
    e11u = json.load(open(E.R / "e11_units.json"))["families"]
    rng = random.Random(12)
    perm = list(range(256)); rng.shuffle(perm)
    res = {}; desc = []
    for f in sf:
        train = [g for g in fams if g != f]
        L, fc = learned_vocab(S, train); desc.append(vocab_desc_bits(fc))
        Wp, _ = learned_vocab(S, train, perm)
        src = rng.choice([g for g in train if any(S[g])])
        Wf, _ = learned_vocab(S, [src])
        LH = collections.Counter()
        for m, p in L.items():
            LH[m] += 0.5 * p
        for m, p in H.items():
            LH[m] += 0.5 * p
        arms = {"X": (None, 1, False), "A0": (None, 2, True), "H": (H, 3, True), "L": (L, 3, True),
                "LH": (dict(LH), 3, True), "W-perm": (Wp, 3, True), "W-fam": (Wf, 3, True)}
        nS = sum(len(s) for s in S[f])
        row = {"nS": nS, "Wfam_src": src}
        for a, (v, nm, uc) in arms.items():
            b = sum(code_fixture(seq, v, nm, uc) for seq in S[f])
            row[a + "_sum"] = b; row[a] = b / nS
        assert abs(row["X_sum"] - Xbits[f]) < 1e-6, (f, row["X_sum"], Xbits[f])
        res[f] = row
        print(f, nS, {a: round(row[a], 1) for a in arms}, flush=True)
    arms = ["X", "A0", "H", "L", "LH", "W-perm", "W-fam"]
    macro = {a: sum(res[f][a] for f in sf) / len(sf) for a in arms}
    # totals per offset over all 32 families
    tot = {}
    for a in arms:
        vals = []
        for f in fams:
            sb = res[f][a + "_sum"] if f in res else 0.0
            vals.append(e11x[f]["U1run4"] + (nonS[f] + sb) / offs[f])
        tot[a] = sum(vals) / len(vals)
    tot["D_lzma"] = sum(e11u[f]["D_total"] for f in fams) / len(fams)
    out = {"macro_S_bits_per_S": macro, "total_bits_per_off": tot, "n_S_families": len(sf),
           "L_vocab_desc_bits_mean": sum(desc) / len(desc), "per_family": res}
    json.dump(out, open(E.R / "e12_valuesets.json", "w"), indent=1)
    print("macro S bits/S", {a: round(v, 2) for a, v in macro.items()})
    print("total bits/off", {a: round(v, 3) for a, v in tot.items()})


if __name__ == "__main__":
    main()
