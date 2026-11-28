"""Arms A2-agent, A2+, A3, A4, A5, A6, A7 (A0, A1 are in run.py / kb.py).

Every KB is a mixture with B. A5 has its own learner path (nearest-model retrieval).
A2-agent is the codebook of PR #6, hashed at baselines/a2_agent_codebook.json, labelled
independently agent-authored, not human-authored. Its cost_bits are the author's frozen guesses.
"""
import collections
import json
import math
import os

from . import learner
from .kb import KB, gamma, tok_base_cost, WMAX_BUCKET

HERE = os.path.dirname(os.path.abspath(__file__))
A2_PATH = os.path.join(HERE, "..", "baselines", "a2_agent_codebook.json")

# How each A2 primitive maps onto this learner's representation. Unlisted ids cannot be
# expressed (text, delimited, checksum, echo, alternation ...); they are not used, not edited.
A2_MAP = {
    "length-prefix-u8": ("L", 1, "big"), "length-prefix-u16be": ("L", 2, "big"),
    "length-prefix-u32be": ("L", 4, "big"),
    "magic-prefix": ("C", None, None), "magic-at-offset": ("C", None, None),
}
# The Falsifier's A2_MAPPING_TABLE.md governs (F-7.4): v2c maps 8 of 25 (magic-prefix, magic-at-offset, the three
# length prefixes u8/u16be/u32be, zero-padding-run, session-constant-field, sequence), E maps 9 (adds tlv). The
# SET primitives (version-byte, type-code-enum) are inert with SET disabled and are not priced here. Only id,
# params and cost_bits of a primitive are read (F-8 note); descriptions and examples are never read.
A2_UNMAPPED_REASON = "no counterpart in the first-message template class (u24le: width 3 not in the learner)"


def load_a2():
    with open(A2_PATH) as f:
        return json.load(f)


class A2KB(KB):
    """Hand-built codebook: a primitive replaces the B cost of the token it matches (min with B, +1 flag)."""

    def __init__(self, base=None, name="A2-agent"):
        KB.__init__(self, name)
        self.empty = False
        self.base = base
        cb = load_a2()
        self.prim_cost = {}
        for p in cb["primitives"]:
            m = A2_MAP.get(p["id"])
            if m:
                key = (m[0], m[1], m[2])
                self.prim_cost[key] = min(self.prim_cost.get(key, 1e9), float(p["cost_bits"]))
        self.n_mapped = sum(1 for p in cb["primitives"] if p["id"] in A2_MAP)
        self.n_total = len(cb["primitives"])

    def _tok(self, t):
        b = tok_base_cost(t) + 1.0
        if t[0] == "L":
            c = self.prim_cost.get(("L", t[1], t[2]))
        else:
            c = self.prim_cost.get((t[0], None, None))
        return min(b, 1.0 + c) if c is not None else b

    def shape_cost(self, toks):
        c = sum(self._tok(t) for t in toks) + gamma(len(toks) + 1)
        if self.base is not None:
            c = min(c, self.base.shape_cost(toks))
        return c

    def len_param_cost(self, off, w, e, d):
        # a length primitive's cost_bits already include offset and adjust
        if ("L", w, e) in self.prim_cost:
            c = 0.0
        else:
            c = KB().len_param_cost(off, w, e, d)
        if self.base is not None:
            c = min(c, self.base.len_param_cost(off, w, e, d))
        return c

    def kind_cost(self, kind, i):
        return self.base.kind_cost(kind, i) if self.base is not None else 2.0

    def byte_cost(self, v):
        return self.base.byte_cost(v) if self.base is not None else 8.0

    def len_order(self, ell):
        return KB().len_order(ell)


def a2_plus(a1):
    """A2-agent plus learned deltas (reporting only)."""
    k = A2KB(base=a1, name="A2+")
    k.len_counts = a1.len_counts
    k.delta_counts = a1.delta_counts
    return k


def random_kb(kb, rng):
    """A4: random codebook of matched size, mixed with B."""
    out = KB("A4-random")
    out.empty = kb.empty
    out.n_sources = kb.n_sources
    kinds = ["C", "S", "V", "L"]
    lams = [l for _, l in kb.lib]
    for (frag, _) in kb.lib:
        toks = []
        for _ in range(len(frag)):
            k = rng.choice(kinds)
            if k == "L":
                toks.append(("L", rng.choice([1, 2, 4]), rng.choice(["big", "little"])))
            else:
                toks.append((k, rng.randrange(1, 9)))
        out.lib.append((tuple(toks), rng.choice(lams)))
    tot = sum(kb.byte_counts.values())
    for _ in range(tot):
        out.byte_counts[rng.randrange(256)] += 1
    for b, c in kb.kind_counts.items():
        for _ in range(sum(c.values())):
            out.kind_counts[rng.randrange(WMAX_BUCKET + 1)][rng.choice(kinds)] += 1
    for _ in range(sum(kb.len_counts.values())):
        out.len_counts[(rng.randrange(24), rng.choice([1, 2, 4]), rng.choice(["big", "little"]))] += 1
    for _ in range(sum(kb.delta_counts.values())):
        out.delta_counts[rng.randrange(-16, 17)] += 1
    return out


def a7_kb(a1):
    """A7: content prior only (byte-value counts), no kind, LEN or composite primitives."""
    out = KB("A7-content")
    out.empty = False
    out.byte_counts = collections.Counter(a1.byte_counts)
    out.n_sources = a1.n_sources
    return out


def a6_kb(sources, fams):
    """A6: pooled source data as extra context, no primitives: raw positional byte counts
    over every source message, and per-bucket kind counts from raw column variability."""
    out = KB("A6-pooled")
    out.empty = False
    out.n_sources = len(sources)
    for f in sources:
        msgs = fams[f]
        ell = min(learner.WMAX, min(len(m) for m in msgs))
        from .kb import bucket
        for i in range(ell):
            vals = [m[i] for m in msgs]
            for v in vals:
                out.byte_counts[v] += 1
            r = len(set(vals))
            kind = "C" if r == 1 else ("S" if r <= 16 and r <= len(vals) / 2.0 else "V")
            out.kind_counts[bucket(i)][kind] += 1
    return out


def a5_learn(train, source_models, k=3, budget=learner.BUDGET):
    """A5: best-of-k nearest source models adapted by edits (relax a mismatching position to VAR).

    Edit budget equals the shared candidate-evaluation budget (not binding here). Abstains if
    no adapted model is certified. No new structure is created: pure retrieval.
    """
    n = len(train)
    ell_t = min(learner.WMAX, min(len(s) for s in train))
    stats = {"evals": 0, "abstain": None, "bits": None}
    cands = []
    for mod in source_models:
        ell = min(mod["ell"], ell_t)
        kinds = []
        edits = 0
        o = 0
        for s in mod["segs"]:
            if o >= ell:
                break
            if s[0] == "C":
                for b in s[1]:
                    if o >= ell:
                        break
                    kinds.append(("C", b) if all(t[o] == b for t in train) else ("V", None))
                    edits += kinds[-1][0] == "V"
                    o += 1
            elif s[0] == "S":
                ok = all(t[o] in s[1] for t in train)
                kinds.append(("S", s[1]) if ok else ("V", None))
                edits += not ok
                o += 1
            elif s[0] == "V":
                for _ in range(s[1]):
                    if o >= ell:
                        break
                    kinds.append(("V", None))
                    o += 1
            else:
                w, e, d = s[1], s[2], s[3]
                ok = o + w <= ell and all(int.from_bytes(t[o:o + w], e) == len(t) - o - w + d for t in train)
                if ok:
                    kinds.extend([("L", None)] * w)
                    lenf = (o, w, e, d)
                else:
                    kinds.extend([("V", None)] * w)
                    edits += 1
                    lenf = None
                o += w
        stats["evals"] += 1
        if len(kinds) < 4 or edits > budget:
            continue
        # rebuild with one LEN at most
        lenfs = [mod["len"]] if mod["len"] and all(k[0] == "L" for k in kinds[mod["len"][0]:mod["len"][0] + mod["len"][1]]) else []
        lf = None
        if lenfs and mod["len"][0] + mod["len"][1] <= len(kinds):
            lf = mod["len"]
        model = learner._build_model(kinds + [("V", None)] * 0, len(kinds), lf)
        cands.append((edits, -learner.uniform_bits(model), model))
    cands.sort(key=lambda x: (x[0], x[1]))
    for edits, _, model in cands[:k]:
        if learner.uniform_bits(model) >= learner.CERT_BITS and all(learner.accepts(model, t) for t in train):
            stats["bits"] = learner.uniform_bits(model)
            return model, stats
    stats["abstain"] = "uncertified"
    return None, stats
