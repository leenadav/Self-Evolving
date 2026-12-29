#!/usr/bin/env python3
"""UNIFIED REPLAY of FILETYPE-8 / FILETYPE-11 (UNI-FT): code8/run.py (PR #545 c8b5a0b5, 36576b51) with its ENGINE arms run through the unified engine.
The ordinary and random arms are rivals, not the engine; they stay here as they were. Differences from the old script: unified/filetype/HARNESS_DIFF_FT11.txt.
The old engine's files run from the old tree (--old), each checked by sha256 against unified/filetype/OLD_FILES.txt.
"replay mode: confirmation off, so this does not show no-harm for the K>0 config".

  python3 ft11_replay.py --sample DIR --module DIR --work DIR --out result.json [--old DIR]

The old docstring follows.
FILETYPE-8: does one engine that starts from nothing know more after every cycle, and does it correct itself? Eight cycles of new files, 100 answers each, tried
after every cycle on the same test files, and beside an ordinary learner that asks about as many files. Once.

  python3 run.py --sample DIR --module DIR --work DIR --out result.json
"""
import argparse
import collections
import hashlib
import json
import os
import re
import struct
import sys
import time
from multiprocessing import Pool
from multiprocessing.pool import ThreadPool

HERE = os.path.dirname(os.path.abspath(__file__))
EDV0 = os.path.dirname(os.path.dirname(HERE))
FT = os.path.abspath(sys.argv[sys.argv.index("--old") + 1]) if "--old" in sys.argv else os.path.join(EDV0, "adapter", "filetype")
sys.path[:0] = [FT, os.path.join(FT, "code3"), os.path.join(FT, "code7"), os.path.join(FT, "code8"), EDV0]
import engine  # noqa: E402
import emit_go  # noqa: E402
import sources  # noqa: E402

import host  # noqa: E402
import run as ft1  # noqa: E402
from adapter.filetype_uni.adapter import FiletypeAdapter, read_sample  # noqa: E402
from adapter.filetype_uni import config as CF  # noqa: E402
from core.engine import Config, LearnerSpec, UnifiedEngine  # noqa: E402
from learners.filetype import plugin  # noqa: E402

seven = sources.load("ft7_run", os.path.join(FT, "code7", "run.py"))
two = seven.two
kind, score, good = seven.kind, seven.score, seven.good
CYCLES, BUILDS, EARLY, FOREST = 8, 3, 2, 5000
MIN_KINDS, MIN_RIGHT = 10, 0.9
LABEL = "replay mode: confirmation off, so this does not show no-harm for the K>0 config"
LEVELS = tuple(j / 20 for j in range(17))                                # the ordinary learner may keep silent below any of these; the best is chosen on the test
_D = {}


def check_old():
    """Every module loaded from the old tree must be a file of OLD_FILES.txt (PR #545 c8b5a0b5), byte for byte. Stops otherwise."""
    want = dict(ln.split()[::-1] for ln in open(os.path.join(EDV0, "unified", "filetype", "OLD_FILES.txt")) if ln.strip())
    got = {}
    for m in list(sys.modules.values()):
        f = os.path.abspath(getattr(m, "__file__", None) or "")
        if f.startswith(FT + os.sep):
            got[os.path.relpath(f, FT)] = hashlib.sha256(open(f, "rb").read()).hexdigest()
    bad = sorted(k for k in got if want.get(k) != got[k])
    if bad or "code8/engine.py" not in got:
        raise SystemExit("STOPPED: the old tree is not PR #545 c8b5a0b5: %s" % (bad or "engine.py not loaded"))
    return got


def cycle(half, group):
    """The four streams of the sample, each cut in two by the group: cycles 1 to 8."""
    return 2 * int(half) - 1 + int(hashlib.sha256(("filetype8cycle:" + group).encode()).hexdigest(), 16) % 2


def features(c):
    """Character n-grams weighted on the files seen until cycle c; no label. Returns (space, seen files, next cycle's files, test files)."""
    import scipy.sparse as sp
    X, S = _D["X"], _D["S"]
    seen = [i for k in range(1, c + 1) for i in S[k]]
    space = engine.discover.Space([X[i] for i in seen])
    W = lambda I: sp.csr_matrix(space.words.transform([X[i].decode("latin1") for i in I]), dtype="float32")  # noqa: E731
    words = None if c < CYCLES else ([w.encode("latin1") for w in space.words.get_feature_names_out()], space.words.idf_.tolist())
    return (space if c == 1 else words), W(seen), W(S[c + 1]) if c < CYCLES else None, W(_D["T"])


def guess(a):
    """The ordinary learner: (its names, probabilities on seen files, on the next cycle's, on the test files, its numbers after the last cycle)."""
    from sklearn.linear_model import LogisticRegression
    c, heard = a
    F, S = _D["F"][c], _D["S"]
    seen = [i for k in range(1, c + 1) for i in S[k]]
    at = {i: r for r, i in enumerate(seen)}
    I = sorted(heard)
    m = LogisticRegression(C=100, max_iter=200).fit(F[1][[at[i] for i in I]], [heard[i] for i in I])
    return [str(k) for k in m.classes_], *[None if f is None else m.predict_proba(f).tolist() for f in F[1:]], (m.coef_.tolist(), m.intercept_.tolist()) if c == CYCLES else None


def forest(a):
    """The engine with an ordinary second half instead of our rules: a random forest learned from the engine's own answers (counted five times) and the guesser's sure names.
    Returns its probabilities on the test files, in the guesser's order of kinds, averaged half and half with the guesser's."""
    from sklearn.ensemble import RandomForestClassifier
    c, heard, sure, names, P, seed = a
    F, S = _D["F"][c], _D["S"]
    at = {i: r for r, i in enumerate(i for k in range(1, c + 1) for i in S[k])}
    more = sorted(set(sure) - set(heard))
    I = sorted(heard) + engine.random.Random("forest%d" % seed).sample(more, min(FOREST, len(more)))
    m = RandomForestClassifier(200, random_state=seed).fit(F[1][[at[i] for i in I]], [heard.get(i, sure.get(i)) for i in I], sample_weight=[5 if i in heard else 1 for i in I])
    where = [names.index(k) for k in m.classes_]
    out = [[p / 2 for p in row] for row in P]
    for row, q in zip(out, m.predict_proba(F[3]).tolist()):
        for j, v in zip(where, q):
            row[j] += v / 2
    return out


GO = """package magic

import (
	"bytes"
	_ "embed"
	"encoding/binary"
	"hash/maphash"
	"math"
	"sync"
)

//go:embed learned.bin
var learnedBin []byte

var (
	learnedOnce            sync.Once
	learnedKeys            []uint64 // open addressing: a sequence of two to four bytes with its length, 0 when free
	learnedAt              []int32
	learnedCount           []uint16
	learnedIdf, learnedCut []float64
	learnedCoef            []float32
	learnedMu              sync.Mutex
	learnedSeed            = maphash.MakeSeed()
	learnedLast            [4096]struct { // the last answers, by a 64-bit hash of the file's head
		hash uint64
		said int // 0: free, else the answer plus 2
	}
)

const (
	learnedK    = %(K)d
	learnedBits = 18 // room for 262,144 sequences; at most 60,000 are used
)

func learnedSlot(key uint64) int { return int(key * 0x9e3779b97f4a7c15 >> (64 - learnedBits)) }

// learnedLoad reads the guesser: its character sequences, their weights, and a row of coefficients for each.
func learnedLoad() {
	r := bytes.NewReader(learnedBin)
	var n uint32
	read := func(x any) {
		if err := binary.Read(r, binary.LittleEndian, x); err != nil {
			panic(err)
		}
	}
	read(&n)
	learnedKeys, learnedAt, learnedCount = make([]uint64, 1<<learnedBits), make([]int32, 1<<learnedBits), make([]uint16, n)
	for i := 0; i < int(n); i++ {
		k, _ := r.ReadByte()
		b := make([]byte, k)
		read(b)
		key := uint64(k)
		for _, c := range b {
			key = key<<8 | uint64(c)
		}
		s := learnedSlot(key)
		for learnedKeys[s] != 0 {
			s = (s + 1) & (1<<learnedBits - 1)
		}
		learnedKeys[s], learnedAt[s] = key, int32(i)
	}
	learnedIdf, learnedCoef, learnedCut = make([]float64, n), make([]float32, int(n)*learnedK), make([]float64, learnedK)
	read(learnedIdf)
	read(learnedCoef)
	read(learnedCut)
}

func learnedSpace(c byte) bool { return c >= 9 && c <= 13 || c >= 28 && c <= 32 || c == 0x85 || c == 0xa0 }

// learnedGuess gives the guesser's probability of each kind. Not safe for two callers at once; learnedBest holds the lock.
func learnedGuess(raw []byte) []float64 {
	learnedOnce.Do(learnedLoad)
	text := make([]byte, 0, len(raw)) // two or more white-space characters count as one blank
	for i := 0; i < len(raw); {
		j := i
		for j < len(raw) && learnedSpace(raw[j]) {
			j++
		}
		if j-i >= 2 {
			text = append(text, ' ')
			i = j
			continue
		}
		text = append(text, raw[i])
		i++
	}
	found := make([]int32, 0, 1024)
	for i := range text {
		key := uint64(text[i])
		for n := 2; n <= 4 && i+n <= len(text); n++ {
			key = key&0xffffff<<8 | uint64(text[i+n-1])
			full := uint64(n)<<(8*n) | key
			for s := learnedSlot(full); learnedKeys[s] != 0; s = (s + 1) & (1<<learnedBits - 1) {
				if learnedKeys[s] == full {
					f := learnedAt[s]
					if learnedCount[f] == 0 {
						found = append(found, f)
					}
					learnedCount[f]++
					break
				}
			}
		}
	}
	norm, value := 0.0, make([]float64, len(found))
	for i, f := range found {
		value[i] = learnedIdf[f]
		if c := learnedCount[f]; c > 1 {
			value[i] *= 1 + math.Log(float64(c))
		}
		learnedCount[f] = 0
		norm += value[i] * value[i]
	}
	norm = math.Sqrt(norm)
	p := append([]float64{}, learnedCut...)
	for i, f := range found {
		v, row := value[i]/norm, learnedCoef[int(f)*learnedK:int(f+1)*learnedK]
		for k, c := range row {
			p[k] += v * float64(c)
		}
	}
	top, sum := math.Inf(-1), 0.0
	for _, v := range p {
		top = math.Max(top, v)
	}
	for k, v := range p {
		p[k] = math.Exp(v - top)
		sum += p[k]
	}
	for k := range p {
		p[k] /= sum
	}
	return p
}

// learnedBest is the kind with the best score of both halves, or -1. Recent answers are remembered, because every kind asks.
func learnedBest(raw []byte) int {
	learnedMu.Lock()
	defer learnedMu.Unlock()
	h := maphash.Bytes(learnedSeed, raw)
	last := &learnedLast[h%%uint64(len(learnedLast))]
	if last.said > 0 && last.hash == h {
		return last.said - 2
	}
	p := learnedGuess(raw)
	for k, f := range map[int]func([]byte) int{%(votes)s} {
		p[k] += %(weight)s * float64(f(raw)) / 5
	}
	best := 0
	for k := range p {
		if p[k] > p[best] {
			best = k
		}
	}
	if p[best]/(1+%(weight)s) < %(level)s || best == %(txt)d {
		best = -1
	}
	last.hash, last.said = h, best+2
	return best
}
"""


def install(root, names, guesser, rules):
    """The kinds as last children of text/plain, both halves of the engine behind them. names: the guesser's kinds; guesser: (character sequences, weights, coefficients
    [kind][sequence], intercepts); rules: {kind: voters}."""
    p, K = root + "/tree.go", [j for j, k in enumerate(names) if k != "txt"]
    tree, n = re.subn(r'(\n\ttext\s*= newMIME\("text/plain", "\.txt", magic\.Text, [^)]*)\)', lambda m: m[1] + "".join(", learnedN%d" % j for j in K) + ")", open(p).read())
    if n != 1 or len(names) < 3:
        raise SystemExit("text/plain node not found, or fewer than three kinds: refused")
    with open(p, "w") as h:
        h.write(tree + "\nvar (\n" + "".join('\tlearnedN%d = newMIME("text/x-found-%s", ".%s", magic.LearnedN%d)\n' % (j, names[j], names[j], j) for j in K) + ")\n")
    go = [GO % {"K": len(names), "votes": ", ".join("%d: votesN%d" % (names.index(k), names.index(k)) for k in sorted(rules)), "weight": repr(float(engine.WEIGHT)), "level": repr(engine.LEVEL),
                "txt": names.index("txt") if "txt" in names else -2}]
    for k in sorted(rules):
        f = emit_go.go_func("votesN%d" % names.index(k), rules[k])
        go.append(f.replace("(raw []byte, _ uint32) bool {", "(raw []byte) int {").replace("\treturn 2*votes > %d\n" % len(rules[k]), "\treturn votes\n"))
    go += ["// LearnedN%d: the best name is %s.\nfunc LearnedN%d(raw []byte, _ uint32) bool { return learnedBest(raw) == %d }\n" % (j, names[j], j, j) for j in K]
    with open(root + "/internal/magic/learned.go", "w") as h:
        h.write("\n".join(go))
    words, idf, coef, cut = guesser
    with open(root + "/internal/magic/learned.bin", "wb") as h:
        h.write(struct.pack("<I", len(words)) + b"".join(bytes([len(w)]) + w for w in words) + struct.pack("<%dd" % len(idf), *idf))
        for f in range(len(words)):
            h.write(struct.pack("<%df" % len(names), *[row[f] for row in coef]))
        h.write(struct.pack("<%dd" % len(cut), *cut))


def sums(said, truth):
    s = score(said, truth)
    return {"good": good(s), "right": sum(v[0] for v in s.values()), "named": sum(v[1] for v in s.values()), "score": s}


def changes(before, after, truth):
    """What became of the names given before: (how many were wrong, of these right now, of these without a name now, and how many right ones are wrong now)."""
    w = [i for i, (a, t) in enumerate(zip(before, truth)) if a and a != t]
    return len(w), sum(after[i] == truth[i] for i in w), sum(after[i] is None for i in w), sum(a == t and b is not None and b != t for a, b, t in zip(before, after, truth))


def outcome(b, tail):
    """b, a list per build: kinds, early (named, wrong), last (named, wrong), fixed (early mistakes gone, early right names now wrong), net: 90% interval of the first minus the second in shares of the test files, beyond: the same, minus the ordinary learner's, rows: 90% intervals of (right names after 8 - after 4), (after 4 - after 2);
    rival: 90% interval of (engine - ordinary learner) in shares of the test files, share: engine's right names / the learner's; broken; floor."""
    if b["floor"]:
        return "UNDECIDABLE (dev, not counted): " + b["floor"]
    a = [] if min(b["kinds"]) >= MIN_KINDS else ["kinds found well %s, not %d" % (b["kinds"], MIN_KINDS)]
    a += ["right on %d of %d names" % (n - w, n) for n, w in b["last"] if n - w < MIN_RIGHT * n]
    a += ["no clear gain " + k for k, v in b["rows"].items() if v[0] <= 0]
    a += ["%d early mistakes gone, but %d right names spoilt" % (g, s) for g, s in b["fixed"] if g <= s]
    a += [] if b["net"][0] > 0 else ["early mistakes gone do not clearly outnumber right names spoilt"]
    a += ["the share of wrong names did not fall in a build"] * any(w * m >= v * n for (n, w), (m, v) in zip(b["last"], b["early"]))
    a += ["mimetype's own tests: " + b["broken"]] if b["broken"] else []
    end = "BETTER THAN ORDINARY METHODS" if b["rival"][0] > 0 else "AS GOOD AS ORDINARY METHODS" if b["share"] >= .97 else "WORSE THAN ORDINARY METHODS"
    return "%s, %s (dev, not counted). %s%s" % ("DOES NOT KEEP GETTING BETTER AND CORRECTING ITSELF" if a else "STARTING FROM NOTHING, KNOWS MORE AFTER EACH STEP AND CORRECTS ITSELF" + (
        " MORE THAN AN ORDINARY LEARNER DOES" if b["beyond"][0] > 0 else " (AS A LEARNER THAT HEARS MORE ANSWERS DOES)"), end, "Misses: " + "; ".join(a) + ". " if a else "", tail)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--sample", "--module", "--work", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--old", default=FT)
    a = ap.parse_args()
    old = check_old()
    if os.path.exists(a.out):
        raise SystemExit("%s exists: one run only" % a.out)
    t0 = time.time()
    R, X = read_sample(a.sample)
    path = lambda i: os.path.join(a.sample, "files", "%s.bin" % R[i]["id"])  # noqa: E731
    dirs = {"original": host.build(a.work, "original", a.module, None)}
    plain = [c[0] == "text/plain" for c in host.ask(dirs["original"], [path(i) for i in range(len(R))])]
    S = {c: [] for c in range(1, CYCLES + 1)}
    for i, r in enumerate(R):
        if plain[i] and r["half"] != "test":
            S[cycle(r["half"], r["group"])].append(i)
    T = [i for i, r in enumerate(R) if plain[i] and r["half"] == "test"]
    own, answer, truth = [r["group"] for r in R], (lambda i: kind(R[i]["y"])), [kind(R[i]["y"]) for i in T]
    _D.update(X=X, S=S, T=T)
    print("cycles", {c: len(v) for c, v in S.items()}, "test", len(T), flush=True)
    with Pool(a.procs) as p:
        _D["F"] = dict(zip(S, p.map(features, list(S), 1)))
    print("features %.0fs" % (time.time() - t0), flush=True)
    arms = [("engine", b) for b in range(1, BUILDS + 1)] + [("ordinary", b) for b in range(1, BUILDS + 1)] + [("random", b) for b in range(1, BUILDS + 1)]
    heard, rules, said, halves, log = {k: {} for k in arms}, {}, {k: {} for k in arms}, {k: {} for k in arms[:BUILDS]}, []
    said.update({(w, b): {} for w in ("guesser", "forest") for b in range(1, BUILDS + 1)})     # these two hear what the engine hears
    with Pool(a.procs) as p:                                               # forked here, so the workers have the features
        chunks = lambda I: [I[j:j + 500] for j in range(0, len(I), 500)]  # noqa: E731

        def ruled(rs, I):
            jobs = [(k, C) for k in sorted(rs) for C in chunks(I)]
            got, v = p.map(engine.votes, [(rs[k], [X[i] for i in C]) for k, C in jobs], 4), collections.defaultdict(list)
            for (k, _), g in zip(jobs, got):
                v[k] += g
            return v
        first = p.starmap(engine.first_questions, [(_D["F"][1][0], [own[i] for i in S[1]], b) for b in range(1, BUILDS + 1)])
        plugin.bind(p=p, engine=engine, guess=guess, forest=forest, sums=sums, ruled=ruled, S=S, T=T, R=R, X=X, own=own, truth=truth, first=first, CYCLES=CYCLES,
                    EARLY=EARLY, LEVELS=LEVELS, said=said, halves=halves, log=log, t0=t0, clock=time.time)
        ada, cfg, asked, P = FiletypeAdapter({r["id"]: kind(r["y"]) for r in R}), Config(**CF.CONFIG), {}, {}
        for k in arms[:BUILDS]:                                            # each engine arm and build is one run of the unified engine, with its own Checker
            ask = ada.checker(CF.BUDGET)
            eng = UnifiedEngine([LearnerSpec("filetype_loop", plugin.factory(k, 8))], cfg, ask).run([], None)
            heard[k], rules[k], P[k] = eng.learners[0].out
            asked[k] = dict(used=ask.used, by_role=ask.ledger.by_role(), ledger=ask.ledger.digest(), admitted=len(eng.admitted), labels=[[i, ask.cache[i]] for i in ask.first_role])
        rivals, Q = arms[BUILDS:], {}                                      # the ordinary and random learners, as in the old cycle
        for c in S:
            for k in rivals:
                if k[0] == "random":
                    q = engine.random.Random("random%d-%d" % (k[1], c)).sample(range(len(S[c])), engine.ASK)
                elif c == 1:
                    q = first[k[1] - 1]                                     # the ordinary learner starts from the same questions
                else:
                    q = engine.doubtful(Q[k][2])[:engine.ASK]
                heard[k].update({S[c][i]: answer(S[c][i]) for i in q})     # the rivals hear labels from the rows, as before; they are not the engine
            Q = dict(zip(rivals, p.map(guess, [(c, heard[k]) for k in rivals], 1)))
            for k in rivals:
                said[k][c] = {lv: engine.say(Q[k][0], Q[k][3], lv) for lv in LEVELS}
                s = sums(said[k][c][.3], truth)
                print("%5.0fs cycle %d %s %d: %d answers, %d kinds found well, right %d of %d names" % (time.time() - t0, c, k[0], k[1], len(heard[k]), len(s["good"]), s["right"], s["named"]), flush=True)
    log.sort(key=lambda x: (x["cycle"], x["build"]))                      # the old order: cycle by cycle, builds in turn
    print("unified engine: config sha %s; per arm: %s; old files %d checked" % (cfg.sha()[:8], {k: (v["used"], v["by_role"]) for k, v in asked.items()}, len(old)), flush=True)
    with open(a.out + ".unified.json", "x") as f:                       # beside result.json, which keeps the old script's content exactly
        json.dump({"label": LABEL, "config": cfg.as_dict(), "config_sha": cfg.sha(), "arms": {"%s %d" % k: v for k, v in asked.items()}, "old_files": old,
                   "old_tree": "PR #545 c8b5a0b5: all %d loaded files equal OLD_FILES.txt (a tree with any other content is refused)" % len(old)}, f, indent=1, sort_keys=True)
    B = arms[:BUILDS]
    go, same = {}, {}
    for k in B:
        tag = "build%d" % k[1]
        dirs[tag] = host.build(a.work, tag, a.module, None, lambda root, k=k: install(root, P[k][0], _D["F"][CYCLES][0] + P[k][4], rules[k]))
        go[k] = [next((m[13:] for m in c if m.startswith("text/x-found-")), None) for c in host.ask(dirs[tag], [path(i) for i in T])]
        same[k] = sum(x == y for x, y in zip(go[k], said[k][CYCLES]))
        said[k][CYCLES] = go[k]                                            # the last cycle is judged by the Go program
    with ThreadPool(4) as p:
        tests = dict(zip(dirs, p.map(two.go_tests, dirs.values())))
    sites, res = [own[i] for i in T], {"engine": {}, "learners": {}, "halves": {}}
    hit = lambda s: [x == t for x, t in zip(s, truth)]  # noqa: E731
    mean = lambda L: [sum(v) / len(L) for v in zip(*L)]  # noqa: E731
    for k in B:
        res["engine"][k[1]] = {c: sums(said[k][c], truth) for c in S}
        res["halves"][k[1]] = {c: {h: sums(v, truth) for h, v in halves[k][c].items()} for c in S}
    for k in list(said)[BUILDS:]:
        res["learners"]["%s %d" % k] = {c: {lv: {a: b for a, b in sums(v, truth).items() if a != "score"} for lv, v in x.items()} for c, x in said[k].items()}
    beside = {"ordinary": [], "random": [], "guesser": [], "forest": []}
    for k in B:                                                            # each learner at the lowest level at which its names are right as often as the engine's
        e = res["engine"][k[1]][CYCLES]
        for w in beside:
            L = res["learners"]["%s %d" % (w, k[1])][CYCLES]
            beside[w].append(next((lv for lv in LEVELS if L[lv]["right"] * e["named"] >= e["right"] * L[lv]["named"]), LEVELS[-1]))
    mine = {c: mean([hit(said[k][c]) for k in B]) for c in S}
    his = {w: mean([hit(said[w, k[1]][CYCLES][lv]) for k, lv in zip(B, v)]) for w, v in beside.items()}
    best = max(his, key=lambda w: sum(his[w]))                             # the best of the four, seen on the test, is the one that counts
    rows = {"from cycle %d to %d" % (x, y): ft1.boot(mine[y], mine[x], sites) for x, y in ((2, 4), (4, 8))}
    rival = ft1.boot(mine[CYCLES], his[best], sites)
    pair = {"engine": [(said[k][EARLY], said[k][CYCLES]) for k in B]}
    pair.update({w: [(said[w, k[1]][EARLY][lv], said[w, k[1]][CYCLES][lv]) for k, lv in zip(B, v)] for w, v in beside.items()})
    less = {w: mean([[(e is not None) * ((e != t) - (x is not None and x != t)) for e, x, t in zip(a, z, truth)] for a, z in v]) for w, v in pair.items()}
    zero = [0] * len(T)
    net = ft1.boot(less["engine"], zero, sites)                            # on the files that had a name after cycle 2: wrong then, minus wrong now
    beyond = ft1.boot(less["engine"], less["ordinary"], sites)
    share = lambda s: round(1 - (lambda q: q["right"] / max(1, q["named"]))(sums(s, truth)), 4)  # noqa: E731
    mended = {w: [changes(a, z, truth) + (share(a), share(z)) for a, z in v] for w, v in pair.items()}
    alone = {h: {c: mean([hit(halves[k][c][h]) for k in B]) for c in S} for h in ("rules alone", "guesser alone")}
    fixed = {k[1]: changes(said[k][EARLY], said[k][CYCLES], truth) for k in B}
    res.update({"growth ci90": rows, "engine minus the best rival ci90": rival, "best rival": best, "levels": beside, "early mistakes, right now, no name now, right names spoilt": fixed, "net ci90": net, "net, engine minus ordinary ci90": beyond, "corrected (wrong early, right now, no name now, right names spoilt, share wrong early, now)": mended, "go equals python": list(same.values()), "log": log,
                "test files": len(T), "there": collections.Counter(truth), "cycles": {c: len(v) for c, v in S.items()}, "upstream_tests": tests,
                "answers": {"%s %d" % k: [(R[i]["id"], y) for i, y in heard[k].items()] for k in B},
                "wrong on": {k[1]: collections.Counter("%s as %s" % (t, x) for x, t in zip(go[k], truth) if x and x != t).most_common(15) for k in B},
                "rules": {k[1]: {y: [[[(q, x.hex()) for q, x in cj] for cj in r] for r in v] for y, v in rules[k].items()} for k in B},
                "files": {"sample rows": hashlib.sha256(open(a.sample + "/rows.json", "rb").read()).hexdigest()}})
    last, early = [res["engine"][b][CYCLES] for b in res["engine"]], [res["engine"][b][EARLY] for b in res["engine"]]
    print("Go equals Python on", same, "of", len(T), "upstream tests", tests)
    print("found well after the last cycle", [s["good"] for s in last])
    for c in S:
        print("cycle %d, mean right names: engine %.1f, %s" % (c, sum(mine[c]), {h: round(sum(v[c]), 1) for h, v in alone.items()}))
    for k in B:
        print("after the last cycle, build %d: engine %s, %s" % (k[1], [last[k[1] - 1][x] for x in ("right", "named")], {h: [len(s["good"]), s["right"], s["named"]] for h, s in res["halves"][k[1]][CYCLES].items()}))
    print("growth", rows, "engine minus the best rival", best, rival, "levels", beside)
    print("early mistakes, right now, no name now, right names spoilt", fixed, "net", net, "minus the ordinary learner's", beyond)
    for w, v in mended.items():
        print("   %s: (wrong early, right now, no name now, right names spoilt, share wrong early, share wrong now) %s" % (w, v))
    n = collections.Counter(truth)
    floor = "a cycle has under 500 plain-text files" if min(map(len, S.values())) < 500 else "fewer than 12 kinds with %d test files" % seven.MIN_FILES if sum(v >= seven.MIN_FILES for y, v in n.items() if y != "txt") < 12 else ""
    tail = "From no kind at all, up to %d answers in %d cycles, %d builds. Kinds found well after cycles 1 to 8: %s. Mean right names of %d test files: %s. Ordinary learners with as many answers, at the engine's precision: asking where in doubt %.0f, asking at random %.0f. The same questions as the engine, but its guesser alone: %.0f, a random forest in place of our rules: %.0f. The best rival is '%s'; engine minus it: %.2f to %.2f points (three builds of one sample; the level of each rival and the best rival are chosen on the test in their favour). Of the wrong names given after cycle %d, no longer wrong at the end: %s; right names of then that are wrong at the end: %s. By the older, harder bar (half of the early mistakes gone in each build) it %s. The ordinary learner that asks where in doubt: gone %s, spoilt %s; its guesser alone: gone %s, spoilt %s. Named at the end: %s of the test files. Go and Python disagree on %d answers; cycles 1 to 7 are Python only. The answers are file endings." % (
        CYCLES * engine.ASK, CYCLES, BUILDS, "; ".join(",".join(str(len(res["engine"][b][c]["good"])) for c in S) for b in res["engine"]), len(T), ", ".join("%.0f" % sum(mine[c]) for c in S), sum(his["ordinary"]), sum(his["random"]), sum(his["guesser"]), sum(his["forest"]), best, 100 * rival[0], 100 * rival[1], EARLY,
        ", ".join("%d of %d" % (r + z, w) for w, r, z, _ in fixed.values()), ", ".join(str(v[3]) for v in fixed.values()), "passes" if all(2 * (r + z) >= w for w, r, z, _ in fixed.values()) else "fails",
        *[", ".join(f(v) for v in mended[w]) for w in ("ordinary", "guesser") for f in (lambda v: "%d of %d" % (v[1] + v[2], v[0]), lambda v: str(v[3]))],
        ", ".join("%.0f%%" % (100 * s["named"] / len(T)) for s in last), sum(len(T) - v for v in same.values()))
    res["outcome"] = outcome({"kinds": [len(s["good"]) for s in last], "last": [(s["named"], s["named"] - s["right"]) for s in last], "early": [(s["named"], s["named"] - s["right"]) for s in early],
                              "fixed": [(r + z, s) for _, r, z, s in fixed.values()], "net": net, "beyond": beyond, "rows": rows, "rival": rival, "share": sum(mine[CYCLES]) / max(1, sum(his[best])),
                              "broken": ", ".join(sorted({t for k in dirs for t in tests[k]} - set(tests["original"]))), "floor": floor}, tail)
    print("OUTCOME", res["outcome"])
    with open(a.out, "w") as h:
        json.dump(res, h, indent=1, sort_keys=True, default=str)


if __name__ == "__main__":
    main()
