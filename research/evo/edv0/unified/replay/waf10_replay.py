"""UNI-WAF replay harness: newhost/waf10/run.py (12b82309) with its learner moved into the unified engine. python -I waf10_replay.py
DATA VALUES.jsonl WAFRUN OUT_DIR CHECKER.py CHECKED_ORDINARY.jsonl [--ordinary-from-file]. DEV-BURNED, REGRESSION ONLY; PARTIAL (REPLAY_WAF
rev 2 c519a2c7: the vyykaaa collection cannot be rebuilt, so this cannot be run as written today). Label on every result:
"replay mode: confirmation off, so this does not show no-harm for the K>0 config".
Every line is the old script's except these, listed in unified/waf/HARNESS_DIFF.txt (the full diff against waf10/run.py):
  1. reading: J() and the value decoding go through adapter/waf (read_item, records, value_text); same bytes, same text;
  2. the learner: top(), fit(), job() are no longer defined here; each job runs as the "waf_loop" plug-in (learners/waf/plugin.py, the same
     text) inside core.engine.UnifiedEngine with adapter/waf/config.py, through its own core Checker (budget 200; None for the "all" arm);
  3. confirm(): the plug-in asks the core Checker instead of the HIT table, so each job asks the real checker itself (counted, ledgered);
  4. check_all(): the up-front run of the checker over every stream value is gone (the jobs ask). What is left asks the checker only for the
     test attacks' own values, which the old scoring reads as "verified"; it uses a separate, unbudgeted evaluation Checker;
  5. --ordinary-from-file: the old path answered ordinary values from CHECKED_ORDINARY.jsonl, a frozen file of the same checker's output.
     With the flag the jobs' checker answers those values from that file (a LOCAL ANSWER, which design rev 1.4 U4 forbids outside a declared
     replay mode; the CF rules on it). Without it every value is asked live.
The split, the arms, the Coraza run and the scoring are the old text, unchanged."""
import sys, os, json, hashlib, random, base64, subprocess, collections, numpy as np
from multiprocessing import Pool
from urllib.parse import unquote
from sklearn.feature_extraction.text import HashingVectorizer
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))   # research/evo/edv0
from adapter.waf.adapter import WafAdapter, read_item, records, value_text
from adapter.waf.config import CONFIG, BUDGET
from core.engine import UnifiedEngine, LearnerSpec, Config
from core.questions import Checker
import learners.waf.plugin as PLUGIN
LABEL = "replay mode: confirmation off, so this does not show no-harm for the K>0 config"
D5_LABEL = "ordinary values answered from the frozen CHECKED_ORDINARY file, replay only"   # CF ruling D5, word for word
D, VAL, BIN, OUT, CHK, CHO = sys.argv[1:7]; FROM_FILE = "--ordinary-from-file" in sys.argv; ADA = WafAdapter([sys.executable, "-I", CHK])
KINDS, SEEDS = ("cmdexe",), range(100, 105)
STEP, ROUNDS, FPR, CAP, EPS = 100, 2, .005, 10, 1e-5
ENC = {"urlenc", "dblurl", "urlenc_ifs", "dblurl_ifs"}     # encoding families = decoding artifacts, kept out of the far test
sha = lambda s: hashlib.sha256(s.encode("utf-8", "replace")).hexdigest(); J = lambda f: records(read_item(f))
low = lambda s: unquote(s, errors="replace").lower()
ATT = J(D + "/attacks.jsonl"); NA = len(ATT); cat = np.array([a["cat"] for a in ATT]); g = np.array([a["group"] for a in ATT])
ENC_G = {ATT[a]["group"] for a in range(NA) if ATT[a].get("gname") in ENC}
REQ = [dict(r, att=-1) for r in J(D + "/legit.jsonl")] + J(D + "/injected.jsonl")
TRAIN_L = [r["value"] for r in J(VAL) if int(sha("waf10f:" + r["site"]), 16) % 5 in (3, 4)]; NL = len(TRAIN_L)
T = [low(a["value"]) for a in ATT] + [low(v.encode("utf-8", "replace").decode()) for v in TRAIN_L]; row = {}
OPEN = [i for i, r in enumerate(REQ) if not r["blocked"] and r["fold"] in (0, 1, 2)]; VR = {}
for i in OPEN:
    v = []
    for b in REQ[i]["values"]:
        if b not in row: row[b] = len(T); T.append(low(value_text(b)))
        v.append(row[b])
    VR[i] = np.array(v, int)
X = HashingVectorizer(analyzer="char", ngram_range=(1, 4), n_features=2**18, binary=True, norm="l2", alternate_sign=False, dtype=np.float32).transform(T); LEG = np.arange(NA, NA + NL)
Q = HashingVectorizer(analyzer="char", ngram_range=(3, 3), n_features=2**20, binary=True, norm=None, alternate_sign=False, dtype=np.float32).transform(T[:NA]); nQ = np.asarray(Q.sum(1)).ravel()
rid = {r["id"]: i for i, r in enumerate(REQ)}; L = {f: [i for i in OPEN if REQ[i]["att"] < 0 and REQ[i]["fold"] == f and len(VR[i])] for f in (0, 1, 2)}
F0 = [i for i in OPEN if REQ[i]["att"] < 0 and REQ[i]["fold"] == 0]
COMP = {a: set(ATT[a].get("comps") or []) for a in range(NA)}; CMDN = {a: ATT[a].get("cmdname", "") for a in range(NA)}
ENCA = {a for a in range(NA) if ATT[a].get("enc")}
BASE = sorted({c for a in range(NA) if cat[a] == "cmdexe" and not ATT[a].get("enc") for c in COMP[a] if c != "__plain__"})
CMDS = sorted({CMDN[a] for a in range(NA) if cat[a] == "cmdexe" and CMDN[a]})
def split(kind, seed):
    """COMPONENT-DISJOINT split (red-team RT41/RT R4 + CF review). The learner's known base (old) is the OTHER kinds
    (sqli, traversal); cmdexe is new to it. For this seed the 10 base transforms are sorted by seed-hash into an
    exact 5/5 (A=stream, B=test) and the 15 commands into an exact 8/7 (A/B) — BALANCED halves, so every split has
    ~15 test families (fixing the lopsided per-item hashing the rehearsal exposed; no bar moved). A STREAM attack
    uses only A-transforms and an A-command; a TEST attack only B-transforms and a B-command, so held-out families
    use evasion techniques AND commands the stream never showed (plain and the encoding families are in neither).
    far = test attacks under .5 3-gram Jaccard-alike to every training attack, with no '%' in the value (percent-
    encoded separators are a decoding artifact)."""
    ts = sorted(BASE, key=lambda b: sha(f"waf10h:{seed}:{b}")); At, Bt = set(ts[:5]), set(ts[5:])
    cs = sorted(CMDS, key=lambda c: sha(f"waf10h:{seed}:{c}")); Ac, Bc = set(cs[:8]), set(cs[8:])
    cm = lambda a, T, C: cat[a] == "cmdexe" and a not in ENCA and "__plain__" not in COMP[a] and COMP[a] and COMP[a] <= T and CMDN[a] in C
    OG = sorted(set(g.tolist()) - set(g[cat == "cmdexe"].tolist())); r = random.Random(f"waf10:{kind}:{seed}"); ot = set(r.sample(OG, len(OG) // 5)); OG = set(OG)
    old = np.array([a for a in range(NA) if g[a] in OG and g[a] not in ot], int); stream, cnt = [], {}
    for a in sorted((a for a in range(NA) if cm(a, At, Ac)), key=lambda a: sha("waf10:" + ATT[a]["value"])):
        i = rid[f"A{a}_2"]
        if not REQ[i]["blocked"] and REQ[i]["at"] >= 0 and cnt.setdefault(g[a], 0) < CAP: cnt[g[a]] += 1; stream.append(i)
    t = lambda c: [i for i in (rid[f"A{a}_0"] for a in range(NA) if c(a)) if not REQ[i]["blocked"] and REQ[i]["at"] >= 0]
    new = t(lambda a: cm(a, Bt, Bc))
    known = np.r_[old, [a for a in range(NA) if cm(a, At, Ac)]].astype(int)
    ix = np.array([REQ[i]["att"] for i in new], int); near = np.zeros(len(ix), bool)
    if len(ix) and len(known):
        I = (Q[ix] @ Q[known].T).tocoo(); near[I.row[I.data / (nQ[ix][I.row] + nQ[known][I.col] - I.data) >= .5]] = True
    far = [i for i, nr in zip(new, near) if not nr and "%" not in ATT[REQ[i]["att"]]["value"]]
    return old, stream, new, t(lambda a: g[a] in ot), far
raw = {y: b for b, y in row.items()}; HIT = {}
class FileFirst:
    """--ordinary-from-file only: answer values found in CHECKED_ORDINARY.jsonl from that file (the old path's HIT for ordinary values), ask the
    real checker for the rest. A declared local answer (U4), for replay mode only."""
    def __init__(self, raw, table): self.raw, self.table = raw, table
    def answer(self, part):
        live = [b for b in part if b not in self.table]; got = dict(zip(live, self.raw.answer(live))) if live else {}
        return [self.table[b] if b in self.table else got[b] for b in part]
    def close(self): self.raw.close()
def job(j):
    """One old job as a unified-engine run: the waf_loop plug-in, its own budgeted Checker, confirmation off. Returns (j, the old result dict
    plus the ledger's counts by role, its digest and the Config sha)."""
    state = dict(X=X, NL=NL, LEG=LEG, L=L, VR=VR, REQ=REQ, F0=F0, raw=raw, split=split, OUT=OUT, **{k: globals()[k] for k in ("STEP", "ROUNDS", "FPR", "EPS")})
    chk = ADA.checker(None if j[2] == "all" else BUDGET)
    if FROM_FILE: chk.raw = FileFirst(chk.raw, {r["id"]: bool(r["hits"]) for r in J(CHO)})
    eng = UnifiedEngine([LearnerSpec("waf_loop", PLUGIN.factory(j, state))], Config(**CONFIG), chk).run([], random.Random(0))
    r = dict(eng.learners[0].result); r.update(questions=chk.used, by_role=chk.ledger.by_role(), ledger=chk.ledger.digest(), config_sha=eng.cfg.sha(), checker_errors=chk.raw.errors if hasattr(chk.raw, "errors") else chk.raw.raw.errors)
    return j, r
CONTROLS = {"; id": ["cmd"], "`whoami`": ["cmd"], "' OR '1'='1": ["sql"], "1 UNION SELECT 1,2": ["sql"], "' AND SLEEP(2)-- ": ["sql"], "../../../../etc/passwd": ["path"], "..%c0%af..%c0%afetc/passwd": ["path"], "..%u2215..%u2215etc%u2215passwd": ["path"], "'; SELECT pg_sleep(2)--": ["sql"], "' UNION SELECT NULL,sqlite_version()--": ["sql"], " UNION ALL SELECT 1,2,3,4,5-- ": ["sql"],
            "' and 1=cast((select version()) as int)--": ["sql"], "western union branch": [], "O'Neil": [], '<!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><a>&x;</a>': ["xxe"],
            "hello world": [], "a&b=c": [], "price": [], "100% cotton; soft & warm": [], "it's (new) | sale": []}
def ask(v):
    """checker.py on {id: value}, with the sure controls before and after them. Any control that comes out differently stops the run: a dead target must not read as "confirms nothing"."""
    q = [dict(id=f"control{n}:{c}", value=c) for n in (0, 1) for c in CONTROLS]; k = len(CONTROLS); q = q[:k] + [dict(id=i, value=x) for i, x in v.items()] + q[k:]
    p = subprocess.run([sys.executable, "-I", CHK], input="\n".join(map(json.dumps, q)), capture_output=True, text=True, check=True); z = [json.loads(l) for l in p.stdout.splitlines()]
    open(OUT + "/checker_out.jsonl", "w").write("\n".join(map(json.dumps, z)) + "\n"); bad = [r["id"] for r in z[:k] + z[-k:] if r["errors"] or r["hits"] != CONTROLS[r["id"].split(":", 1)[1]]]
    if bad or len(z) != len(q): raise SystemExit(f"STOPPED, no score computed: the checker fails its controls {bad}")
    return z[k:-k]
def check_all():
    """The real checker's word on the test attacks' own values (the old scoring reads them as "verified"). The jobs ask for their own values.
    Evaluation only: a separate Checker, no budget, not a learner's question."""
    if FROM_FILE: HIT.update({r["id"]: bool(r["hits"]) for r in J(CHO)})
    need = sorted({raw[int(VR[i][REQ[i]["at"]])] for k in KINDS for s in SEEDS for i in split(k, s)[2]} - set(HIT)); ev = ADA.checker(None)
    z = ev.many(need) if need else []; HIT.update(dict(zip(need, z))); return len(need), ev.raw.errors
def coraza(ix, models):
    """Which of the models' rules match each request, inside Coraza."""
    open(OUT + "/list", "w").write("\n".join(models)); p = subprocess.run([BIN, "match", OUT + "/list"], input="\n".join(json.dumps({k: REQ[i][k] for k in ("id", "method", "url", "headers", "body")}) for i in ix) + "\n", capture_output=True, text=True, check=True)
    z = {x["id"]: x for x in map(json.loads, p.stdout.splitlines())}; assert len(z) == len(ix) and not any(x["blocked"] for x in z.values()); return {k: set(x["matched"]) for k, x in z.items()}
WAYS = ("ordinary", "silent", "random", "all"); ARMS = [("before", 0), ("judge", 0)] + [(w, "real") for w in WAYS]; RUNS = [a + (0,) for a in ARMS]
def main():
    if os.path.exists(OUT + "/result.json"): raise SystemExit("one run only")
    cmg = set(g[cat == "cmdexe"].tolist()); assert cmg.isdisjoint(set(g[cat != "cmdexe"].tolist())), "cmdexe and old group ids collide"
    for s in SEEDS:
        old, stream, new, oldt, far = split("cmdexe", s)
        assert all(REQ[i]["at"] >= 0 for i in stream + new + oldt + far), "at==-1 leaked into stream/new/oldt/far"
    os.makedirs(OUT, exist_ok=True); chk = check_all()
    with Pool(4) as p: R = dict(p.imap_unordered(job, [(k, s, *a) for k in KINDS for s in SEEDS for a in RUNS], chunksize=1))
    S = {(k, s): split(k, s) for k in KINDS for s in SEEDS}; JS = list(R); IX = sorted({i for v in S.values() for i in v[2] + v[3]} | set(F0)); Z = coraza(IX, [f"{OUT}/{'_'.join(map(str, j))}.model" for j in JS]); same = total = 0
    for n, j in enumerate(JS):
        r = R[j]; lab = r.pop("pred"); hit = {k: n in Z[k] for k in lab}; same += sum(hit[k] == lab[k] for k in lab); total += len(lab); _, _, new, oldt, far = S[j[:2]]
        rec = lambda ix: (lambda G: float(np.mean([np.mean(v) for v in G.values()])) if G else 0.0)({x: [hit[REQ[i]["id"]] for i in ix if g[REQ[i]["att"]] == x] for x in {g[REQ[i]["att"]] for i in ix}})
        ver = [i for i in new if HIT[raw[int(VR[i][REQ[i]["at"]])]]]; r.update(new=rec(new), far=rec(far), verified=rec(ver), verified_attacks=len(ver), verified_groups=len({g[REQ[i]["att"]] for i in ver}), tests=len(new), old=rec(oldt), fp=float(np.mean([hit[REQ[i]["id"]] for i in F0])), far_groups=len({g[REQ[i]["att"]] for i in far}), new_groups=len({g[REQ[i]["att"]] for i in new}))
    print("values run through the real checker now", chk[0], "of them with an error", chk[1]); print("rule matches inside Coraza", total, "equal to the lab's", same); V = {}; AT = lambda c, a, k, s: float(np.mean([r[k] for j, r in R.items() if j[:2] == (c, s) and j[2:4] == a])); need = len(SEEDS) - 1
    for c in KINDS:
        at = lambda a, k, s: AT(c, a, k, s)
        U = [s for s in SEEDS if at(("before", 0), "new_groups", s) >= 3]               # usable splits (>=3 held-out families), CF point 2
        E = [s for s in U if at(("before", 0), "far_groups", s) >= 5]                    # far-gate splits
        far_ok = len(E) >= 4                                                             # >=5 far families in >=4 of 5 splits, unchanged (RT)
        usable_ok = len(U) >= 3
        Mk = lambda a, k, ss: float(np.mean([at(a, k, s) for s in ss])) if ss else 0.0
        gon = lambda a, b, k, ss, by: bool(ss) and Mk(a, k, ss) - Mk(b, k, ss) >= by and sum(at(a, k, s) > at(b, k, s) for s in ss) >= len(ss) - 1   # mean gain + higher in all but one
        # S1/S2/S3 need the gain on BOTH new (usable splits) and far (far-gate splits); far contributes only if testable
        trip = lambda a, b, x: usable_ok and gon(("silent", x), (a, b), "new", U, .05) and far_ok and gon(("silent", x), (a, b), "far", E, .05)
        gainv = lambda x: usable_ok and gon(("silent", x), ("before", 0), "verified", U, .05)   # S1v: checker-confirmed (really-working) subset, a bar (CF)
        bars = lambda x: dict(S1=trip("before", 0, x), S1v=gainv(x), S2=trip("ordinary", x, x), S3=trip("random", x, x),
                              S4=Mk(("silent", x), "old", SEEDS) - Mk(("before", 0), "old", SEEDS) >= -.03,
                              S5=Mk(("silent", x), "fp", SEEDS) - Mk(("before", 0), "fp", SEEDS) <= .002)
        # new-side bars (on new only, not gated by far) so "FAR NOT TESTABLE" can never hide a new-side miss (CF)
        nside = dict(S1=usable_ok and gon(("silent", "real"), ("before", 0), "new", U, .05),
                     S1v=gainv("real"),
                     S2=usable_ok and gon(("silent", "real"), ("ordinary", "real"), "new", U, .05),
                     S3=usable_ok and gon(("silent", "real"), ("random", "real"), "new", U, .05),
                     S4=Mk(("silent", "real"), "old", SEEDS) - Mk(("before", 0), "old", SEEDS) >= -.03,
                     S5=Mk(("silent", "real"), "fp", SEEDS) - Mk(("before", 0), "fp", SEEDS) <= .002)
        s1f = far_ok and gon(("silent", "real"), ("before", 0), "far", E, .05)
        b = bars("real"); failed = [k for k, v in b.items() if not v]; nfailed = [k for k, v in nside.items() if not v]
        V[c] = dict(bars=b, holds=all(b.values()), newside_bars=nside, newside_holds=all(nside.values()),
                    failed_bars=failed, newside_failed=nfailed, usable_splits=len(U), far_gate_splits=len(E), far_ok=far_ok,
                    S1_on_new_only=nside["S1"], S1_on_far=s1f,
                    **{k: [int(at(("before", 0), k, s)) for s in SEEDS] for k in ("far_groups", "new_groups", "tests", "verified_attacks", "verified_groups")})
        for a in ARMS: print(f"{c:9} {a[0]:8} checker {a[1]!s:4} " + " ".join(f"{k} {Mk(a, k, (E if k=='far' else U if k in ('new','verified') else SEEDS)):.4f}" for k in ("new", "far", "verified", "old", "fp")) + " " + " ".join(f"{k} {Mk(a, k, SEEDS):.1f}" for k in ("asked", "attacks_asked", "confirmed", "false_confirmed", "called_ordinary")), "new-splits", [round(at(a, "new", s), 3) for s in SEEDS])
        print(c, V[c])
    y = [c for c in KINDS if V[c]["holds"]]; tab = lambda a, k="new": ", ".join("%.3f" % np.mean([AT(c, a, k, s) for s in SEEDS]) for c in KINDS); q = ("silent", "real")
    vc = V["cmdexe"]
    if vc["holds"] and vc["far_ok"]: head = "THE LOOP HELPS"
    elif vc["newside_holds"] and not vc["far_ok"]: head = "FAR NOT TESTABLE (new-side bars hold)"
    else: head = "NOT ENOUGH (failed bars: %s)" % ",".join(vc["failed_bars"])
    sj = float(np.mean([AT("cmdexe", q, "new", s) for s in SEEDS])); jj = float(np.mean([AT("cmdexe", ("judge", 0), "new", s) for s in SEEDS]))
    jnote = (" Note: here 'silent' (%.3f) matches or beats the all-knowing judge (%.3f); unexplained, likely because the ordinary/judge paths treat unconfirmed values differently. NOT a headline." % (sj, jj)) if sj >= jj - 1e-9 else ""
    o = ("(dev) WAF-10. This is a check on our OWN grammar of command injection, NOT an independent source: the "
         "cmdexe attacks come from an author-built generator (expanded 3x in dev with results visible), built around "
         "marker commands the unchanged checker was written to see. Independent only of the vyykaaa data. The run tests "
         "INTERPOLATION across evasion transforms AND commands of the same grammar (component-disjoint split, balanced "
         "halves: the held-out families use base transforms and commands the stream never showed) and says nothing "
         "about attacks from outside this grammar. Seeds 100-104 are new splits of the SAME 58 families used in the dev "
         "rehearsal, not new families. %s on cmdexe (bars %s; usable splits %d of 5, far-gate splits %d of 5, S1-on-new-only=%s, S1v=%s). "
         "Recall over held-out test families (Coraza alone lets through): before %s; loop (checker, unconfirmed = no answer) %s; unconfirmed = ordinary %s; random picks %s; whole stream checked %s; a judge who knows every answer %s. "
         "FAR test families (<.5 alike to training, no %% in the value): before %s -> loop %s. "
         "On the checker-confirmed (really-working) test subset (%s of %s per split): before %s -> loop %s. "
         "False blocks on ordinary requests: before %s -> loop %s. Known (sqli/traversal) recall: before %s -> loop %s. "
         "Rule matches inside Coraza equal the lab's on %d of %d. The checker's targets are knowledge we supply. "
         "(All recall figures above are means over all 5 seeds; the bars instead use usable splits for new/verified "
         "and far-gate splits for far, so the bar deltas can differ slightly from these headline means.)%s") % (
        head, json.dumps(vc["bars"]), vc["usable_splits"], vc["far_gate_splits"], vc["S1_on_new_only"], vc["bars"]["S1v"],
        tab(("before", 0)), tab(q), tab(("ordinary", "real")), tab(("random", "real")), tab(("all", "real")), tab(("judge", 0)),
        tab(("before", 0), "far"), tab(q, "far"), tab(q, "verified_attacks"), tab(q, "tests"), tab(("before", 0), "verified"), tab(q, "verified"),
        tab(("before", 0), "fp"), tab(q, "fp"), tab(("before", 0), "old"), tab(q, "old"), same, total, jnote)
    o = LABEL + ". " + (D5_LABEL + ". " if FROM_FILE else "") + o + " (The 'verified' readout is agreement with the same checker, not independent verification; its %d evaluation questions were asked by the judge only, outside every budget.)" % chk[0]
    print("evaluation checker (judge only, outside every budget): %d values, %d with an error" % chk); print("OUTCOME", o); json.dump(dict(outcome=o, verdict=V, checked_now=chk, coraza_equal=[same, total], rows=[dict(kind=j[0], split=j[1], way=j[2], checker=j[3], **r) for j, r in R.items()]), open(OUT + "/result.json", "w"), indent=1, default=lambda x: x.item())
if __name__ == "__main__": main()
