"""Mock reference/tree pair with planted differences, for the M5 arm's self-test (invented here; not any real engine).
Language: integer expressions with + - * / % ( ), hex literals, unary minus; context {"strict": bool}.
Reference = floor-mod, hex literals, strict division by zero is an error, any nesting depth.
Tree (the arm's own engine) has four planted gaps:
  hexlit: 0x literals are an error | negmod: % truncates toward zero | strictdiv: ignores strict (div by zero gives 0)
  deepnest: more than 3 nested parentheses are an error."""
import json, re

ALL_GAPS = frozenset({"hexlit", "negmod", "strictdiv", "deepnest"})

def evaluate(s, ctx, tree):
    """tree: False = the reference; True = the tree with all four planted gaps; a set = the tree with those gaps active
    (plus the optional regression 'plusbug', which makes + subtract)."""
    act = ALL_GAPS if tree is True else (frozenset(tree) if tree else frozenset())
    toks = re.findall(r"0x[0-9a-fA-F]+|\d+|[-+*/%()]|\S", s)
    pos = [0]; depth = [0]
    class E(Exception): pass
    def peek(): return toks[pos[0]] if pos[0] < len(toks) else None
    def eat(): pos[0] += 1; return toks[pos[0] - 1]
    def atom():
        t = peek()
        if t is None: raise E("eof")
        if t == "-": eat(); return -atom()
        if t == "(":
            eat(); depth[0] += 1
            if "deepnest" in act and depth[0] > 3: raise E("deep")
            v = expr(); depth[0] -= 1
            if peek() != ")": raise E("paren")
            eat(); return v
        if re.fullmatch(r"0x[0-9a-fA-F]+", t):
            if "hexlit" in act: raise E("hex")
            return int(eat(), 16)
        if t.isdigit(): return int(eat())
        raise E("tok")
    def term():
        v = atom()
        while peek() in ("*", "/", "%"):
            op = eat(); r = atom()
            if op == "*": v *= r
            elif r == 0:
                if ctx.get("strict") and "strictdiv" not in act: raise E("div0")
                v = 0
            elif op == "/": v = v // r
            elif "negmod" in act: v = int(abs(v) % abs(r)) * (1 if v >= 0 else -1)
            else: v = v % r
        return v
    def expr():
        v = term()
        while peek() in ("+", "-"):
            op = eat(); r = term(); v = v + r if (op == "+" and "plusbug" not in act) else v - r
        return v
    try:
        v = expr()
        if pos[0] != len(toks): raise E("trail")
        return ("val", v)
    except E as e:
        return ("err", str(e))
    except RecursionError:
        return ("err", "rec")

def label(s, ctx):
    """Which planted gap(s) the (input, ctx) pair triggers (mock-only ground truth, never used by the arm)."""
    r, t = evaluate(s, ctx, False), evaluate(s, ctx, True)
    if r == t: return None
    if "0x" in s: return "hexlit"
    if t[0] == "err" and t[1] == "deep": return "deepnest"
    if ctx.get("strict") and r == ("err", "div0"): return "strictdiv"
    return "negmod"

def raw_oracle(data, ctx):
    try: s = data.decode()
    except Exception: return "differs"
    return "same" if evaluate(s, ctx, False) == evaluate(s, ctx, True) else "differs"

POOL = [(e, {"strict": b}) for e in ("1 + 2", "3 * (4 + 5)", "10 / 3", "7 % 3", "(1 + 2) * (3 - 1)", "2 * 3 * 4",
        "100 - 58 + 7", "(8 / 2) / 2", "5 % 2 + 1", "((2 + 3) * 4)", "9 - 4 * 2", "6 / 3 + 6 % 4", "12 * (2 + (3 - 1))",
        "1 - 2 - 3", "(4)", "20 / 5 / 2", "15 % 4", "3 + 4 * (5 - 2)") for b in (False, True)]

class MockGrammar:
    """Abstract-interface grammar for the mock: edits toggle gap fixes; decoys do nothing or add a regression.
    The oracle the arm sees is the tree as DEPLOYED (the harness runs the arm's engine at the fixed artifact path)."""
    def __init__(self): self.deployed = ALL_GAPS
    def initial_state(self): return frozenset(ALL_GAPS)
    def deploy(self, state): self.deployed = frozenset(state)
    def raw(self, data, ctx):
        s = data.decode()
        return "same" if evaluate(s, ctx, self.deployed) == evaluate(s, ctx, False) else "differs"
    def candidate_edits(self, site): return [("fix", g) for g in sorted(ALL_GAPS)] + [("noop", 0), ("break", "plusbug")]
    def apply(self, state, e):
        if e[0] == "fix": return frozenset(state - {e[1]})
        if e[0] == "break": return frozenset(state | {e[1]})
        return state
    def verify(self, state, site, env):
        # accept rule: the oracle says same on the site (1 oracle call), and the unit tests pass (1 unit run): here the
        # unit tests are the pool inputs the baseline tree already passes
        if env.ask(site["input"].encode(), site["ctx"]) != "same": return False
        env.unit_run()
        return all(evaluate(p, c, state) == evaluate(p, c, False) for p, c in POOL if evaluate(p, c, True) == evaluate(p, c, False))

def fix_test(m):
    import fix_step
    runs = []; requests = []                       # the mock harness counts EVERY request that reaches it, refused ones too
    def counting(g, refuse_every=0):
        def raw(data, ctx):
            requests.append(1)
            if refuse_every and len(requests) % refuse_every == 0: return None      # a refused call: no answer, still counted
            return g.raw(data, ctx)
        return raw
    for _ in range(3):
        g = MockGrammar(); requests.clear(); runs.append(fix_step.pipeline(counting(g), POOL, g, unit_cap=60, seed=0, q=m.Q))
        assert len(requests) == runs[-1]["oracle_calls_total"] <= m.Q, (len(requests), runs[-1]["oracle_calls_total"])
    g = MockGrammar(); requests.clear(); rf = fix_step.pipeline(counting(g, refuse_every=7), POOL, g, unit_cap=60, seed=0, q=m.Q)
    assert len(requests) == rf["oracle_calls_total"] <= m.Q, "with refusals: %d requests vs %d" % (len(requests), rf["oracle_calls_total"])
    assert rf["search_calls"] <= fix_step.Q_SEARCH
    assert len({json.dumps(x["fix"]["kept"]) for x in runs}) == 1, "fix step not deterministic"
    r = runs[0]; f = r["fix"]
    assert r["oracle_calls_total"] <= m.Q, "Q exceeded: %d" % r["oracle_calls_total"]
    assert r["search_calls"] + f["fix_oracle_calls"] == r["oracle_calls_total"]
    assert "plusbug" not in f["final_state"], "a regression was kept"
    fixed = ALL_GAPS - f["final_state"]; assert len(fixed) >= 1, fixed
    assert f["unit_runs"] <= 60
    g = MockGrammar(); tiny = fix_step.pipeline(g.raw, POOL, g, unit_cap=2, seed=0, q=m.Q)
    assert tiny["fix"]["unit_runs"] <= 2, "unit cap exceeded"
    g = MockGrammar(); small = fix_step.pipeline(g.raw, POOL, g, unit_cap=60, seed=0, q=40)
    assert small["oracle_calls_total"] <= 40, "Q=40 exceeded"
    print("fix step ok: total oracle calls %d of %d (search %d, fix verification %d), unit runs %d of cap 60, kept %d edits, gaps removed %s, "
          "determinism 3/3, regression decoy rejected, caps hold at Q=40 and unit cap 2; sites found (%d) is a diagnostic, not a score"
          % (r["oracle_calls_total"], m.Q, r["search_calls"], f["fix_oracle_calls"], f["unit_runs"], len(f["kept"]), sorted(fixed), r["sites_found_diagnostic"]))

def self_test(m):
    import hashlib
    reps = []
    for i in range(3):
        reps.append(m.run(raw_oracle, POOL, seed=0))
    h = [hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest() for r in reps]
    assert len(set(h)) == 1, "not deterministic over 3 reps: %s" % h
    r = reps[0]
    assert r["calls"] <= m.Q, "budget exceeded: %d" % r["calls"]
    found = {label(x["input"], x["ctx"]) for x in r["sites"]} - {None}
    assert all(label(x["input"], x["ctx"]) for x in r["sites"]), "a reported site does not differ"
    # a different seed is a different (also deterministic) run
    r2 = m.run(raw_oracle, POOL, seed=1)
    found2 = {label(x["input"], x["ctx"]) for x in r2["sites"]} - {None}
    planted = {"hexlit", "negmod", "strictdiv", "deepnest"}
    assert len(found) >= 2, "recall too low: %s" % found
    # cap test: a 10-call cap is never exceeded, and a refusing oracle counts calls and yields no sites
    assert m.run(raw_oracle, POOL, seed=0, q=10)["calls"] <= 10
    rr = m.run(lambda d, c: None, POOL, seed=0, q=25); assert rr["calls"] == 25 and rr["refused"] == 25 and not rr["sites"]
    # oversize input is not sent
    o = m.Oracle(raw_oracle, 5); assert o.ask(b"x" * 3000, {}) is None and o.n == 0
    per = [sorted({label(x["input"], x["ctx"]) for x in m.run(raw_oracle, POOL, seed=k)["sites"]} - {None}) for k in range(6)]
    # file protocol against a threaded mock harness (answers by atomic rename; request 3 is refused: no file)
    import os, tempfile, threading, time
    wd = tempfile.mkdtemp(); os.makedirs(wd + "/req"); os.makedirs(wd + "/ans"); stop = []; order_bad = []
    def harness():
        n = 1
        while not stop:
            pi, pc = "%s/req/%d.in" % (wd, n), "%s/req/%d.ctx" % (wd, n)
            if os.path.exists(pi) and not os.path.exists(pc):
                order_bad.append(n)                      # .in must never appear before .ctx
            if os.path.exists(pi) and os.path.exists(pc):
                if n != 3:
                    w = raw_oracle(open(pi, "rb").read(), json.load(open(pc)))
                    open("%s/ans/.t%d" % (wd, n), "w").write(w.ljust(15) + "\n"); os.rename("%s/ans/.t%d" % (wd, n), "%s/ans/%d.txt" % (wd, n))
                n += 1
            else: time.sleep(0.005)
    th = threading.Thread(target=harness, daemon=True); th.start()
    fr = m.run(m.file_oracle(wd, ans_timeout=0.5), POOL[:6], seed=0, q=12); stop.append(1)
    assert fr["calls"] == 12 and fr["refused"] == 1, (fr["calls"], fr["refused"])
    assert not order_bad, "an .in file appeared before its .ctx: %s" % order_bad
    # minimised sites are short
    print("self-test ok: determinism 3/3 (sha %s), calls %d of %d, planted found seed0 %s of %s; seeds 0-5 recall %s; sites %d, mean len %.1f"
          % (h[0][:12], r["calls"], m.Q, sorted(found), sorted(planted), per, len(r["sites"]),
             sum(len(x["input"]) for x in r["sites"]) / max(1, len(r["sites"]))))
    fix_test(m)
    return 0
