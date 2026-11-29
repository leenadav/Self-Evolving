"""K-prior experiment: shared code. Python 3.9, standard library only, no network, no LLM.

Imports the M3 generator read-only (research/engineering/m3_generator), family part D, development seeds only, condition E1, stage 1.
Nothing here reads a hidden directory, a key file or a sealed seed: tasks are built in memory by generate.draw, as in
research/baselines/agent_authored/m12_baselines/relation_experiment/relation_experiment.py.

Store = factorised Dirichlet-categorical prior over candidate components:
  P(c) = P(template) * P(vrule | shape) * P(off)
template = the space template id "s<key>.<kind>" (equivalently the space tags shape:<key> + kind:<kind> = ks:<kind>@<key>),
vrule | shape = the space tag vs:<vrule>@<key>, off = the offset slot. Symmetric pseudo-count alpha on every factor.
"""
import collections, hashlib, json, math, os, random, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "..", "..", "..", "engineering", "m3_generator")
sys.path.insert(0, os.path.abspath(GEN))
import generate as G  # noqa: E402
import m3_engine as E  # noqa: E402
import m3_task as T  # noqa: E402
from m3_common import admissible, KIND_SETS  # noqa: E402
from m3_bundle import OFFSETS  # noqa: E402

COND, STAGE, PART = "E1", 1, "D"
ALPHA = 1.0
CHECK_CAP = 5000          # check calls per (task, arm); a task not accepted within the cap is censored at the cap


# ------------------------------------------------------------------ vocabularies (global, from the generator's admissibility table)
def vocab_template():
    return sorted("s%d.%s" % (k, kind) for k in KIND_SETS for kind in {x for x, _ in admissible(k)})


def vocab_vrule(key):
    return sorted({r for _, r in admissible(key)})


VOCAB_OFF = [str(o) for o in OFFSETS]


# ------------------------------------------------------------------ tasks and candidates
def draw(idx, seed, cond=COND):
    return G.draw(cond, STAGE, idx, seed, PART)


def candidates(sp):
    """Every text of the task's space, in the space's own order (the relation experiment's loop), with its components."""
    out = []
    for tp in sp["templates"]:
        kind = tp["text"].split()[1]
        key = int(tp["id"][1:].split(".")[0])
        for site in tp["slots"]["site"]:
            for vr in tp["slots"]["vrule"]:
                for off in tp["slots"]["off"]:
                    text = "%s %s %s %s" % (site["v"], kind, vr["v"], off)
                    out.append({"text": text, "template": tp["id"], "shape": key, "kind": kind, "vrule": vr["v"], "off": off, "site": site["v"],
                                "tags": sorted(set(site["tags"]) | set(vr["tags"]))})
    return out


def task_id(t):
    return {"family": list(t.family), "task_seed": t.seed, "key": t.key, "recipe": list(t.recipe)}


# ------------------------------------------------------------------ the store
def empty_counts():
    return {"template": {}, "vrule_given_shape": {}, "off": {}}


def add_accept(counts, comp):
    c = counts["template"]; c[comp["template"]] = c.get(comp["template"], 0) + 1
    v = counts["vrule_given_shape"].setdefault(str(comp["shape"]), {}); v[comp["vrule"]] = v.get(comp["vrule"], 0) + 1
    o = counts["off"]; o[comp["off"]] = o.get(comp["off"], 0) + 1


def log_pp(counts, comp, alpha=ALPHA):
    """log posterior predictive probability of a candidate's components under the factorised Dirichlet store."""
    ct = counts["template"]; Vt = vocab_template()
    lt = math.log((ct.get(comp["template"], 0) + alpha) / (sum(ct.values()) + alpha * len(Vt)))
    cv = counts["vrule_given_shape"].get(str(comp["shape"]), {}); Vv = vocab_vrule(comp["shape"])
    lv = math.log((cv.get(comp["vrule"], 0) + alpha) / (sum(cv.values()) + alpha * len(Vv)))
    co = counts["off"]
    lo = math.log((co.get(comp["off"], 0) + alpha) / (sum(co.values()) + alpha * len(VOCAB_OFF)))
    return lt + lv + lo


def shuffled_counts(counts, seed):
    """Placebo: within each factor, the same count values permuted across that factor's vocabulary (zeros included), fixed seed."""
    rng = random.Random("kprior-shuffle|%d" % seed)
    out = empty_counts()
    Vt = vocab_template()
    vals = [counts["template"].get(v, 0) for v in Vt]; rng.shuffle(vals)
    out["template"] = {v: n for v, n in zip(Vt, vals) if n}
    for key in sorted(KIND_SETS):
        Vv = vocab_vrule(key); cv = counts["vrule_given_shape"].get(str(key), {})
        vals = [cv.get(v, 0) for v in Vv]; rng.shuffle(vals)
        d = {v: n for v, n in zip(Vv, vals) if n}
        if d:
            out["vrule_given_shape"][str(key)] = d
    vals = [counts["off"].get(v, 0) for v in VOCAB_OFF]; rng.shuffle(vals)
    out["off"] = {v: n for v, n in zip(VOCAB_OFF, vals) if n}
    return out


# ------------------------------------------------------------------ orders
def order_cold(cands):
    return list(range(len(cands)))


def order_prior(cands, counts):
    s = [log_pp(counts, c) for c in cands]
    return sorted(range(len(cands)), key=lambda i: (-round(s[i], 12), i))


def order_mixture(cands, counts, w, rng):
    """Sampling without replacement from w * P_K + (1 - w) * uniform (P_K normalised over the task's space), by exponential keys."""
    s = [log_pp(counts, c) for c in cands]
    m = max(s); p = [math.exp(x - m) for x in s]; z = sum(p)
    n = len(cands)
    q = [w * x / z + (1 - w) / n for x in p]
    keys = [-math.log(1.0 - rng.random()) / qi for qi in q]
    return sorted(range(n), key=lambda i: (keys[i], i))


# ------------------------------------------------------------------ lazy gate with caches and counters
class Gate:
    """check and submit are deterministic, so results are cached across arms; each arm counts its own calls."""

    def __init__(self, t, cands):
        self.t, self.cands = t, cands
        self.ck, self.sb = {}, {}
        self.n_check_eval = 0; self.n_submit_eval = 0

    def check(self, i):
        if i not in self.ck:
            self.ck[i] = self.t.check(self.cands[i]["text"]); self.n_check_eval += 1
        return self.ck[i]

    def submit(self, i):
        if i not in self.sb:
            self.sb[i] = bool(self.t.submit(self.cands[i]["text"], {})); self.n_submit_eval += 1
        return self.sb[i]


def run_order(gate, order, cap=CHECK_CAP, q_budget=G.QUERY_BUDGET):
    """Walk an order: check each candidate; submit those that pass; stop at the first accept, the check cap or the submit budget."""
    checks = subs = 0; wrong = None; acc = None
    for i in order:
        if checks >= cap or subs >= q_budget:
            break
        checks += 1
        if not gate.check(i):
            continue
        subs += 1
        if gate.submit(i):
            acc = i; break
        if wrong is None:
            wrong = i
    return {"accepted": acc is not None, "accepted_index": acc, "check_calls": checks, "submit_calls": subs, "first_wrong_pass": wrong}


def harm(t, cand_text):
    """Share of the hidden-companion negatives whose label the candidate changes (analysis side only)."""
    try:
        fn = E.compile_engine(E.render(t._candidate_model(cand_text)))
    except Exception:
        return 1.0
    bad = 0
    for x in t.comp_neg:
        try:
            bad += fn(x) != t.fE(x)
        except Exception:
            bad += 1
    return bad / float(len(t.comp_neg))


def sha256_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def now():
    return time.time()
