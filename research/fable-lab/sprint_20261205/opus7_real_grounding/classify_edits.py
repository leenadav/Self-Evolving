#!/usr/bin/env python3
"""Mechanical check of KNOCKOUT_TABLE.md: classify each RECORDED true fix (knocked-out line -> base line) into one generic
edit type by a token diff, then anti-unify the fixes of each type (token-level LGG of the minimal differing span plus one
token of left context). Inputs are the exact texts in open records (file:line in SRC). Stdlib only, deterministic."""
import difflib
import json
import re

TOK = re.compile(r'0[xX][0-9a-fA-F]+|\d+|"[^"]*"|[A-Za-z_]\w*|&&|\|\||!=|==|<=|>=|[<>()\[\]{}+\-*/=.,;:!]')
FIXES = [  # (id, knocked-out text, true text, source)
    ("ko-lifx", "if len(data) < 37 {", "if len(data) < 36 {", "research/evo/edv0/dev_gaps/knockouts.py:20-21"),
    ("ko-tacacs", "if h[0] != 0xc0 {", "if h[0] != 0xc0 && h[0] != 0xc1 {", "research/evo/edv0/dev_gaps/knockouts.py:24-25"),
    ("ko-tplink", "", 'func init() { datagramValidators["tplink-smarthome"] = kasaDatagram }', "research/evo/edv0/dev_gaps/knockouts.py:16-17"),
    ("ko-rip-version", "if !ok || version != 2 {", "if !ok || (version != 1 && version != 2) {", "research/rnd/candidate_expansion/RESULTS.md:47; research/evo/edv0/tests/test_threshold.py:27,113"),
    ("dk3-A", "if len(data) != 9 {", "if len(data) != 8 {", "research/rnd/astra_apply/RESULTS.md:30; RESULTS_PROPOSALS_7357062198.md:18"),
    ("dk3-B", "if len(line)+2 > 128 {", "if len(line)+2 > 512 {", "research/rnd/astra_apply/RESULTS_PROPOSALS_7357062198.md:18; RESULTS.md:47"),
    ("toy-route", 'return "alpha"', 'return "beta"', "research/evo/edv0/tests/test_route.py:18,51"),
]


def kind(t):
    if re.fullmatch(r'0[xX][0-9a-fA-F]+|\d+', t):
        return "INT"
    if t.startswith('"'):
        return "STR"
    if re.fullmatch(r'[A-Za-z_]\w*', t):
        return "ID"
    return t


def classify(a, b):
    ta, tb = TOK.findall(a), TOK.findall(b)
    if not ta:
        return "IS", {"inserted": " ".join(tb)}, ta, tb
    ops = [o for o in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes() if o[0] != "equal"]
    if len(ops) == 1 and ops[0][0] == "replace" and ops[0][2] - ops[0][1] == 1 and ops[0][4] - ops[0][3] == 1:
        o, n = ta[ops[0][1]], tb[ops[0][3]]
        if kind(o) == kind(n) and kind(o) in ("INT", "STR", "ID"):
            return "RL-" + kind(o).lower(), {"ctx": ta[ops[0][1] - 1], "old": o, "new": n}, ta, tb
    ins = [tok for op in ops for tok in tb[op[3]:op[4]]]
    # IC: the inserted tokens contain a copy of an existing comparison term with only its literal changed
    m = re.search(r"([A-Za-z_][\w\[\]\.]*) != (0[xX][0-9a-fA-F]+|\d+)", a)
    if m and "&&" in ins:
        term = m.group(1)
        if (term + " != ") in b and b.count(term + " !=") == 2:
            v = [x for x in re.findall(re.escape(term) + r" != (0[xX][0-9a-fA-F]+|\d+)", b) if x != m.group(2)]
            return "IC", {"term": term + " != K", "old_K": m.group(2), "new_K": v}, ta, tb
    return "OTHER", {"ops": ops}, ta, tb


def lgg(items):
    """Anti-unify a list of dicts with the same keys: equal values stay, differing values become variables."""
    out = {}
    for k in items[0]:
        vals = [json.dumps(i[k]) for i in items]
        out[k] = items[0][k] if len(set(vals)) == 1 else "?" + k
    return out


res = []
for fid, a, b, src in FIXES:
    c, info, ta, tb = classify(a, b)
    res.append({"id": fid, "class": c, "info": info, "source": src, "tokens_old": len(ta), "tokens_new": len(tb)})
groups = {}
for r in res:
    groups.setdefault(r["class"], []).append(r)
au = {c: {"members": [r["id"] for r in rs], "lgg": lgg([r["info"] for r in rs])} for c, rs in groups.items()}
print(json.dumps({"fixes": res, "anti_unification": au}, indent=1))
