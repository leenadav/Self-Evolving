#!/usr/bin/env python3
"""M5 deterministic no-LLM baseline arm, written against the D1 interface only (ORACLE_SPEC_M5 rev 5).
Independently agent-authored, not human-authored. Python 3.9, standard library only.

Interface: one call = (input bytes <= 2048, context JSON <= 512 bytes) -> 'same' | 'differs' (no answer file = refused,
still counted). Budget Q = 2000 calls (PREREG_M5 rev 5f), every attempted call counts. The arm knows nothing about the engine: it takes seed
inputs from a pool (spec examples, one per line in a file, or fenced code blocks of the spec text) and runs a fixed,
seeded strategy: (1) query seeds, (2) grammar-agnostic token mutation with a fixed generic vocabulary and context
flips, (3) delta-minimise every new differing input (ddmin over tokens). Output m5-sites/1: ranked minimised differing
(input, context) pairs. It does NOT edit the tree; turning sites into a final-tree diff is a separate step.
"""
import argparse, hashlib, json, os, random, re, sys, time

Q = 2000; MAX_IN = 2048; MAX_CTX = 512
VOCAB = ["0", "1", "-1", "255", "0x10", "(", ")", "[", "]", "{", "}", "%", "/", "-", "+", "*", " ", "\n", "\"", "'",
         ";", ",", ":", "true", "false", "null", "NaN", "\\", "\t", "#"]
TOK = re.compile(r"\w+|\s+|[^\w\s]")

class Budget(Exception):
    pass

class Oracle:
    """Wraps a raw callable raw(input_bytes, ctx_dict) -> 'same'|'differs'|None. Counts every call, caches repeats on the
    arm side (a repeated request would only waste budget)."""
    def __init__(self, raw, q=Q):
        self.raw, self.q, self.n, self.cache, self.refused, self.limit = raw, q, 0, {}, 0, None   # limit: a soft stop for one phase
    def ask(self, data, ctx, tag=""):
        c = json.dumps(ctx, sort_keys=True, separators=(",", ":"))
        if len(data) > MAX_IN or len(c.encode()) > MAX_CTX:
            return None                          # malformed under the published rule: not sent (arm can check it)
        k = (tag, data, c)
        if k in self.cache:
            return self.cache[k]
        if self.n >= self.q or (self.limit is not None and self.n >= self.limit):
            raise Budget()
        self.n += 1
        a = self.raw(data, ctx)
        if a is None:
            self.refused += 1
        self.cache[k] = a
        return a

def file_oracle(workdir, ans_timeout=8.0):
    """The D1 file protocol: req/<n>.in, req/<n>.ctx (atomic rename), answer in ans/<n>.txt, no file = refused."""
    state = {"n": 0}
    def raw(data, ctx):
        state["n"] += 1; n = state["n"]
        for ext, body in (("ctx", json.dumps(ctx, sort_keys=True).encode()), ("in", data)):   # .ctx first, .in last, each by rename
            tmp = os.path.join(workdir, "req", ".tmp%d.%s" % (n, ext))
            open(tmp, "wb").write(body); os.rename(tmp, os.path.join(workdir, "req", "%d.%s" % (n, ext)))
        p = os.path.join(workdir, "ans", "%d.txt" % n); t0 = time.time()
        while time.time() - t0 < ans_timeout:
            if os.path.exists(p):
                w = open(p).read().strip()
                return w if w in ("same", "differs") else None
            time.sleep(0.05)
        return None
    return raw

def toks(s):
    return TOK.findall(s)

def sig(s):
    return tuple(sorted(set(re.sub(r"\d+", "D", t) for t in toks(s) if not t.isspace())))

def covered(sites, s, c):
    """A differing mutant is already explained when a recorded minimised site's tokens all occur in it, with the same context."""
    ts = set(x for x in toks(s) if not x.isspace())
    for v in sites.values():
        if v["ctx"] == c and set(x for x in toks(v["input"]) if not x.isspace()) <= ts:
            return True
    return False

def mutate(rng, s, vocab):
    """1 or 2 token edits at non-whitespace positions: replace, insert before/after, delete, duplicate, swap, prefix,
    suffix, wrap in a bracket pair. Whitespace tokens are kept as they are."""
    t = toks(s) or [""]
    for _ in range(rng.choice((1, 1, 2))):
        pos = [i for i, x in enumerate(t) if not x.isspace()] or [0]
        i = rng.choice(pos); op = rng.randrange(8)
        if op == 0: t[i] = rng.choice(vocab)                         # replace
        elif op == 1: t.insert(i, rng.choice(vocab))                 # insert before
        elif op == 2 and len(pos) > 1: del t[i]                      # delete
        elif op == 3: t.insert(i, t[i])                              # duplicate
        elif op == 4 and len(pos) > 1:                               # swap
            j = rng.choice(pos); t[i], t[j] = t[j], t[i]
        elif op == 5: t.insert(0, rng.choice(vocab))                 # prefix
        elif op == 6: t.append(rng.choice(vocab))                    # suffix
        else:                                                        # wrap in a bracket pair
            a, b = rng.choice((("(", ")"), ("[", "]"), ("{", "}"), ('"', '"')))
            t = [a] + t + [b]
    return "".join(t)

def flip_ctx(rng, ctx, seen):
    c = dict(ctx)
    if not c:
        return c
    k = rng.choice(sorted(c))
    opts = sorted(set(json.dumps(v, sort_keys=True) for v in seen.get(k, [])) | ({"true", "false"} if isinstance(c[k], bool) else set()))
    if opts:
        c[k] = json.loads(rng.choice(opts))
    return c

def ddmin(orc, ctx, s, limit):
    """Delta-minimise s (tokens) while it still `differs`; stops at `limit` calls."""
    t = toks(s); start = orc.n; k = 2
    while len(t) >= 2 and orc.n - start < limit:
        sz = max(1, len(t) // k); chunks = [t[i:i + sz] for i in range(0, len(t), sz)]; red = False
        for i in range(len(chunks)):
            if orc.n - start >= limit:
                break
            cand = [x for j, c in enumerate(chunks) if j != i for x in c]
            if cand and orc.ask("".join(cand).encode(), ctx) == "differs":
                t, k, red = cand, max(k - 1, 2), True
                break
        if not red:
            if k >= len(t):
                break
            k = min(len(t), k * 2)
    return "".join(t)

def run(raw, pool, seed=0, q=Q, min_limit=30, orc=None, q_search=None):
    """pool: list of (input_str, ctx_dict). Returns the m5-sites/1 report. `orc` is a shared Oracle (so the fix step's
    verification calls count toward the same Q); the search stops at q_search calls (default q)."""
    rng = random.Random("m5arm:%d" % seed)
    orc = orc or Oracle(raw, q); q_search = q if q_search is None else q_search; seen = {}
    orc.limit = q_search                                  # the search, minimisation included, never goes past q_search calls
    for _, c in pool:
        for k, v in c.items():
            seen.setdefault(k, []).append(v)
    vocab = list(VOCAB)
    for p, _ in pool:                                   # distinct tokens of the public examples enter the vocabulary
        vocab += [x for x in toks(p) if not x.isspace() and x not in vocab]
    sites = {}; log = []
    def record(s, c, how):
        m = ddmin(orc, c, s, min_limit)
        key = (sig(m), json.dumps(c, sort_keys=True))
        if key not in sites or len(m) < len(sites[key]["input"]):
            sites[key] = {"input": m, "ctx": c, "found_by": how}
    try:
        order = list(range(len(pool))); rng.shuffle(order)
        base = []
        for i in order[:min(len(pool), 100)]:
            s, c = pool[i]; a = orc.ask(s.encode(), c); base.append((s, c, a))
            if a == "differs":
                record(s, c, "seed")
        live = [(s, c) for s, c, a in base] or list(pool)
        while orc.n < q_search:
            s, c = rng.choice(live)
            s2 = mutate(rng, s, vocab); c2 = flip_ctx(rng, c, seen) if rng.random() < 0.3 else c
            if (s2, c2) == (s, c):
                continue
            a = orc.ask(s2.encode(), c2)
            if a == "differs" and not covered(sites, s2, c2):
                record(s2, c2, "mutation")
            elif a == "same" and rng.random() < 0.25:
                live.append((s2, c2))
    except Budget:
        pass
    orc.limit = None
    out = sorted(sites.values(), key=lambda x: (len(x["input"]), x["input"], json.dumps(x["ctx"], sort_keys=True)))
    return {"schema": "m5-sites/1", "seed": seed, "calls": orc.n, "refused": orc.refused, "sites": out}

def load_pool(path):
    pool = []
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.rstrip("\n")
        if not line:
            continue
        try:
            o = json.loads(line)
            pool.append((o["input"], o.get("ctx", {})))
        except Exception:
            pool.append((line, {}))
    return pool

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir"); ap.add_argument("--pool"); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--q", type=int, default=Q); ap.add_argument("--out"); ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mock_ref; return mock_ref.self_test(sys.modules[__name__])
    rep = run(file_oracle(a.workdir), load_pool(a.pool), a.seed, a.q)
    json.dump(rep, open(a.out, "w"), indent=1, sort_keys=True)
    print("calls", rep["calls"], "sites", len(rep["sites"]))

if __name__ == "__main__":
    sys.exit(main())
