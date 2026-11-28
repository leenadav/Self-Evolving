"""Structured-negative gate (H-X-06) and non-regression gate (H-X-12). Registered in GATE_REGISTRATION.md.

The real negative set is held by the Falsifier; this module only evaluates a set it is handed. It never
generates or captures traffic. Messages are untrusted bytes: they are only compared and parsed by the
template matcher, never executed.

Negative-set file: JSON lines, one object per message:
  {"hex": "...", "source": "proto|impl|session", "class": "len2be|len4be|len3|varint|lele|magic|tlv|other", "kind": "lookalike|other"}
"""
import json
import math
import random

LIMIT = 0.01              # F-5: 95 % upper bound on acceptance of the negatives
MIN_MESSAGES = 3000
MIN_SOURCES = 10
MIN_PER_CLASS = 300
REQUIRED_CLASSES = ("len2be", "len4be", "len3", "varint", "lele", "magic", "tlv")
NONREG_RECALL_TOL = 0.02  # H-X-12 tolerance on recall of earlier sources
ALPHA = 0.05
BOOT = 2000
SEED = 20261128


def cp_upper(k, n, alpha=ALPHA):
    """One-sided (1 - alpha) Clopper-Pearson upper bound for k hits in n (bisection on the binomial cdf)."""
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    if k == 0:
        return 1.0 - alpha ** (1.0 / n)
    lo, hi = k / float(n), 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if _binom_cdf(k, n, mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def _binom_cdf(k, n, p):
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0 if k < n else 1.0
    lp, lq = math.log(p), math.log1p(-p)
    s = 0.0
    for i in range(k + 1):
        s += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(1.0, s)


def load_negatives(path):
    rows = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            o = json.loads(line)
            rows.append({"msg": bytes.fromhex(o["hex"]), "source": o["source"], "class": o.get("class", "other"),
                         "kind": o.get("kind", "other")})
    return rows


def audit_set(rows):
    """F-5 requirements. Returns list of violations (empty = the set may be used)."""
    v = []
    if len(rows) < MIN_MESSAGES:
        v.append("fewer than %d messages (%d)" % (MIN_MESSAGES, len(rows)))
    srcs = {r["source"] for r in rows}
    if len(srcs) < MIN_SOURCES:
        v.append("fewer than %d sources (%d)" % (MIN_SOURCES, len(srcs)))
    per = {}
    for r in rows:
        per[r["class"]] = per.get(r["class"], 0) + 1
    for c in REQUIRED_CLASSES:
        if per.get(c, 0) < MIN_PER_CLASS:
            v.append("class %s has %d < %d messages" % (c, per.get(c, 0), MIN_PER_CLASS))
    return v


def acceptance(accept_fn, rows):
    """accept_fn(msg) -> bool for the module or the union of an arm's modules."""
    hits = [bool(accept_fn(r["msg"])) for r in rows]
    return hits


def upper_bound(hits, rows, boot=BOOT, seed=SEED):
    """Larger of the Clopper-Pearson bound (messages) and a source-level block bootstrap bound (sources)."""
    n = len(hits)
    k = sum(hits)
    cp = cp_upper(k, n)
    by_src = {}
    for h, r in zip(hits, rows):
        a = by_src.setdefault(r["source"], [0, 0])
        a[0] += h
        a[1] += 1
    srcs = sorted(by_src)
    rng = random.Random(seed)
    rates = []
    for _ in range(boot):
        kk = nn = 0
        for _ in srcs:
            a = by_src[srcs[rng.randrange(len(srcs))]]
            kk += a[0]
            nn += a[1]
        rates.append(kk / float(nn))
    rates.sort()
    bb = rates[int(0.95 * (len(rates) - 1))]
    return {"k": k, "n": n, "rate": k / float(n) if n else 0.0, "cp_upper": cp, "block_bootstrap_p95": bb,
            "upper": max(cp, bb)}


def class_rates(hits, rows):
    out = {}
    for h, r in zip(hits, rows):
        a = out.setdefault(r["class"], [0, 0])
        a[0] += h
        a[1] += 1
    return {c: {"k": a[0], "n": a[1], "rate": a[0] / float(a[1])} for c, a in sorted(out.items())}


def h_x_06(accept_fn, rows, trained_classes=()):
    """Pass iff the upper bound <= LIMIT and no look-alike class the module was not trained on has a rate above LIMIT."""
    viol = audit_set(rows)
    if viol:
        return {"evaluable": False, "violations": viol, "pass": None}
    hits = acceptance(accept_fn, rows)
    ub = upper_bound(hits, rows)
    cr = class_rates(hits, rows)
    bad = [c for c, a in cr.items() if c not in trained_classes and c in REQUIRED_CLASSES and a["rate"] > LIMIT]
    return {"evaluable": True, "bound": ub, "class_rates": cr, "untrained_class_violations": bad,
            "pass": ub["upper"] <= LIMIT and not bad}


def h_x_12(recall_before, recall_after, neg_before, neg_after):
    """Per earlier source: recall may fall by at most NONREG_RECALL_TOL and negative acceptance may not rise
    above its previous value plus LIMIT. Inputs are dicts source -> value. Returns (ok, per-source detail)."""
    detail = {}
    ok = True
    for s in recall_before:
        dr = recall_after[s] - recall_before[s]
        dn = neg_after.get(s, 0.0) - neg_before.get(s, 0.0)
        good = dr >= -NONREG_RECALL_TOL and dn <= LIMIT
        detail[s] = {"recall_delta": dr, "neg_accept_delta": dn, "ok": good}
        ok = ok and good
    return ok, detail


def touched_informational(accept_fn, fams, exclude):
    """Acceptance of the non-target engine-family fixtures. TOUCHED: they are KB sources. Informational only."""
    per = {}
    k = n = 0
    for f, msgs in fams.items():
        if f in exclude:
            continue
        h = sum(bool(accept_fn(m)) for m in msgs)
        per[f] = h / float(len(msgs))
        k += h
        n += len(msgs)
    return {"label": "touched, informational only", "rate": k / float(n) if n else 0.0, "n": n, "per_family": per}
