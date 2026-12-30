"""The llm_proposer plug-in (POC): a writer states rule shapes, the engine finds the numbers, demands evidence, and asks the checker. Core v1 is unchanged.
Behind a flag like every learner. Every filled-in rule that reaches the evidence test counts as emitted (N_max); all written lines are kept in `log`."""
import math
from collections import Counter

from core.contradict import prune
from core.learners import Candidate, Learner
from learners.composition.byte_atoms import Rule
from learners.llm_proposer.language import Bound, Refused, Template, TimeUp, limit


class ProposerLearner(Learner):
    name = "llm_proposer"

    def __init__(self, checker, seeds, rng, say, writer, mutate, tolerance, lines=40, ask=400, alpha=.01, keep=6, seconds=None):
        self.o, self.seeds, self.r, self.say, self.writer, self.mutate, self.tolerance = checker, [bytes(s) for s in seeds], rng, say, writer, mutate, tolerance
        self.n, self.nask, self.alpha, self.keep, self.seconds = lines, ask, alpha, keep, seconds
        self.rules, self.texts, self.log = [], set(), []

    def reset(self):
        self.rules = []

    def info(self):
        """Which bytes are constant, and which differ but may not be changed alone (asked, charged)."""
        S = self.seeds; n = min(map(len, S)); P = list(range(min(24, n - 8))) + list(range(-8, 0))
        const = [p for p in P if len({s[p] for s in S}) == 1]; tied = []; self.o.phase = "writer info"
        for p in P:
            if p not in const:
                xs = []
                for s in S[:3]:
                    x = bytearray(s); x[p] ^= 1 + self.r.randrange(255); xs.append(bytes(x))
                if not any(self.o.many(xs)):
                    tied.append(p)
        return dict(const=const, tied=tied)

    def noise(self, m):
        """Files as long as the examples, with every byte that is not constant drawn at random: how often is a rule true by luck?"""
        S = self.seeds; c = {p: S[0][p] for p in list(range(24)) + list(range(-8, 0)) if all(-len(s) <= p < len(s) for s in S) and len({s[p] for s in S}) == 1}; out = []
        for i in range(m):
            x = bytearray(self.r.randrange(256) for _ in range(len(S[i % len(S)])))
            for p, v in c.items():
                x[p] = v
            out.append(bytes(x))
        return out

    def guess(self):
        info = self.info(); written = self.writer.write(self.seeds, info, self.n, self.r); small, big = self.noise(60), self.noise(1500); seen = set(); found = []
        probe = self.noise(40) + [self.mutate(self.r.choice(self.seeds), self.seeds, self.r) for _ in range(200)]
        for line in written:
            row = dict(line=line, status="refused"); self.log.append(row)
            try:
                T = Template(line)
            except Refused as e:
                row["why"] = str(e); continue
            row["status"] = "no fit"
            try:
                shapes = T.variants()
            except Refused:
                shapes = [T]
            for t in shapes:
                if t.text in seen:
                    continue
                seen.add(t.text)
                try:
                    F, tried = t.fits(self.seeds)
                except TimeUp:
                    row["status"] = "time"; continue
                if F and row["status"] == "no fit":
                    row["status"] = "fits by luck"
                scored = []
                try:
                    with limit(8):
                        for v in F:
                            k = Bound(t.bind(v)); self.texts.add(k.text)
                            if sum(map(k.holds, small)) > 12:
                                continue
                            p = max(1, sum(map(k.holds, big))) / len(big)
                            if len(self.seeds) * math.log(p) + math.log(tried * len(written)) < math.log(self.alpha):
                                k.group = (t.text, tuple(v[h] for h in t.scalars)); scored.append((p, len(scored), k))
                except TimeUp:
                    row["status"] = "time"
                for p, _, k in sorted(scored, key=lambda z: z[:2])[:self.keep]:
                    sig = tuple(k.holds(x) for x in probe)
                    if all(sig):
                        continue
                    row["status"] = "kept"; row.setdefault("rules", []).append(k.text)
                    if sig not in {s for s, _ in found}:
                        found.append((sig, k))
        self.rules = [Rule(k.text, (lambda b, V, k=k: not k.holds(b)), "written") for _, k in found]
        for a, (_, k) in zip(self.rules, found):
            a.group = k.group
        self.say("written %d, rules with evidence %d" % (len(written), len(self.rules)))

    def check(self):
        """The core's contradiction check, on changed copies of the examples."""
        if self.rules:
            self.o.phase = "writer check"
            self.rules = prune(self.rules, lambda i: [self.mutate(self.r.choice(self.seeds), self.seeds, self.r) for _ in range(self.nask)], self.o.many, self.view, self.tolerance, self.say)

            self.duel()
            many = Counter(k.group for k in self.rules)     # same shape, same places, different constants, and nothing told them apart: not determined, so not kept
            for k in [k for k in self.rules if many[k.group] > 1]:
                self.say("dropped, the examples do not fix its constants: " + k.text); self.rules.remove(k)

    def repaired(self, tries):
        """Changed copies made right again by the rules in hand: change one byte, then set one byte at a time so that broken rules hold. A true set of rules
        lets such a copy through; a rule that is nearly right is still broken on some of them."""
        S, r, out = self.seeds, self.r, set(); P = [p for p in list(range(24)) + list(range(-8, 0)) if all(-len(s) <= p < len(s) for s in S)]
        P = [p for p in P if len({s[p] for s in S}) > 1]
        for _ in range(tries):
            x = bytearray(r.choice(S)); q = r.randrange(len(x)); x[q] = r.choice([r.randrange(256), x[q] ^ 1 << r.randrange(8)]); touched = {q}
            for step in range(3):
                broken = [k for k in self.rules if k.viol(bytes(x), None)]
                if broken:
                    out.add(bytes(x))     # asked as it is too: a rule with a needless part is broken by a change that the checker lets pass
                if not broken:
                    break
                k = r.choice(broken); ways = []
                for p in r.sample(P, len(P)):
                    if p % len(x) in touched:
                        continue
                    old = x[p]
                    for v in range(256):
                        x[p] = v
                        if not k.viol(bytes(x), None):
                            ways.append((p, v)); break
                    x[p] = old
                    if len(ways) >= 3:
                        break
                if not ways:
                    break
                p, v = r.choice(ways); x[p] = v; touched.add(p % len(x))
            out.add(bytes(x))
        return sorted(out - set(S))

    def duel(self):
        self.o.phase = "writer duel"
        try:
            with limit(20):
                xs = self.repaired(300)
        except TimeUp:
            self.say("duel: out of time"); return
        for x, a in zip(xs, self.o.many(xs)):
            if a:
                for k in [k for k in self.rules if k.viol(x, None)]:
                    self.say("dropped, an accepted file breaks it: " + k.text); self.rules.remove(k)

    def candidates(self):
        return [Candidate(k.text, k, self, k.kind) for k in self.rules]

    def emitted(self):
        return set(self.texts)
