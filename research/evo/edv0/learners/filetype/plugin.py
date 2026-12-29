"""The FILETYPE engine (FILETYPE-8's two halves, with FILETYPE-10's "I don't know") as a plug-in of the unified engine, behind the flag "filetype_loop".

It is NOT rewritten. Its learning code runs from the old files themselves, loaded by the runner from PR #545 (c8b5a0b5) after a sha256 check:
code8/engine.py b3d7a25f (questions, doubt, lessons, string rules, votes, say) and code10/familiar.py a1a15cad (the memory of what was seen).
What is here is the old cycle of ONE arm and build, taken out of code10/run.py 4faec585 main(), where the cycle ran all six arms side by side
(the arms never shared state, only a process pool). job() below is that loop body for one arm, statement by statement; the old text and this
one are listed side by side in unified/filetype/HARNESS_DIFF.txt. Three changes, and only these:
  1. a label is heard through the core's budgeted, counted, ledgered Checker (role "propose" in cycle 1, "repair" in cycles 2 to 8), not read
     from the row;
  2. the two halves are averaged by the core, scoring.combine(AVERAGING, weights=(0.5, 1.0)) (combine mode b), in place of engine.together;
     together_core() returns the same rows bit for bit (tests/test_filetype_plugin.py);
  3. the arms run one after another, each in its own engine run with its own Checker, instead of side by side.
The learner is an ORDINARY learner in the engine's sense (design rev 1.5): its rules are its own string rules, used by its own second half,
never admitted by the engine's check; candidates() is empty and kind = "fallback". Its own result (names said, answers heard) is kept."""
from core.learners import Learner
from core.scoring import AVERAGING, Verdict, combine

G = ("p", "engine", "familiar", "guess", "judge", "remember", "strangers", "centre", "matched", "tops", "ruled", "table",
     "S", "T", "R", "X", "own", "truth", "role", "first", "MET", "CYCLES", "said", "log", "t0", "clock",
     "forest", "sums", "halves", "LEVELS", "EARLY")   # what the loop reads from the runner (the last five: FILETYPE-8/11's code8/run.py only)
p = engine = familiar = guess = judge = remember = strangers = centre = matched = tops = ruled = table = None
S = T = R = X = own = truth = role = first = MET = CYCLES = said = log = t0 = clock = None
forest = sums = halves = LEVELS = EARLY = None
WEIGHTS = (0.5, 1.0)        # (rules, guesser): engine.WEIGHT = 0.5


def bind(**state):
    """Set the module globals the loop reads (the old script's main() locals and module functions). Unknown names are refused."""
    bad = set(state) - set(G)
    if bad:
        raise KeyError("not a name of the old script: %s" % sorted(bad))
    globals().update(state)


def together_core(names, P, votes, weights=WEIGHTS):
    """engine.together through the core: per file, the guesser's Verdict {kind: p} and the rules' Verdict {kind: votes / 5}, averaged by
    scoring.combine(AVERAGING) with weights (rules 0.5, guesser 1). Rows on the guesser's kinds, as engine.together returns them."""
    out = []
    for j, row in enumerate(P):
        g = Verdict(dict(zip(names, row)))
        r = Verdict({k: v[j] / 5 for k, v in votes.items()})
        v, _ = combine(AVERAGING, r, [g], [weights[0], weights[1]])
        out.append([v.scores[k] for k in names])
    return out


def hear(ask, files, c):
    """The labels of these files, through the core Checker: role "propose" in the first cycle (typical files of new groups), "repair" after."""
    with ask.as_role("propose" if c == 1 else "repair"):
        ask.phase = "cycle%d" % c
        return dict(zip(files, ask.many([R[i]["id"] for i in files])))


def job(k, ask):
    """One arm and build through all cycles: code10/run.py main()'s cycle, for this k only. k = ("engine", b) or ("before", b)."""
    b, mine = k[1], k[0] == "engine"
    heard, rules, memory, P = {}, {}, {}, None
    for c in S:
        asked, odd = first[b - 1], []
        if c > 1:
            V = ruled(rules, S[c])
            W = together_core(P[0], P[2], V)
            if mine:
                x = p.map(judge, [(c - 1, memory, tops(P[0], W), 2)], 1)[0]
                odd = [j for j, r in enumerate(x) if r[0] <= familiar.TOO_STRANGE]
            q = p.map(strangers, [(c - 1, odd, b)], 1)[0] if mine else []        # what looks like nothing it knows comes first
            rest = [j for j in range(len(S[c])) if j not in set(q)]
            place, by_rules, by_guess = {j: r for r, j in enumerate(rest)}, engine.pick(V, len(S[c])), tops(P[0], P[2])
            more, _ = engine.questions([by_rules[j] for j in rest], [by_guess[j] for j in rest], [place[j] for j in engine.doubtful(W) if j in place], "%d-%d" % (b, c), engine.ASK - len(q))
            asked = (q + [rest[j] for j in more])[:engine.ASK]
        heard.update(hear(ask, [S[c][j] for j in asked], c))                    # the only place where labels are heard
        log.append({"arm": k[0], "build": b, "cycle": c, "strange": len(odd), "of": len(S[c]), "strange that are new": sum(R[S[c][j]]["role"] == "new" for j in odd),
                    "new in this cycle": sum(R[i]["role"] == "new" for i in S[c]), "asked about new": sum(R[S[c][j]]["role"] == "new" for j in asked)})
        P = p.map(guess, [(c, heard)], 1)[0]
        seen = [i for d in range(1, c + 1) for i in S[d]]
        sure = {i: P[0][w.index(max(w))] for i, w in zip(seen, P[1]) if max(w) >= engine.SURE}
        if mine:                                                                 # rules are learned only from names that are familiar too
            memory = p.map(remember, [(c, memory, heard, dict(zip(seen, tops(P[0], P[1]))), sure)], 1)[0]
            sure = {i: y for i, y in sure.items() if memory.get(i) == y}
        jobs = [(y, pos, neg) for y, pos, neg in engine.lessons(heard, sure, "%d-%d" % (b, c))]
        got = p.map(engine.learn, [([X[i] for i in pos + neg], [own[i] for i in pos + neg], len(pos)) for _, pos, neg in jobs], 1)
        rules = {y: r for (y, _, _), r in zip(jobs, got)}
        W = together_core(P[0], P[3], ruled(rules, T))
        plain = said[k][c] = engine.say(P[0], W, engine.LEVEL)
        if mine:
            top = tops(P[0], W)
            look = p.map(judge, [(c, memory, top, 3)], 1)[0]
            said["no check", b][c] = plain
            said[k][c] = [s if r[0] > familiar.TOO_STRANGE else None for s, r in zip(plain, look)]
            if c in (MET, CYCLES):
                mid = p.map(centre, [(c, memory, top)], 1)[0]
                right = sum(x == t for x, t in zip(said[k][c], truth))
                for name, sc in (("cautious", [max(w) for w in W]), ("centre", mid), ("nearest", [r[2] for r in look]), ("sequences", [r[1] for r in look])):
                    said[name, b][c] = matched(sc, plain, right, truth)
        for w in [k] + ([("no check", b)] if mine else []):
            n = table(said[w][c], truth, role)
            print("%5.0fs cycle %d %-8s %d: %d answers, %d kinds heard; known %s, new %s, never %s (right, wrong, of)" % (
                clock() - t0, c, w[0], b, len(heard), len(set(heard.values())), n["known"], n["new"], n["never"]), flush=True)
    return heard


def job8(k, ask):
    """One engine arm and build through all cycles: code8/run.py 36576b51 main()'s cycle (FILETYPE-8, run unchanged by FILETYPE-11), for k = ("engine", b)
    only; the ordinary and random arms are rivals, not the engine, and stay in the runner. Also fills the two rivals that hear what this arm hears
    (said["guesser", b], said["forest", b]) as the old cycle did. Returns (heard, rules, P) for the Go build after the last cycle."""
    b = k[1]
    heard, rules, P = {}, {}, None
    for c in S:
        note = None
        if c == 1:
            q = first[b - 1]
        else:
            names, new = P[0], P[2]
            v = ruled(rules, S[c])
            q, note = engine.questions(engine.pick(v, len(S[c])), [names[w.index(max(w))] for w in new], engine.doubtful(together_core(names, new, v)), "%d-%d" % (b, c))
            q = q[:engine.ASK]
        heard.update(hear(ask, [S[c][i] for i in q], c))                       # the only place where the engine hears labels
        if note is not None:
            log.append({"build": b, "cycle": c, "rules and guesser disagree on": note, "of": len(S[c])})
        P = p.map(guess, [(c, heard)], 1)[0]
        seen = [i for d in range(1, c + 1) for i in S[d]]
        names, old = P[0], P[1]
        sure = {i: names[w.index(max(w))] for i, w in zip(seen, old) if max(w) >= engine.SURE}
        jobs = [(y, pos, neg) for y, pos, neg in engine.lessons(heard, sure, "%d-%d" % (b, c))]
        got = p.map(engine.learn, [([X[i] for i in pos + neg], [own[i] for i in pos + neg], len(pos)) for _, pos, neg in jobs], 1)
        rules = {y: r for (y, _, _), r in zip(jobs, got)}
        v, names, W = ruled(rules, T), P[0], P[3]
        said[k][c] = engine.say(names, together_core(names, W, v), engine.LEVEL)
        said["guesser", b][c] = {lv: engine.say(names, W, lv) for lv in LEVELS}
        halves[k][c] = {"rules alone": engine.pick(v, len(T)), "guesser alone": engine.say(names, W, engine.LEVEL)}
        s = sums(said[k][c], truth)
        print("%5.0fs cycle %d %s %d: %d answers, %d kinds found well, right %d of %d names" % (clock() - t0, c, k[0], b, len(heard), len(s["good"]), s["right"], s["named"]), flush=True)
        if c in (EARLY, CYCLES):
            W = p.map(forest, [(c, heard, sure, P[0], P[3], b)], 1)[0]
            said["forest", b][c] = {lv: engine.say(P[0], W, lv) for lv in LEVELS}
    return heard, rules, P


class FiletypeLoopLearner(Learner):
    name = "filetype_loop"
    kind = "fallback"

    def __init__(self, ask, k, which=10):
        self.ask, self.k, self.which, self.heard, self.out = ask, k, which, None, None

    def reset(self):
        self.heard = self.out = None

    def guess(self):
        """which = 10: FILETYPE-10's cycle (code10/run.py); 8: FILETYPE-8/11's (code8/run.py)."""
        if self.which == 8:
            self.out = job8(self.k, self.ask); self.heard = self.out[0]
        else:
            self.heard = job(self.k, self.ask)

    def candidates(self):
        return []                   # ordinary learner: nothing is offered to the engine's admission check


def factory(k, which=10):
    return lambda checker, seeds, rng, say: FiletypeLoopLearner(checker, k, which)
