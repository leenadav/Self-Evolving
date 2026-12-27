#!/usr/bin/env python3
"""FILETYPE-2: learn rules for four formats mimetype has no content rule for, add them to an ISOLATED copy of it, test once on new packages.

  python3 run.py --train DIR --test DIR --module DIR --work DIR --out result.json
The bars are read from the Go program's answers, not from the Python rules. Prints and writes counts only.
"""
import argparse
import collections
import hashlib
import json
import os
import random
import re
import subprocess
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import emit_go  # noqa: E402
import host  # noqa: E402
import run as ft1  # noqa: E402
import simple  # noqa: E402
import strings  # noqa: E402

NAME = {"py": "text/x-python", "rb": "text/x-ruby", "go": "text/x-go", "toml": "application/toml"}      # also the order in mimetype's tree
SIB = {"py": ("rb", "js", "sh"), "rb": ("py", "js", "sh"), "go": ("rs", "js", "proto"), "toml": ("yml", "cfg", "ini")}
CONFUSE = {"py": ("rb", "pyx", "sh"), "rb": ("py", "erb", "ex", "exs", "sh"), "go": ("rs", "c", "h", "java", "kt", "swift", "cs", "proto"),
           "toml": ("ini", "cfg", "conf", "properties", "yml")}
MIN_REC, MIN_GAIN, MAX_FP, MAX_CONFUSED, MAX_ALL, MAX_SHUFFLED, MIN_FILES, MIN_CONFUSERS = 0.85, 0.30, 0.01, 0.05, 0.02, 0.10, 100, 40
_D = {}


def install(root, rules):
    """Append the learned formats as the LAST children of text/plain: they see only files mimetype would have called plain text."""
    p = root + "/tree.go"
    tree = open(p).read()
    kids = ", ".join("learned" + f.capitalize() for f in NAME)
    tree, n = re.subn(r'(\n\ttext\s*= newMIME\("text/plain", "\.txt", magic\.Text, [^)]*)\)', lambda m: m[1] + ", " + kids + ")", tree)
    if n != 1:
        raise SystemExit("text/plain node not found: refused")
    tree += "\nvar (\n" + "".join('\tlearned%s = newMIME("%s", ".%s", magic.Learned%s)\n' % (f.capitalize(), NAME[f], f, f.capitalize()) for f in NAME) + ")\n"
    open(p, "w").write(tree)
    with open(root + "/internal/magic/learned.go", "w") as h:
        h.write("package magic\n\n" + ('import "bytes"\n\n' if any(any(r) for r in rules.values()) else "")
                + "\n".join(emit_go.go_func("Learned" + f.capitalize(), rules[f]) for f in NAME))


def job(a):
    label, m = a
    (R, X), (_, Z) = _D["d"]
    Y = [r["y"] for r in R]
    S = [r["site"] for r in R]
    if m == "nearest":
        f = simple.nearest_grams(X)
        return a, [f(z) for z in Z]
    if m == "forest":
        return a, simple.forest(X, Y, list(NAME), Z)
    if m == "five_sites":
        f = simple.five_sites(X, Y, S, range(len(X)), label, SIB[label])
        return a, [f(z) for z in Z]
    if m.startswith("shuffled"):
        random.Random(int(m[8:])).shuffle(Y)
    pos = sum(1 << i for i, y in enumerate(Y) if y == label)
    v = strings.learn_vote(X, S, pos, ((1 << len(X)) - 1) & ~pos)
    return a, (v, [strings.vote(v, z) for z in Z])


def count(pred, Y, label):
    n = sum(y == label for y in Y)
    return {"tp": sum(1 for p, y in zip(pred, Y) if p and y == label), "n": n, "fp": sum(1 for p, y in zip(pred, Y) if p and y != label), "neg": len(Y) - n}


def verdict(new, old, shuffled, groups):
    """False positives count only against files mimetype calls plain text today: the rules are never asked about any other."""
    if new["n"] < MIN_FILES or groups < MIN_FILES or new["confusers"] < MIN_CONFUSERS:
        return "undecidable"
    miss = [] if new["tp"] >= MIN_REC * new["n"] else ["recall"]
    miss += [] if new["tp"] - old["tp"] >= MIN_GAIN * new["n"] else ["gain"]
    miss += [] if new["fp_plain"] <= MAX_FP * new["neg_plain"] else ["false positives"]
    miss += [] if new["confused"] <= MAX_CONFUSED * new["confusers"] else ["confusers"]
    miss += [] if all(s["tp"] <= MAX_SHUFFLED * s["n"] for s in shuffled) else ["shuffle"]
    return "misses " + ", ".join(miss) if miss else "ADDED"


def outcome(v, wrong, plain, broken, rivals, other_toml=99):
    n = [f for f in NAME if v[f] == "ADDED"]
    if other_toml < 30:
        n = ["TOML (pyproject.toml/Cargo.toml)" if f == "toml" else f for f in n]
    bad = (["wrong new names on %d of %d other plain-text files" % (wrong, plain)] if wrong > MAX_ALL * plain else []) + (["mimetype's own tests: " + broken] if broken else [])
    if bad:
        return "NOT USABLE TOGETHER: " + "; ".join(bad) + ". " + str(v) + rivals
    return ("%d OF 4 (four of five screened formats; JavaScript was screened out on the training result): rules produced from examples let an isolated "
            "copy of mimetype name %s on new packages (dev, not counted). %s%s" % (len(n), ", ".join(n) or "no new format", v, rivals))


def go_tests(d):
    t = subprocess.run(["go", "test", "./..."], cwd=d + "/m", env=host.ENV, capture_output=True, text=True)
    return sorted(ln.strip().split(" (")[0] for ln in t.stdout.splitlines() if ln.lstrip().startswith("--- FAIL")) or (["build or run error"] if t.returncode else [])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--train", "--test", "--module", "--work", "--out"):
        ap.add_argument(k, required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit("%s exists: one run only" % a.out)
    _D["d"] = (ft1.load(a.train), ft1.load(a.test))
    (TR, _), (T, _) = _D["d"]
    Y, TY = [r["y"] for r in T], [r["y"] for r in TR]
    todo = [("all", "forest"), ("all", "nearest")] + [(f, m) for m in ["engine", "five_sites"] + ["shuffled%d" % i for i in range(1, 6)] for f in NAME]
    with Pool(4) as p:
        got = dict(p.imap_unordered(job, todo))
    rules = {f: got[f, "engine"][0] for f in NAME}
    fs = [os.path.join(a.test, "files", "%s.bin" % r["id"]) for r in T]
    orig = host.build(a.work, "original", a.module, None)
    new = host.build(a.work, "learned", a.module, None, lambda root: install(root, rules))
    A, B = host.ask(orig, fs), host.ask(new, fs)
    sha = lambda d: hashlib.sha256(open(os.path.join(d, "rows.json"), "rb").read()).hexdigest()  # noqa: E731
    res, said, line = {"train_rows_sha256": sha(a.train), "test_rows_sha256": sha(a.test), "formats": {}}, {}, []
    for f in NAME:
        P = {"mimetype today": [NAME[f] in c for c in A], "mimetype + learned": [NAME[f] in c for c in B], "engine rule alone": got[f, "engine"][1],
             "nearest neighbour": [j > 0 and TY[i] == f for j, i in got["all", "nearest"]], "five strings": got[f, "five_sites"], "random forest": got["all", "forest"][f]}
        P.update({"shuffled%d" % i: got[f, "shuffled%d" % i][1] for i in range(1, 6)})
        sc = {k: count(p, Y, f) for k, p in P.items()}
        plain = [i for i, c in enumerate(A) if c[0] == "text/plain" and Y[i] != f]
        conf = [i for i in plain if Y[i] in CONFUSE[f]]
        for k, p in P.items():
            sc[k].update(fp_plain=sum(bool(p[i]) for i in plain), neg_plain=len(plain), confused=sum(bool(p[i]) for i in conf), confusers=len(conf))
        I = [i for i, y in enumerate(Y) if y == f]
        site = [T[i]["site"] for i in I]
        said[f] = verdict(sc["mimetype + learned"], sc["mimetype today"], [sc["shuffled%d" % i] for i in range(1, 6)], len(set(site)))
        ci = {k: ft1.boot([P["mimetype + learned"][i] for i in I], [P[k][i] for i in I], site) if I else None for k in ("mimetype today", "nearest neighbour", "five strings")}
        kinds = collections.Counter(T[i]["src"] + " " + T[i]["name"] for i in I) if f == "toml" else collections.Counter(T[i]["src"] for i in I)
        hit = collections.Counter(T[i]["src"] + " " + T[i]["name"] if f == "toml" else T[i]["src"] for i in I if P["mimetype + learned"][i])
        fp = collections.Counter(y for y, p in zip(Y, P["mimetype + learned"]) if p and y != f)
        res["formats"][f] = {"verdict": said[f], "groups": len(set(site)), "scores": sc, "learned_minus": ci, "by_source": {k: [hit[k], v] for k, v in kinds.items()},
                             "false_positive_formats": fp, "rules": [[[(p, s.hex()) for p, s in c] for c in r] for r in rules[f]]}
        print("%s: %s | groups %d | false positives by format %s" % (f, said[f], len(set(site)), dict(fp)))
        for k, s in sc.items():
            print("   %-20s %3d/%d  FP on plain-text files %d/%d  on confusers %d/%d  on all files %d/%d" % (
                k, s["tp"], s["n"], s["fp_plain"], s["neg_plain"], s["confused"], s["confusers"], s["fp"], s["neg"]))
        print("   difference, 90% interval:", {k: v and [round(x, 3) for x in v] for k, v in ci.items()})
        print("   by source:", {k: "%d/%d" % (hit[k], v) for k, v in kinds.most_common(8)})
        near = [j >= 0.5 and TY[i] == f for j, i in got["all", "nearest"]]
        res["formats"][f]["near_copy"] = {str(w).lower(): dict({k: sum(P[k][i] for i in I if near[i] == w) for k in
                                                                ("mimetype + learned", "nearest neighbour", "random forest")}, n=sum(near[i] == w for i in I)) for w in (True, False)}
        print("   near copy of a training file (similarity >= .5, same format):", res["formats"][f]["near_copy"])
        far = res["formats"][f]["near_copy"]["false"]
        line.append("%s of %d (not near a training file: %d of %d): " % (f, sc["five strings"]["n"], far["mimetype + learned"], far["n"]) + ", ".join("%s %d FP %d" % (k, sc[k]["tp"], sc[k]["fp_plain"]) for k in (
            "mimetype + learned", "nearest neighbour", "five strings", "random forest")))
    other = [i for i, y in enumerate(Y) if y not in NAME and A[i][0] == "text/plain"]
    odd = [i for i, y in enumerate(Y) if y == "toml" and T[i]["name"] not in ("pyproject.toml", "Cargo.toml")]
    res["toml_other_than_pyproject_and_cargo"] = [sum(NAME["toml"] in B[i] for i in odd), len(odd)]
    aside = os.path.join(a.test, "aside")
    ap_ = sorted(os.path.join(aside, x) for x in os.listdir(aside)) if os.path.isdir(aside) else []
    res["toml_under_another_name_called_toml"] = [sum(NAME["toml"] in c for c in host.ask(new, ap_)) if ap_ else 0, len(ap_)]
    wrong = [i for i in other if A[i][0] != B[i][0]]
    unseen = [i for i in other if T[i]["unseen"]]
    res["new_names_on_other_files"] = [len(wrong), len(other)]
    res["new_names_on_formats_never_trained"] = [sum(i in wrong for i in unseen), len(unseen)]
    res["changed_answers_that_were_not_plain_text"] = sum(x[0] != y[0] and x[0] != "text/plain" for x, y in zip(A, B))
    before, after = go_tests(orig), go_tests(new)
    res["upstream_tests"] = {"original": before, "learned": after}
    for k in ("toml_other_than_pyproject_and_cargo", "toml_under_another_name_called_toml", "new_names_on_other_files", "new_names_on_formats_never_trained", "changed_answers_that_were_not_plain_text", "upstream_tests"):
        print(k, res[k])
    res["outcome"] = outcome(said, len(wrong), len(other), ", ".join(sorted(set(after) - set(before))),
                             ". This is not an advantage over a simple method: " + "; ".join(line), len(odd))
    print("OUTCOME", res["outcome"])
    with open(a.out, "w") as h:
        json.dump(res, h, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
