#!/usr/bin/env python3
"""Relation experiment 3 (relations as candidate generators and constraints). Missing-check tasks on wrapped M3 development messages.
Python 3.9, standard library only. A task: the engine T_D lacks the check of ONE dependency D of the wire format (the truth E* has all of them).
A fix = a check "reject the message unless relation R holds". A candidate check is a relation spec in the relation learner's format."""
import json, random, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "relation_experiment2"))
import family as F

_FAM = {"sum8": lambda b: sum(b) & 255, "xor8": F._xor8}

# dependencies of each wire kind: name -> relation spec (the generator's truth)
def deps(kind):
    W = F.wrapper_relations(kind)
    names = {"K1": ["len0"], "K2": ["cks"], "K3": ["len0", "len1"], "K4": ["len0", "cks"]}[kind]
    return list(zip(names, W))


def holds(rel, w):
    sp = rel["spec"]; t = sp["target"]; wd = t["width"]
    n = len(w)
    off = t["offset"] + (n if t["offset"] < 0 else 0)
    if off < 0 or off + wd > n:
        return False
    cur = int.from_bytes(w[off:off + wd], "big" if t["endian"] == "be" else "little")
    if sp["type"] == "length":
        return cur == (sp["multiplier"] * n + rel["constant"]) % (1 << (8 * wd))
    if sp["type"] == "checksum":
        fam = _FAM.get(sp.get("family"))
        if fam is None:
            return False
        s, e = sp["span"]["start"], sp["span"]["end"]
        end = off if e == "field" else {"end": n, "end-1": n - 1, "end-2": n - 2, "end-4": n - 4, "end-8": n - 8}[e]
        if end <= s or end > n:
            return False
        seg = bytearray(w[s:end])
        for i in range(max(off, s), min(off + wd, end)):
            seg[i - s] = 0
        return cur == fam(bytes(seg)) % (1 << (8 * wd))
    return False


def break_only(kind, dep_name, w, rng):
    """A copy of valid wire message w that violates dependency dep_name and no other."""
    b = bytearray(w)
    pos = {"len0": 0, "len1": 1, "cks": len(b) - 1}[dep_name]
    b[pos] = (b[pos] + rng.choice((1, 2, 3, 5, 17))) % 256
    out = bytes(b)
    if kind == "K4" and dep_name == "len0":
        out = F.repair(out, [F.wrapper_relations("K4")[1]])     # keep the xor valid: only the length is wrong
    return out


def accepts_without(kind, dep_name, w):
    """T_D: every dependency except dep_name holds."""
    return all(holds(r, w) for n, r in deps(kind) if n != dep_name)


def accepts_all(kind, w):
    return all(holds(r, w) for _, r in deps(kind))


def grammar():
    """G0, the blind candidate grammar in its pre-declared order: length checks (width, offset, constant) then checksum checks (family, target, span start, span end)."""
    out = []
    for wd in (1, 2):
        for off in range(0, 8):
            for c in range(-4, 5):
                out.append({"spec": {"type": "length", "target": {"offset": off, "width": wd, "endian": "be"}, "multiplier": 1}, "constant": c, "status": "admitted"})
    for fam in ("sum8", "xor8"):
        for off in (-1, 0, 1, 2):
            for st in (0, 1, 2, 3):
                for en in ("end-1", "field", "end"):
                    out.append({"spec": {"type": "checksum", "target": {"offset": off, "width": 1, "endian": "be"}, "family": fam, "span": {"start": st, "end": en}}, "constant": 0, "status": "admitted"})
    return out


def shape(rel):
    sp = rel["spec"]
    return (sp["type"], sp.get("family"), sp["target"]["width"])


def self_test():
    rng = random.Random(1)
    G = grammar()
    assert len(G) == 144 + 96
    for kind in F.KINDS:
        for x in (bytes(range(1, 9)), bytes(range(40, 70))):
            w = F.wrap(kind, x)
            assert accepts_all(kind, w), kind
            for name, rel in deps(kind):
                assert holds(rel, w)
                bw = break_only(kind, name, w, rng)
                assert bw != w and not holds(rel, bw), (kind, name)
                assert accepts_without(kind, name, bw), (kind, name)       # only that dependency is broken
                # the true relation is in the blind grammar (an equivalent spelling, so that the experiment is about search, not expressibility)
                assert any(shape(g) == shape(rel) for g in G), (kind, name)
    # the K2 span "field" spelling holds exactly as the K2 truth
    w = F.wrap("K2", bytes(range(1, 9)))
    assert holds({"spec": {"type": "checksum", "target": {"offset": -1, "width": 1, "endian": "be"}, "family": "sum8", "span": {"start": 0, "end": "field"}}, "constant": 0}, w)
    print("checks self-test ok")


if __name__ == "__main__":
    self_test()
