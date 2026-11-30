"""M3 generator: engine models, source rendering (4 layouts x 4 dispatch styles x 3 naming styles), input encoders and samplers.
An engine model is a plain dict; render(model) gives the Python source of a module with classify(data) -> label or None."""
from m3_common import (rng_for, vocabulary, vocab_part, part_words, family_part, SOURCE_KEYS, NEW_KEYS, PARITY_KEYS, parity_combos)

SHAPE_POOL = (3, 4, 5, 7, 8)
NEW_POOL = (9, 10, 11, 12)


def _words(part, rng, n):
    pool = part_words(part)
    rng.shuffle(pool)
    return pool[:n]


def _n_pass(g, n):
    k = g["key"]
    if k == 3:
        return g["lo"] <= n <= g["hi"]
    if k == 8:
        return n <= g["max"]
    if k == 12:
        return n % g["m"] <= g["r"]
    return True


def _n_ok(guards):
    return any(all(_n_pass(g, n) for g in guards) for n in range(256))


def _new_guard(rng, key):
    if key == 3:
        lo = rng.randrange(0, 60); return {"key": 3, "lo": lo, "hi": lo + rng.randrange(40, 160)}
    if key == 4:
        bits = rng.sample(range(2, 8), rng.randrange(1, 4)); return {"key": 4, "mask": sum(1 << b for b in bits)}
    if key == 5:
        return {"key": 5, "lim": rng.randrange(8, 31)}
    if key == 7:
        return {"key": 7, "ver": rng.randrange(1, 12)}
    if key == 8:
        return {"key": 8, "max": rng.randrange(70, 201)}
    if key == 9:
        return {"key": 9, "set": sorted(rng.sample(range(0, 251), rng.randrange(3, 7)))}
    if key == 10:
        return {"key": 10, "set": sorted(rng.sample(range(0, 16), rng.randrange(3, 6)))}
    if key == 11:
        return {"key": 11, "set": sorted(rng.sample(range(0, 256), rng.randrange(3, 7)))}
    if key == 12:
        m = rng.randrange(8, 26); return {"key": 12, "m": m, "r": rng.randrange(m // 2, m - 1)}
    if key in PARITY_KEYS:
        combos = parity_combos(key)
        return {"key": key, "fields": list(combos[rng.randrange(len(combos))]), "c": rng.randrange(2)}
    raise ValueError(key)


def build_model(family, seed, key, relabel=False):
    """An engine of the given family. `key` only decides which constructs must exist (dispatch shape, new-key guard shapes); the gap is planted later."""
    L, D, N, S = family
    rng = rng_for("engine", family, seed)
    part = family_part(family)
    words = _words(part, rng, S + 40)
    labels = words[:S]
    nm_words = words[S:]
    multi = (key == 1)
    types_used, kinds = set(), []
    for i in range(S):
        cnt = rng.randrange(2, 4) if multi else (rng.randrange(1, 4) if D in ("D2", "D3") else 1)
        ts = []
        while len(ts) < cnt:
            t = rng.randrange(16, 251)
            if t not in types_used:
                types_used.add(t); ts.append(t)
        pool = list(SHAPE_POOL) + (list(NEW_POOL) if key in NEW_KEYS else [])
        for _ in range(50):
            if key in PARITY_KEYS and i % 3 == 0:   # a parity kind: the other guards (4, 5, 7, 9) leave bit 0 of v, f, n and body[0] free, so the parity fields can be exactly uniform
                ks = [key] + rng.sample([4, 5, 7, 9], rng.randrange(1, 3))
            else:
                ks = rng.sample(pool, rng.randrange(2, 5))
                if key in NEW_KEYS and key not in ks and i % 3 == 0:
                    ks[0] = key
            guards = [_new_guard(rng, k) for k in ks]
            if _n_ok(guards):
                break
        kinds.append({"i": i, "label": labels[i], "types": sorted(ts), "guards": guards})
    model = {"family": list(family), "seed": seed, "kinds": kinds, "name_words": nm_words, "multi_d1": multi}
    if relabel:  # relabel mode (discovery variant): the engine has a default class, so a failed check returns a wrong identified label instead of None
        model["default_label"] = model["name_words"].pop()
    return model


def _names(model, rng):
    N = model["family"][2]
    roles = ["parse", "classify", "t", "v", "f", "n", "body", "d", "r", "g", "i", "h", "HANDLERS", "RULES", "c"]
    w = model["name_words"]
    out = {}
    if N == "N1":
        for j, r in enumerate(roles):
            out[r] = w[j % len(w)] + ("" if j < len(w) else str(j))
    elif N == "N2":
        for j, r in enumerate(roles):
            out[r] = "q%d%s" % (j, "xyzw"[rng.randrange(4)])
    else:
        for j, r in enumerate(roles):
            out[r] = "f%d" % j
    out["classify"] = "classify"
    return out


def _parse_src(L, m):
    t, v, f, n, b, d = m["t"], m["v"], m["f"], m["n"], m["body"], m["d"]
    if L == "L1":
        return ["    if len(%s) < 4:" % d, "        return None", "    return %s[0], %s[1], %s[2], %s[3], %s[4:]" % (d, d, d, d, d)]
    if L == "L2":
        return ["    if len(%s) < 1:" % d, "        return None",
                "    %s, %s, %s, %s, %s = %s[0], 0, 0, 0, b''" % (t, v, f, n, b, d), "    i = 1",
                "    while i + 1 < len(%s):" % d, "        tag, ln = %s[i], %s[i + 1]" % (d, d), "        val = %s[i + 2:i + 2 + ln]" % d,
                "        if tag == 1 and val:", "            %s = val[0]" % v, "        elif tag == 2 and val:", "            %s = val[0]" % f,
                "        elif tag == 3 and val:", "            %s = val[0]" % n, "        elif tag == 4:", "            %s = val" % b,
                "        i += 2 + ln", "    return %s, %s, %s, %s, %s" % (t, v, f, n, b)]
    if L == "L3":
        return ["    if len(%s) < 4:" % d, "        return None", "    %s, %s, k = %s[0], %s[1], 2" % (t, n, d, d),
                "    if %s >= 128:" % n, "        %s, k = ((%s & 127) << 8) | %s[2], 3" % (n, n, d),
                "    if len(%s) < k + 2:" % d, "        return None",
                "    return %s, %s[k], %s[k + 1], %s, %s[k + 2:]" % (t, d, d, n, d)]
    if L == "L4":
        return ["    if len(%s) < 6 or %s[0] != len(%s) - 1:" % (d, d, d), "        return None",
                "    return %s[1], %s[2], %s[3], %s[4], %s[5:]" % (d, d, d, d, d)]
    raise ValueError(L)


def _tup(xs):
    xs = tuple(xs)
    return repr(xs) if len(xs) != 1 else "(%r,)" % (xs[0],)


def _guard_code(g, m):
    t, v, f, n, b = m["t"], m["v"], m["f"], m["n"], m["body"]
    k = g["key"]
    if k == 3:
        return [], "%d <= %s <= %d" % (g["lo"], n, g["hi"])
    if k == 4:
        return [], "(%s & %d) == 0" % (f, g["mask"])
    if k == 5:
        return [], "len(%s) <= %d" % (b, g["lim"])
    if k == 7:
        return [], "%s >= %d" % (v, g["ver"])
    if k == 8:
        return ["for %s in range(%s):" % (m["i"], n), "    if %s >= %d:" % (m["i"], g["max"]), "        return " + m["_none"]], None
    if k == 9:
        return [], "sum(%s) %% 251 in %s" % (b, _tup(g["set"]))
    if k == 10:
        return [], "(%s & 3) * 4 + (%s & 3) in %s" % (v, f, _tup(g["set"]))
    if k == 11:
        return [], "%s[:1] in %s" % (b, _tup(bytes([x]) for x in g["set"]))
    if k == 12:
        return [], "%s %% %d <= %d" % (n, g["m"], g["r"])
    if k in PARITY_KEYS:
        ex = {"v": v, "f": f, "n": n, "b": "(%s[0] if %s else 0)" % (b, b)}
        return [], "((%s) & 1) == %d" % (" ^ ".join(ex[x] for x in g["fields"]), g["c"])
    raise ValueError(k)


def _handler_body(kd, m, ind):
    pre, exprs = [], []
    for g in kd["guards"]:
        p, e = _guard_code(g, m)
        pre += p
        if e:
            exprs.append(e)
    lines = [ind + s for s in pre]
    if exprs:
        lines += [ind + "if " + " and ".join(exprs) + ":", ind + "    return %r" % kd["label"], ind + "return " + m["_none"]]
    else:
        lines += [ind + "return %r" % kd["label"]]
    return lines


def _tcond(ts, m):
    return "%s == %d" % (m["t"], ts[0]) if len(ts) == 1 else "%s in %s" % (m["t"], _tup(ts))


def render(model):
    L, D, N, S = model["family"]
    rng = rng_for("names", model["family"], model["seed"])
    m = _names(model, rng)
    m["_none"] = repr(model["default_label"]) if model.get("default_label") else "None"  # relabel mode: a failed check answers the default class
    out = ["# generated engine; synthetic"]
    if N == "N3":
        out.append("# fields: f2 = type, f3 = version, f4 = flags, f5 = count, f6 = body")
    out += ["def %s(%s):" % (m["parse"], m["d"])] + _parse_src(L, m) + [""]
    kinds = model["kinds"]
    head = ["def %s(%s):" % (m["classify"], m["d"]), "    r = %s(%s)" % (m["parse"], m["d"]), "    if r is None:", "        return None",
            "    %s, %s, %s, %s, %s = r" % (m["t"], m["v"], m["f"], m["n"], m["body"])]
    if D in ("D2", "D3"):
        for kd in kinds:
            out += ["def _h%d(%s, %s, %s, %s):" % (kd["i"], m["v"], m["f"], m["n"], m["body"])] + _handler_body(kd, m, "    ") + [""]
        if D == "D2":
            ent = ", ".join("%d: _h%d" % (t, kd["i"]) for kd in kinds for t in kd["types"])
            out.append("%s = {%s}" % (m["HANDLERS"], ent))
        else:
            ent = ", ".join("(%d, _h%d)" % (t, kd["i"]) for kd in kinds for t in kd["types"])
            out.append("%s = (%s,)" % (m["RULES"], ent))
        out += [""] + head
        call = "(%s, %s, %s, %s)" % (m["v"], m["f"], m["n"], m["body"])
        if D == "D2":
            out += ["    %s = %s.get(%s)" % (m["h"], m["HANDLERS"], m["t"]), "    if %s is None:" % m["h"], "        return " + m["_none"], "    return %s%s" % (m["h"], call)]
        else:
            out += ["    for %s, %s in %s:" % (m["c"], m["h"], m["RULES"]), "        if %s == %s:" % (m["t"], m["c"]), "            return %s%s" % (m["h"], call), "    return " + m["_none"]]
    else:
        out += head
        if D == "D1":
            for kd in kinds:
                if kd["types"]:
                    out += ["    if %s:" % _tcond(kd["types"], m)] + _handler_body(kd, m, "        ")
            out += ["    return " + m["_none"]]
        else:
            groups = {}
            for kd in kinds:
                for t in kd["types"]:
                    groups.setdefault(t >> 4, []).append((t, kd))
            out += ["    %s = %s >> 4" % (m["g"], m["t"])]
            for g in sorted(groups):
                out += ["    if %s == %d:" % (m["g"], g)]
                for t, kd in sorted(groups[g], key=lambda x: x[0]):
                    out += ["        if %s == %d:" % (m["t"], t)] + _handler_body(kd, m, "            ")
                out += ["        return " + m["_none"]]
            out += ["    return " + m["_none"]]
    return "\n".join(out) + "\n"


def compile_engine(src):
    ns = {}
    exec(compile(src, "<engine>", "exec"), ns)
    return ns["classify"]


def encode(L, t, v, f, n, body):
    body = bytes(body)
    t, v, f, n = t & 255, v & 255, f & 255, n & 255
    if L == "L1":
        return bytes([t, v, f, n]) + body
    if L == "L2":
        return bytes([t, 1, 1, v, 2, 1, f, 3, 1, n, 4, len(body)]) + body
    if L == "L3":
        head = bytes([t, n]) if n < 128 else bytes([t, 128, n])
        return head + bytes([v, f]) + body
    if L == "L4":
        rest = bytes([t, v, f, n]) + body
        return bytes([len(rest) & 255]) + rest
    raise ValueError(L)


def fields_for(kd, rng, hint=None):
    """Fields (v, f, n, body) that satisfy every guard of the kind; `hint` may pin n, f, v or the body length."""
    hint = hint or {}
    gs = kd["guards"]
    mask, ver, lim = 0, 0, 30
    for g in gs:
        if g["key"] == 4: mask |= g["mask"]
        if g["key"] == 7: ver = max(ver, g["ver"])
        if g["key"] == 5: lim = min(lim, g["lim"])
    ok_n = [x for x in range(256) if all(_n_pass(g, x) for g in gs)]
    n = hint["n"] if "n" in hint else rng.choice(ok_n)
    f = hint["f"] if "f" in hint else (rng.randrange(256) & ~mask & 255)
    v = hint["v"] if "v" in hint else rng.randrange(ver, 16)
    for g in gs:
        if g["key"] == 10 and "v" not in hint:
            e = rng.choice(g["set"])
            v = ((rng.randrange(max(ver, 0), 16) | 12) & ~3 & 15) | (e // 4) if ver <= 12 else v
            f = ((f & ~3) & 255 & ~mask) | (e % 4)
    blen = hint["blen"] if "blen" in hint else rng.randrange(2, max(3, lim + 1))
    body = bytearray(rng.randrange(256) for _ in range(blen))
    pk = [g for g in gs if g["key"] in PARITY_KEYS]
    for g in gs:
        if g["key"] == 11 and body:
            body[0] = rng.choice(g["set"])
    for g in gs:
        if g["key"] == 9 and body:
            tgt = rng.choice(g["set"])
            body[-1] = (tgt - sum(body[:-1])) % 251
    if pk:   # exact flatness: bit 0 of v, f, n and body[0] are four independent fair bits (drawn here, after everything else, from the same stream); the kind has no guard on n or body[0]
        bits = [rng.randrange(2) for _ in range(4)]
        v = rng.choice([x for x in range(ver, 16) if x & 1 == bits[0]])
        f = (f & ~1 & 255) | bits[1]
        n = (n & ~1 & 255) | bits[2]
        if body:
            body[0] = (body[0] & ~1 & 255) | bits[3]
    return v, f, n, bytes(body)
