"""B-V11T (rev 6.1 section 10): a traffic-only baseline for taskgen/2 tasks. DRAFT for the CF to read and hash; nothing here is frozen.

INPUTS of the ranker (the only ones): the shown `engine.py` (its condition lines: the lines inside each `if ( ... ):` block of classify) and the `hex` field of `probes_train.jsonl`.
It never reads labels (leg B-V11T), provenance tags (leg B-V11T only), probes_holdout, the oracle, declared lists or claims.json.
The scorer (separate function `score_task`) additionally gets the gap line from the key-holder side; the ranker never sees it.
Constants are read from the Theorist's BV11T_CONSTANTS_AND_MARKER_SPEC.json (SALT, top_k_tests, bootstrap), never hard-coded here.

line score r_i = share of probes_train on which the line's condition is true (an IndexError counts as false).
Directions: "asc"  = ascending in r_i (rarely true first);
            "dist" = largest |r_i - median(r)| first.
Ties: sha256(SALT + str(line index)) ascending, among lines of equal key.
Leg -p input: one provenance tag per probes_train line in file order, supplied from the key holder's claims.json; a length mismatch raises (run_pool checks it against the file).
Marker/control limit (see bv11t_marker.py): the planted-leak control covers literal-equality gap lines only, so the check "detects strong leaks only" and cannot see a natural rare gap line.
d_i = hit_i - chance_i, hit_i = 1 if the gap line is in the top k, chance_i = min(k, M_i) / M_i.
"""
import ast, hashlib, json, os, random, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_constants(path, pinned_sha256):
    """No default path and no default sha: the caller passes the sha256 recorded in the ledger entry; a mismatch raises."""
    raw = open(path, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    if not pinned_sha256 or sha != pinned_sha256:
        raise ValueError("constants file sha256 %s does not match the pinned %s" % (sha, pinned_sha256))
    c = json.loads(raw)
    if not c.get("baseline", {}).get("SALT"):
        raise ValueError("constants file has no SALT")
    return c, sha


def condition_lines(engine_src):
    """[(index, expr)] of the condition lines of every block `if (` ... `):` in order of appearance."""
    out, inblock = [], False
    for ln in engine_src.splitlines():
        s = ln.strip()
        if s == "if (":
            inblock = True
        elif inblock and s == "):":
            inblock = False
        elif inblock:
            e = s[4:] if s.startswith("and ") else s
            out.append((len(out), e))
    return out


def line_labels(engine_src):
    """Label of the rule each condition line sits in: the `return '<label>'` that follows its block. Same order and length as condition_lines."""
    out, cur, inblock = [], 0, False
    lines = engine_src.splitlines()
    pending = 0
    for ln in lines:
        s = ln.strip()
        if s == "if (":
            inblock, pending = True, 0
        elif inblock and s == "):":
            inblock = False
            out.append(None)  # placeholder separator, removed below
        elif inblock:
            pending += 1
            out.append("?")
        elif s.startswith("return '") and out and out[-1] is None:
            lab = s[len("return '"):-1]
            out.pop()
            j = len(out) - 1
            while j >= 0 and out[j] == "?":
                out[j] = lab; j -= 1
    return out


_PRE = ("def _u8(m, o):\n    if o < 0 or o >= len(m):\n        raise IndexError(o)\n    return m[o]\n"
        "def _u16le(m, o):\n    if o < 0 or o + 2 > len(m):\n        raise IndexError(o)\n    return m[o] | (m[o + 1] << 8)\n")


_OK_NODES = (ast.Expression, ast.Compare, ast.BoolOp, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Load, ast.Constant, ast.Tuple,
             ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn, ast.And, ast.Or, ast.Not,
             ast.BitAnd, ast.BitOr, ast.BitXor, ast.Add, ast.Sub, ast.LShift, ast.RShift, ast.Invert, ast.USub)


def check_expr(e):
    """AST whitelist for an engine condition line: ints, tuples, comparisons, boolean and bit/arith operators, and calls to _u8, _u16le, len only on the name m (as the renderer emits).
    Anything else raises, so a malformed engine text cannot run code in the scorer."""
    tree = ast.parse(e, mode="eval")
    for n in ast.walk(tree):
        if not isinstance(n, _OK_NODES):
            raise ValueError("engine line not allowed: %r (%s)" % (e, type(n).__name__))
        if isinstance(n, ast.Constant) and not isinstance(n.value, int):
            raise ValueError("engine line has a non-int constant: %r" % e)
        if isinstance(n, ast.Call):
            if not (isinstance(n.func, ast.Name) and n.func.id in ("_u8", "_u16le", "len", "sum") and not n.keywords):
                raise ValueError("engine line calls something else: %r" % e)
        if isinstance(n, ast.Name) and n.id not in ("m", "_u8", "_u16le", "len", "sum"):
            raise ValueError("engine line uses a name other than m: %r" % e)
    return e


def compile_lines(lines):
    ns = {}
    exec(_PRE, ns)
    fns = []
    for _, e in lines:
        check_expr(e)
        fns.append(eval("lambda m: (" + e + ")", ns))
    return fns


def truth_rates(lines, probes_hex):
    fns = compile_lines(lines)
    ms = [bytes.fromhex(h) for h in probes_hex]
    out = []
    for f in fns:
        t = 0
        for m in ms:
            try:
                t += bool(f(m))
            except IndexError:
                pass
        out.append(t / float(len(ms)))
    return out


def _tie(salt, i):
    return hashlib.sha256((salt + str(i)).encode()).hexdigest()


def rank(rates, salt, direction):
    med = statistics.median(rates)
    if direction == "asc":
        key = lambda i: (rates[i], _tie(salt, i))
    elif direction == "dist":
        key = lambda i: (-abs(rates[i] - med), _tie(salt, i))
    else:
        raise ValueError(direction)
    return sorted(range(len(rates)), key=key)


def rank_p(rates, labels, tags, salt, direction):
    """Leg B-V11T-p (constants file v6, provenance_leg_rule). tags: one provenance tag per probe of probes_train (from the key holder's claims.json).
    c_L = number of probes tagged pos:L or mut:L; labels ordered by c_L descending, ties sha256(SALT + label) ascending; lines of the first label first, ..., then lines of no label;
    inside a label (and the no-label group) the leg's direction rule, with the median taken over ALL lines of the task."""
    c = {}
    for t in tags:
        if t.startswith("pos:") or t.startswith("mut:"):
            c[t[4:]] = c.get(t[4:], 0) + 1
    med = statistics.median(rates)
    inner = (lambda i: (rates[i], _tie(salt, i))) if direction == "asc" else (lambda i: (-abs(rates[i] - med), _tie(salt, i)))
    labs = sorted({l for l in labels if l is not None}, key=lambda l: (-c.get(l, 0), hashlib.sha256((salt + l).encode()).hexdigest()))
    order = []
    for l in labs:
        order += sorted([i for i, x in enumerate(labels) if x == l], key=inner)
    order += sorted([i for i, x in enumerate(labels) if x is None], key=inner)
    return order


def score_p(ranked, labels, gap_index, ks=(1, 3, 10)):
    """Leg -p scorer: hit as usual; chance = the label-restricted min(k, M_label)/M_label (the reading), all-line chance reported beside it."""
    M = len(ranked)
    ml = sum(1 for x in labels if x == labels[gap_index])
    pos = ranked.index(gap_index)
    return {k: (int(pos < k), min(k, ml) / float(ml), min(k, M) / float(M)) for k in ks}


def read_hex(task_dir):
    """The hex field only; the label field is never touched."""
    hs = []
    for ln in open(os.path.join(task_dir, "probes_train.jsonl")):
        if ln.strip():
            hs.append(json.loads(ln)["hex"])
    return hs


def rank_task(task_dir, salt, direction):
    lines = condition_lines(open(os.path.join(task_dir, "engine.py")).read())
    rates = truth_rates(lines, read_hex(task_dir))
    return lines, rates, rank(rates, salt, direction)


def score_task(ranked, gap_index, ks=(1, 3, 10)):
    """Scorer side. gap_index: index of the changed line (from the key-holder side). Returns {k: (hit, chance)}."""
    M = len(ranked)
    pos = ranked.index(gap_index)
    return {k: (int(pos < k), min(k, M) / float(M)) for k in ks}


def gap_index_from_diff(engine_src, oracle_src):
    """Key-holder side: the index of the condition line whose text differs between engine and oracle (exactly one must)."""
    a = [e for _, e in condition_lines(engine_src)]
    b = [e for _, e in condition_lines(oracle_src)]
    if len(a) != len(b):
        raise ValueError("engine and oracle have different numbers of condition lines")
    d = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    if len(d) != 1:
        raise ValueError("expected exactly one differing line, found %d" % len(d))
    return d[0]


def family_bootstrap_lower(d, families, resamples, seed, q=0.025):
    """Lower 95% bound of mean(d) with families resampled as units. d: list of floats; families: list of family ids (same length)."""
    fam = {}
    for x, f in zip(d, families):
        fam.setdefault(f, []).append(x)
    keys = sorted(fam, key=str)
    rng = random.Random(seed)
    means = []
    for _ in range(resamples):
        tot, n = 0.0, 0
        for _ in keys:
            xs = fam[keys[rng.randrange(len(keys))]]
            tot += sum(xs); n += len(xs)
        means.append(tot / n)
    means.sort()
    return means[int(q * resamples)], sum(d) / len(d)


def run_pool(rows, constants):
    """rows: [{task_dir, gap_index, family}]. `family` is supplied by the key holder: the declared primitive of the task (a decoy is its own family); a row without it is refused, so tasks sharing a
    primitive are never resampled as independent. Returns per (direction, k) the mean d, lower bound and verdict (FAIL when the lower bound is above 0)."""
    for r in rows:
        if r.get("family") in (None, ""):
            raise ValueError("row without a family: %r" % (r.get("task_dir"),))
    salt = constants["baseline"]["SALT"]
    bs = constants["statistic"]["bootstrap"]
    res = {}
    for direction in ("asc", "dist"):
        per = {1: [], 3: [], 10: []}
        for r in rows:
            _, _, ranked = rank_task(r["task_dir"], salt, direction)
            for k, (hit, ch) in score_task(ranked, r["gap_index"]).items():
                per[k].append(hit - ch)
        fams = [r["family"] for r in rows]
        for k in (1, 3):
            lo, mean = family_bootstrap_lower(per[k], fams, bs["resamples"], bs["seed"])
            res["%s/top%d" % (direction, k)] = {"mean_d": mean, "lower95": lo, "n": len(rows), "FAIL": lo > 0}
        res["%s/top10_descriptive" % direction] = {"mean_d": sum(per[10]) / len(per[10])}
        if all(r.get("tags") for r in rows):   # leg B-V11T-p: needs the key holder's tags (list of one tag per probe, or a path to a jsonl of tags)
            pp = {1: [], 3: [], 10: []}; pa = {1: [], 3: [], 10: []}
            for r in rows:
                src = open(os.path.join(r["task_dir"], "engine.py")).read()
                lines = condition_lines(src); rates = truth_rates(lines, read_hex(r["task_dir"]))
                labs = line_labels(src)
                if len(r["tags"]) != len(read_hex(r["task_dir"])):
                    raise ValueError("tags length %d != probes_train lines %d for %s" % (len(r["tags"]), len(read_hex(r["task_dir"])), r["task_dir"]))
                rk = rank_p(rates, labs, r["tags"], salt, direction)
                for k, (hit, chl, cha) in score_p(rk, labs, r["gap_index"]).items():
                    pp[k].append(hit - chl); pa[k].append(hit - cha)
            for k in (1, 3):
                lo, mean = family_bootstrap_lower(pp[k], fams, bs["resamples"], bs["seed"])
                res["p/%s/top%d" % (direction, k)] = {"mean_d": mean, "lower95": lo, "n": len(rows), "FAIL": lo > 0, "mean_d_all_line_chance": sum(pa[k]) / len(pa[k])}
    return res


def main(argv):
    ap = __import__("argparse").ArgumentParser()
    ap.add_argument("--rows", help="jsonl of {task_dir, gap_index, family}")
    ap.add_argument("--constants")
    ap.add_argument("--constants-sha256", help="the sha256 recorded in the ledger entry; required")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        import unittest
        sys.path.insert(0, os.path.join(HERE, "tests"))
        import test_b_v11t
        r = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromModule(test_b_v11t))
        return 0 if r.wasSuccessful() else 1
    c, sha = load_constants(a.constants, a.constants_sha256)
    rows = [json.loads(x) for x in open(a.rows) if x.strip()]
    print(json.dumps({"constants_sha256": sha, "results": run_pool(rows, c)}, sort_keys=True, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
