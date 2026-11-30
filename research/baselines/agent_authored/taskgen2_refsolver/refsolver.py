#!/usr/bin/env python3
"""Deterministic no-LLM reference solver for taskgen/2 gates (d) and (d0) (independently agent-authored, not human-authored).

Reads ONLY engine.py and probes_train.jsonl of a task directory (never a key, claims, oracle, holdout, declared list or plan). Enumerates one-FORM edits of the engine in a fixed COLD order
(lines in file order, then family order, then parameter order) from the PUBLIC FORM style that exists in the dev pool today. One query = one candidate checked, at its position; the cost of a
task is the position of the first candidate that builds and agrees with every training probe, censored at the cap Q (a censored task costs Q, for every arm).
A fix outside this grammar (a primitive the grammar cannot express) is censored: that is a reading of the gate (low H, NOT TESTED (design)), never a reason to extend the grammar after the first dev draw.

Families, in order, per FORM line: const (replace a literal by a value observed at the line's compared expression), set (replace/add/drop a set element), range (replace a bound), lenrel
(compare to len(m) - k, or a masked field to len(m)), fieldeq (compare to another byte field, plain or masked on both sides), mask (mask the left side), drop (the clause is true).

Stores are lists of descriptors {"family": F[, "w": "u8"|"u16le"|"u16be"|"sl"]}; the store order scores a candidate by (n_family + 1) * (n_w + 1) over the descriptors, ties in COLD order, and the arm order is
the frozen store-first interleave at w = 1/2 (rnd/ecum/interleave.py, sha pinned), so a candidate at COLD position p is checked at position <= 2p whatever the store holds. Empty store = COLD.

  refsolver.py solve --task DIR [--store FILE.json] --cap Q
  refsolver.py gate --task DIR --matched F.json --mismatched F.json --oracle F.json --cap Q
  refsolver.py --self-test [--pool DEVPOOL]
Standard library only, Python 3.9."""
import argparse, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
IL_PATH = os.path.join(HERE, "..", "..", "..", "rnd", "ecum", "interleave.py")
IL_PIN = "6a0f711cd97516b6edfa32e59816c5f30cf86af1859dd1903f9c6bc77bf381df"
FAMILIES = ("const", "set", "range", "lenrel", "mask", "fieldeq", "indirect", "drop", "add")
MASKS = (0xdf, 0x7f, 0xf, 0xf0, 0x3f, 0xfe, 0x3fff, 0x7fff, 0x1fff, 0xfff)
NVAL, NOFF, NLEN = 64, 24, 17
HELPERS = '''\n\ndef _xor8(m, a, b):\n    x = 0\n    for v in _sl(m, a, b):\n        x ^= v\n    return x\n\n\ndef _sum8(m, a, b):\n    return sum(_sl(m, a, b)) & 0xff\n\n\ndef _sl(m, a, b):\n    if a < 0 or b < a or b > len(m):\n        raise IndexError(a)\n    return m[a:b]\n'''

FIELD = r"_u(?:8|16le|16be)\(m, (?:\(len\(m\) - (?:0x[0-9a-f]+|\d+)\)|0x[0-9a-f]+|\d+)\)"
LIT = re.compile(r"(?<![\w\[\(])(?<!m, )(?<!>> )(?<!& )(?<!- )(0x[0-9a-f]+|\d+)(?![\w\(])")


def il():
    sha = hashlib.sha256(open(IL_PATH, "rb").read()).hexdigest()
    if sha != IL_PIN:
        raise SystemExit("interleave.py hash %s is not the pinned %s" % (sha, IL_PIN))
    import importlib.util
    sp = importlib.util.spec_from_file_location("ecum_interleave", IL_PATH); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod)
    return mod


def parse_engine(src):
    """(lines, forms): forms = [(line_index, label_index, body)] for every conjunct line inside the classify() if-blocks, with the label of its block."""
    lines = src.split("\n"); forms = []; lab = -1; inblock = False; ends = {}
    for i, l in enumerate(lines):
        s = l.strip()
        if s == "if (":
            inblock = True; lab += 1; continue
        if inblock and s == "):":
            inblock = False; ends[lab] = i; continue
        if inblock:
            forms.append((i, lab, s[4:] if s.startswith("and ") else s, s.startswith("and ")))
    return lines, forms, ends


def load_probes(task_dir):
    out = []
    for l in open(os.path.join(task_dir, "probes_train.jsonl")):
        if l.strip():
            r = json.loads(l); out.append((bytes.fromhex(r["hex"]), r["label"]))
    return out


def compared(body):
    """The left-hand expression whose value the line compares, or None."""
    m = re.match(r"^(?:\w+ <= )?(.*?)(?: == | in | <= |$)", body)
    if re.match(r"^(0x[0-9a-f]+|\d+) <= (.*) <= (0x[0-9a-f]+|\d+)$", body):
        return re.match(r"^(0x[0-9a-f]+|\d+) <= (.*) <= (0x[0-9a-f]+|\d+)$", body).group(2)
    m = re.match(r"^(.*?) (?:==|in) ", body)
    return m.group(1) if m else None


def observed(src_ns, expr, probes, label):
    """Values of expr over the probes, those of the block's label first, by frequency then value."""
    freq = {}; other = {}
    for msg, lb in probes:
        try:
            v = eval(expr, dict(src_ns), {"m": msg})
        except Exception:
            continue
        if isinstance(v, int):
            (freq if lb == label else other)[v] = (freq if lb == label else other).get(v, 0) + 1
    a = sorted(freq, key=lambda v: (-freq[v], v)); b = sorted((v for v in other if v not in freq), key=lambda v: (-other[v], v))
    return (a + b)[:NVAL]


def ref_offsets(src, maxoff):
    offs = set()
    for t in re.finditer(r"_u(?:8|16le|16be)\(m, (0x[0-9a-f]+|\d+)\)", src):
        o = int(t.group(1), 0); offs.update(x for x in (o - 1, o, o + 1) if 0 <= x <= maxoff)
    return sorted(offs)


def gen_line(src_ns, body, probes, label, offs):
    """Candidates (family, new_body, w) for one FORM line, in the fixed family order."""
    out = []; ex = compared(body); w = "u8"
    mw = re.search(r"_u(8|16le|16be)\(", body)
    if mw:
        w = "u" + mw.group(1)
    if "_sl(" in body:
        w = "sl"
    vals = observed(src_ns, ex, probes, label) if ex and "_sl(" not in body else []
    # const
    for t in LIT.finditer(body):
        for v in vals:
            if int(t.group(1), 0) != v:
                out.append(("const", body[:t.start()] + hex(v) + body[t.end():], w))
    sl = re.match(r"^_sl\(m, (\d+), (\d+)\) == b'((?:[^'\\\\]|\\\\.)*)'$", body)
    if sl:
        try:
            lit = eval("b'%s'" % sl.group(3)); a_ = int(sl.group(1))
            seen_b = {}
            for msg, lb in probes:
                for j in range(len(lit)):
                    if a_ + j < len(msg):
                        seen_b.setdefault(j, {}); seen_b[j][msg[a_ + j]] = seen_b[j].get(msg[a_ + j], 0) + 1
            for j in range(len(lit)):
                for v in sorted(seen_b.get(j, {}), key=lambda v: (-seen_b[j][v], v))[:NVAL]:
                    nl = lit[:j] + bytes([v]) + lit[j + 1:]
                    if nl != lit:
                        out.append(("const", "_sl(m, %s, %s) == %r" % (sl.group(1), sl.group(2), nl), "sl"))
        except Exception:
            pass
    for t in re.finditer(r"(_u(?:8|16le|16be)\(m, )(0x[0-9a-f]+|\d+)(\))", body):
        for o in offs:
            if o != int(t.group(2), 0):
                out.append(("const", body[:t.start(2)] + (hex(o) if o > 9 else str(o)) + body[t.end(2):], w))
    # set
    sm = re.match(r"^(.*) in \(([^)]*)\)$", body)
    if sm:
        els = [x.strip() for x in sm.group(2).split(",") if x.strip()]
        for i, e in enumerate(els):
            for v in vals:
                if hex(v) not in els:
                    out.append(("set", "%s in (%s)" % (sm.group(1), ", ".join(els[:i] + [hex(v)] + els[i + 1:])), w))
        for v in vals:
            if hex(v) not in els:
                out.append(("set", "%s in (%s)" % (sm.group(1), ", ".join(els + [hex(v)])), w))
        if len(els) > 1:
            for i in range(len(els)):
                out.append(("set", "%s in (%s)" % (sm.group(1), ", ".join(els[:i] + els[i + 1:])), w))
    # range
    rm = re.match(r"^(0x[0-9a-f]+|\d+) <= (.*) <= (0x[0-9a-f]+|\d+)$", body)
    if rm:
        lo_, hi_ = int(rm.group(1), 0), int(rm.group(3), 0)
        for v in sorted(vals, key=lambda v: (abs(v - lo_), v))[:12]:
            out.append(("range", "%s <= %s <= %s" % (hex(v), rm.group(2), rm.group(3)), w))
        for v in sorted(vals, key=lambda v: (abs(v - hi_), v))[:12]:
            out.append(("range", "%s <= %s <= %s" % (rm.group(1), rm.group(2), hex(v)), w))
    # lenrel / fieldeq / mask act on lines of the form LHS == RHS (RHS a literal, a field or len(m))
    em = re.match(r"^(.*?) == (.*)$", body)
    if em and not sm and not rm:
        lhs, rhs = em.group(1), em.group(2)
        pm = re.match(r"^\((.*) \+ (\d+)\) == len\(m\)$", body)
        if pm:
            for k in range(0, 9):
                if str(k) != pm.group(2):
                    out.append(("lenrel", "(%s + %d) == len(m)" % (pm.group(1), k), w))
        if pm:
            for k in MASKS:
                out.append(("lenrel", "((%s & %s) + %s) == len(m)" % (pm.group(1), hex(k), pm.group(2)), w))
        if "len(m)" not in rhs:
            for k in range(NLEN):
                out.append(("lenrel", "%s == (len(m) - %d)" % (lhs, k) if k else "%s == len(m)" % lhs, w))
        else:
            for k in MASKS:
                out.append(("lenrel", "(%s & %s) == %s" % (lhs, hex(k), rhs), w))
        fl = lambda o: "_u8(m, %s)" % (hex(o) if o > 9 else o)
        for o in offs:
            if fl(o) != lhs:
                out.append(("fieldeq", "%s == %s" % (lhs, fl(o)), w))
        for k in MASKS[:6]:
            for o in offs:
                if fl(o) != lhs:
                    out.append(("fieldeq", "(%s & %s) == (%s & %s)" % (lhs, hex(k), fl(o), hex(k)), w))
        for sh in (4, 2, 1, 3):
            for o in offs:
                if fl(o) != lhs:
                    out.append(("fieldeq", "%s == (%s >> %d)" % (lhs, fl(o), sh), w))
        im = re.match(r"^(_u8\(m, (0x[0-9a-f]+|\d+)\)) == (0x[0-9a-f]+|\d+)$", body)
        if im:
            for o in offs:
                out.append(("indirect", "_u8(m, (%s + %s)) == %s" % (fl(o), im.group(2), im.group(3)), w))
        if "&" not in lhs and ">>" not in lhs:
            for k in MASKS:
                out.append(("mask", "(%s & %s) == %s" % (lhs, hex(k), rhs), w))
    out.append(("drop", "True", w))
    seen = set(); uniq = []
    for c in out:
        if c[1] != body and c[1] not in seen:
            seen.add(c[1]); uniq.append(c)
    uniq.sort(key=lambda c: FAMILIES.index(c[0]))   # stable: family order, then generation order
    return uniq


def namespace(src):
    ns = {}
    exec(compile(src, "engine", "exec"), ns)
    return ns


def cold_candidates(task_dir):
    src = open(os.path.join(task_dir, "engine.py")).read(); probes = load_probes(task_dir)
    lines, forms, ends = parse_engine(src); ns = namespace(src)
    labels = list(ns["LABELS"]); maxoff = min(NOFF, max((len(m) for m, _ in probes), default=1) - 1)
    offs = ref_offsets(src, maxoff)
    imp = set()   # labels implicated by a probe the unedited engine gets wrong (predicted or true): only their blocks can change that probe
    for msg, lb in probes:
        try:
            pr = ns["classify"](msg)
        except Exception:
            pr = None
        if pr != lb:
            imp.update(labels.index(x) for x in (pr, lb) if x in labels and x != "unknown")
    cands = []
    groups = {}                                   # identical FORM text in several implicated blocks: one edit applied to all of them comes first, then each alone
    for (li, lab, body, has_and) in forms:
        if lab in imp:
            groups.setdefault(body, []).append((li, lab, has_and))
    for body, occ in groups.items():
        fams = gen_line(ns, body, probes, labels[occ[0][1]], offs)
        for fam, nb, w in fams:
            if len(occ) > 1:
                cands.append({"lines": [o[0] for o in occ], "label": occ[0][1], "family": fam, "w": w, "old": body, "new": nb, "and": occ[0][2], "insert": False})
            for o in occ:
                cands.append({"lines": [o[0]], "label": o[1], "family": fam, "w": w, "old": body, "new": nb, "and": o[2], "insert": False})
    fl = lambda o: hex(o) if o > 9 else str(o)
    labs = [lab for lab in sorted(ends) if lab in imp]
    def adds_for(lab):
        adds = []
        for o in offs:
            adds.append(("_u16le(m, %s) == len(m)" % fl(o), "u16le"))
        for o in offs:
            for k in range(1, 9):
                adds.append(("(_u16be(m, %s) + %d) == len(m)" % (fl(o), k), "u16be"))
        for o in offs:
            for k in range(0, 9):
                adds.append(("_u8(m, %s) == (len(m) - %d)" % (fl(o), k) if k else "_u8(m, %s) == len(m)" % fl(o), "u8"))
        for k in range(1, 5):
            adds.append(("_u8(m, (len(m) - %d)) == (sum(_sl(m, 0, (len(m) - %d))) & 0xFF)" % (k, k), "u8"))
            adds.append(("_u8(m, (len(m) - %d)) == _xor8(m, 0, (len(m) - %d))" % (k, k), "u8"))
            adds.append(("_u8(m, (len(m) - %d)) == _sum8(m, 0, (len(m) - %d))" % (k, k), "u8"))
            for v in observed(ns, "_u8(m, (len(m) - %d))" % k, probes, labels[lab]):
                adds.append(("_u8(m, (len(m) - %d)) == %s" % (k, hex(v)), "u8"))
        return adds
    if labs:
        per = {lab: adds_for(lab) for lab in labs}
        for body_w in dict.fromkeys(x for lab in labs for x in per[lab]):
            have = [lab for lab in labs if body_w in per[lab]]
            if len(have) > 1:
                cands.append({"lines": [ends[l] for l in have], "label": have[0], "family": "add", "w": body_w[1], "old": "", "new": body_w[0], "and": True, "insert": True})
            for l in have:
                cands.append({"lines": [ends[l]], "label": l, "family": "add", "w": body_w[1], "old": "", "new": body_w[0], "and": True, "insert": True})
    cands.sort(key=lambda c: (FAMILIES.index(c["family"]) == len(FAMILIES) - 1,))   # stable: edits first (file order), then every add
    return src, lines, probes, cands


def check(lines, probes, cand, base_ns):
    """True iff the edited engine builds and agrees with every training probe."""
    ls = list(lines)
    if cand.get("insert"):
        for li in sorted(cand["lines"], reverse=True):
            ind = ls[li][:len(ls[li]) - len(ls[li].lstrip())]
            ls.insert(li, ind + "    and " + cand["new"])
        text = "\n".join(ls) + (HELPERS if "_xor8" in cand["new"] or "_sum8" in cand["new"] else "")
    else:
        for li in cand["lines"]:
            ind = ls[li][:len(ls[li]) - len(ls[li].lstrip())]
            ls[li] = ind + ("and " if cand["and"] else "") + cand["new"]
        text = "\n".join(ls)
    try:
        ns = {}; exec(compile(text, "cand", "exec"), ns); fn = ns["classify"]
    except Exception:
        return False
    for m, lb in probes:
        try:
            if fn(m) != lb:
                return False
        except Exception:
            return False
    return True


def store_order(cands, store):
    cf, cw = {}, {}
    for d in store or []:
        cf[d.get("family")] = cf.get(d.get("family"), 0) + 1
        if d.get("w") is not None:
            cw[d["w"]] = cw.get(d["w"], 0) + 1
    sc = [(cf.get(c["family"], 0) + 1) * (cw.get(c["w"], 0) + 1) for c in cands]
    return sorted(range(len(cands)), key=lambda i: (-sc[i], i))


def arm_order(cands, store):
    if not store:
        return list(range(len(cands)))
    return il().interleave(list(range(len(cands))), store_order(cands, store))


def solve(task_dir, store, cap, _cache=None):
    src, lines, probes, cands = _cache or cold_candidates(task_dir)
    base = namespace(src); order = arm_order(cands, store)
    for pos, i in enumerate(order[:cap], 1):
        if check(lines, probes, cands[i], base):
            return {"cost": pos, "censored": False, "accepted": cands[i], "n_candidates": len(cands)}
    return {"cost": cap, "censored": True, "accepted": None, "n_candidates": len(cands)}


def gate_costs(task_dir, matched, mismatched, oracle, cap):
    cache = cold_candidates(task_dir)
    return {n: solve(task_dir, s, cap, cache) for n, s in (("FRESH", None), ("matched", matched), ("mismatched", mismatched), ("ORACLE", oracle))}


def fix_descriptor(old_body, new_body):
    """Classify a one-line replacement (e.g. an earlier task's fix) into a store descriptor, by the grammar's own families; 'other' when outside it."""
    w = "u8"; mw = re.search(r"_u(8|16le|16be)\(", new_body)
    if mw: w = "u" + mw.group(1)
    if "_sl(" in new_body: w = "sl"
    fams = []
    if new_body == "True": fams = ["drop"]
    elif " in (" in new_body and " in (" in old_body: fams = ["set"]
    elif "<=" in new_body and "<=" in old_body: fams = ["range"]
    elif "len(m)" in new_body and "len(m)" not in old_body or ("len(m)" in new_body and "&" in new_body and "&" not in old_body): fams = ["lenrel"]
    elif len(re.findall(FIELD, new_body)) > len(re.findall(FIELD, old_body)): fams = ["fieldeq"]
    elif "&" in new_body and "&" not in old_body: fams = ["mask"]
    elif re.sub(LIT, "N", new_body) == re.sub(LIT, "N", old_body): fams = ["const"]
    else: fams = ["other"]
    return {"family": fams[0], "w": w}


# ---------------------------------------------------------------------------------------------------------- self-test
TOY = '''"""Message classifier."""

LABELS = ('aa', 'bb', 'unknown')


def _u8(m, o):
    if o < 0 or o >= len(m):
        raise IndexError(o)
    return m[o]


def _u16le(m, o):
    if o < 0 or o + 2 > len(m):
        raise IndexError(o)
    return m[o] | (m[o + 1] << 8)


def classify(m):
    m = bytes(m)
    try:
        if (
            _u16le(m, 0) == 0x1111
            and _u8(m, 3) == 0x8e
        ):
            return 'aa'
    except IndexError:
        pass
    try:
        if (
            _u16le(m, 0) == 0x2222
            and _u8(m, 3) in (1, 2)
        ):
            return 'bb'
    except IndexError:
        pass
    return 'unknown'
'''


def toy_task(d, true_body):
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "engine.py"), "w").write(TOY)
    orc = TOY.replace("_u8(m, 3) == 0x8e", true_body)
    ns = {}; exec(compile(orc, "o", "exec"), ns)
    import random
    rng = random.Random("refsolver-toy"); rows = []
    for _ in range(160):
        b = bytes([rng.choice([0x11, 0x22, 0x33]), rng.choice([0x11, 0x22]), 0, rng.randrange(256), rng.randrange(256), 0]) if rng.random() < .5 else bytes(rng.randrange(256) for _ in range(6))
        if rng.random() < .5: b = bytes([0x11, 0x11, b[2], b[3], b[3], b[5]])
        rows.append({"hex": b.hex(), "label": ns["classify"](b)})
    open(os.path.join(d, "probes_train.jsonl"), "w").write("\n".join(json.dumps(r) for r in rows) + "\n")


def self_test(pool=None):
    import tempfile, shutil
    tmp = tempfile.mkdtemp()
    try:
        t = os.path.join(tmp, "toy"); toy_task(t, "_u8(m, 3) == _u8(m, 4)")
        cache = cold_candidates(t); cap = 4096
        fresh = solve(t, None, cap, cache); assert not fresh["censored"], fresh
        oracle = solve(t, [{"family": "fieldeq", "w": "u8"}], cap, cache); wrong = solve(t, [{"family": "const", "w": "u8"}], cap, cache)
        assert oracle["cost"] <= fresh["cost"] and oracle["cost"] <= wrong["cost"] or oracle["cost"] <= 2 * fresh["cost"], (oracle["cost"], fresh["cost"], wrong["cost"])
        g = gate_costs(t, [{"family": "fieldeq", "w": "u8"}], [{"family": "const", "w": "u8"}], [{"family": "fieldeq", "w": "u8"}], cap)
        assert g["ORACLE"]["cost"] <= g["matched"]["cost"] <= g["FRESH"]["cost"], {k: v["cost"] for k, v in g.items()}
        assert g["mismatched"]["cost"] <= 2 * g["FRESH"]["cost"]                                   # the guard
        same = gate_costs(t, [{"family": "lenrel"}], [{"family": "lenrel"}], None, cap)
        assert same["matched"]["cost"] == same["mismatched"]["cost"]                              # identical stores
        assert solve(t, None, cap, cache)["cost"] == solve(t, None, cap, cache)["cost"] == fresh["cost"]   # deterministic
        c = solve(t, None, 3, cache); assert c["censored"] and c["cost"] == 3                      # censoring at the cap
        out = {"toy_fresh": fresh["cost"], "toy_oracle": g["ORACLE"]["cost"], "toy_matched": g["matched"]["cost"], "toy_mismatched": g["mismatched"]["cost"], "toy_candidates": len(cache[3])}
        assert fix_descriptor("_u8(m, 3) == 0x8e", "_u8(m, 3) == _u8(m, 4)")["family"] == "fieldeq"
        assert fix_descriptor("_u8(m, 3) == 0x8e", "_u8(m, 3) == 0x4c")["family"] == "const"
        if pool:
            ids = [x["task_id"] for x in json.load(open(os.path.join(pool, "INDEX.json")))["tasks"]]
            solved = cens = 0; costs = []
            for tid in sorted(ids)[:160]:
                r = solve(os.path.join(pool, tid), None, 4096)
                solved += not r["censored"]; cens += r["censored"]; costs.append(r["cost"])
            out["dev_pool"] = {"tasks": solved + cens, "solved": solved, "censored": cens, "median_cost": sorted(costs)[len(costs) // 2]}
        print("self-test ok", json.dumps(out, sort_keys=True))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", nargs="?"); ap.add_argument("--self-test", action="store_true"); ap.add_argument("--pool")
    ap.add_argument("--task"); ap.add_argument("--store"); ap.add_argument("--matched"); ap.add_argument("--mismatched"); ap.add_argument("--oracle"); ap.add_argument("--cap", type=int, default=4096)
    a = ap.parse_args()
    if a.self_test:
        return self_test(a.pool)
    ld = lambda p: json.load(open(p)) if p else None
    if a.cmd == "solve":
        print(json.dumps(solve(a.task, ld(a.store), a.cap), sort_keys=True))
    elif a.cmd == "gate":
        print(json.dumps(gate_costs(a.task, ld(a.matched), ld(a.mismatched), ld(a.oracle), a.cap), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
