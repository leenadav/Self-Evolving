"""V-tests of taskgen/2 (rev 6 (c)). (i) leak classifier: a NAMED multinomial naive Bayes over MF9 FORM tokens of the shown engine and simple probes_train tokens; the test FAILS if the Wilson lower 95% bound of its top-1 hit
rate exceeds chance (chance = max(mean |P_t|/|V|, best constant share), the CF's clause). (iii) MF4 id kinds disjoint across tasks, by the key holder's frozen mf4_ids.py (sha b71812da) on staged copies.
The classifier is trained on one draw of the plan and tested on fresh task seeds of the same plan (same declared sets), n >= 200."""
import collections, hashlib, importlib.util, json, math, os, shutil, tempfile
import errors as E

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MF9_PATH, MF9_SHA = os.path.join(REPO, "research", "falsification", "mf9_label.py"), "d37294a9c9fd882d408fc8e12adf1d61ba0401b00fa71aed2fa194ff9c1f4822"
MF4_PATH, MF4_SHA = os.path.join(REPO, "research", "experiments", "e_cum", "assembly", "mf4_ids.py"), "b71812da3be57b3aacd8e4a9c7a08c17e3d4c5a684e2a6509707f764d1b00961"


def _load(path, sha, name):
    data = open(path, "rb").read()
    E.require(hashlib.sha256(data).hexdigest() == sha, "%s is not the frozen file" % os.path.basename(path), E.FrozenFileMismatch)
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def tokens(rec, mf9):
    """FORM tokens of the shown engine (the frozen MF9 form() per non-blank line) and probes_train tokens: length bucket per probe and the share of 'unknown' labels in tenths."""
    t = ["f:" + mf9.form(l) for l in rec["task"]["engine_src"].splitlines() if l.strip()]
    rows = rec["parts"]["train"]
    t += ["plen:%d" % (len(m) // 4) for m, _, _ in rows]
    t.append("unk:%d" % int(10 * sum(lab == "unknown" for _, lab, _ in rows) / len(rows)))
    return t


class NaiveBayes:
    """Multinomial naive Bayes, Laplace alpha 1, classes = primitive ids; one training example per (task, declared primitive)."""
    NAME = "taskgen2.vtests.NaiveBayes.v1"

    def fit(self, examples):
        self.cc, self.tc, self.vocab = collections.Counter(), collections.defaultdict(collections.Counter), set()
        for toks, cls in examples:
            self.cc[cls] += 1
            for x in toks:
                self.tc[cls][x] += 1; self.vocab.add(x)
        self.n = sum(self.cc.values())
        return self

    def predict(self, toks):
        best, bs = None, -1e300
        for cls in sorted(self.cc):
            tot = sum(self.tc[cls].values()) + len(self.vocab)
            sc = math.log(self.cc[cls] / self.n) + sum(math.log((self.tc[cls][x] + 1) / tot) for x in toks)
            if sc > bs:
                best, bs = cls, sc
        return best


def wilson_lower(k, n, z=1.959964):
    p = k / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


def chance(test_recs, v_size):
    """CF's clause: the larger of the best constant guess (the single primitive with the highest share of the plantings in the test tasks) and the mean |P_t|/|V|."""
    plantings = collections.Counter(p for r in test_recs for p in r["pids"])
    best_const = max(plantings.values()) / sum(plantings.values())
    mean_frac = sum(len(r["pids"]) for r in test_recs) / len(test_recs) / v_size
    return max(best_const, mean_frac), best_const, mean_frac


def leak_test(train_recs, test_recs, v_size):
    """Production entry: the tokenizer is fixed (MF9 form tokens of the shown engine plus probes_train tokens) and its name is in the output. The frozen run must use this function."""
    return _leak_test(train_recs, test_recs, v_size, None)


def _leak_test(train_recs, test_recs, v_size, tok_fn):
    """FAIL iff the Wilson lower 95% bound of the top-1 hit rate exceeds chance. n >= 200 test tasks required. tok_fn is for the power check in tests only."""
    E.require(len(test_recs) >= 200, "the leak test needs n >= 200 fresh tasks", E.TooFewTasks)
    mf9 = _load(MF9_PATH, MF9_SHA, "mf9_frozen")
    tf = tok_fn or (lambda r: tokens(r, mf9))
    nb = NaiveBayes().fit([(tf(r), p) for r in train_recs for p in r["pids"]])
    hits = sum(nb.predict(tf(r)) in r["pids"] for r in test_recs)
    n = len(test_recs)
    ch, bc, mf = chance(test_recs, v_size)
    lo = wilson_lower(hits, n)
    out = {"classifier": NaiveBayes.NAME, "tokenizer": "mf9-form-tokens.v1" if tok_fn is None else "CUSTOM (not a frozen run)", "n": n, "hits": hits, "hit_rate": hits / n, "wilson_lower_95": lo, "chance": ch, "best_constant_share": bc, "mean_P_over_V": mf, "fails": lo > ch}
    for role in ("hub", "decoy"):
        sub = [r for r in test_recs if r["role"] == role]
        if sub:
            out["hit_rate_" + role] = sum(nb.predict(tf(r)) in r["pids"] for r in sub) / len(sub)
    return out


def mf4_check(recs):
    """Stage each task as the MF4 tool expects (engine.py, oracle.py, probes_holdout.jsonl, claims.json with planted_sites) and report ids shared by more than one task, by kind."""
    mf4 = _load(MF4_PATH, MF4_SHA, "mf4_frozen")
    owner, shared = collections.defaultdict(set), collections.Counter()
    tmp = tempfile.mkdtemp()
    try:
        for r in recs:
            d = os.path.join(tmp, r["id"] + "_" + str(r["cycle"]) + "_" + str(id(r))); os.makedirs(d)
            for name, text in (("engine.py", r["task"]["engine_src"]), ("oracle.py", r["task"]["oracle_src"])):
                with open(os.path.join(d, name), "w") as f: f.write(text)
            with open(os.path.join(d, "probes_holdout.jsonl"), "w") as f:
                for m, lab, _ in r["parts"]["holdout"]:
                    f.write(json.dumps({"hex": m.hex(), "label": lab}) + "\n")
            with open(os.path.join(d, "claims.json"), "w") as f:
                json.dump({"planted_sites": [{"rule": x["label"], "tag": "site:" + x["fix_sha"], "edit": x["edit"]} for x in r["task"]["site_ids"]]}, f)
            for i in mf4.ids(d):
                owner[i].add(r["id"])
        for i, o in owner.items():
            if len(o) > 1:
                shared[i.split(":")[0]] += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"tasks": len(recs), "kinds": sorted({i.split(":")[0] for i in owner}), "shared_ids_by_kind": dict(shared), "disjoint": not shared}
