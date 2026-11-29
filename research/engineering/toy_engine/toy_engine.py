#!/usr/bin/env python3
"""Toy-engine template for the M3 synthetic task generator (scaffolding; the generator spec is the theorist's and is not yet in).
A toy engine is a byte classifier whose source is rendered from a list of capabilities. D0 has every capability; a target T has some knocked out.
`instantiate(spec, out_dir)` writes, for one task:
  d0/src/engine.py        full engine (the oracle, never shown to a system under test)
  target/src/engine.py    knocked-out engine (the target the system sees)
  inputs/, inputs.jsonl   interface inputs (opaque ids)
  labels.jsonl            D0's output per input ({input_id, label}); usable as a reference
  interface.json          interface/1 manifest (target source, executor with one {input}, inputs, references: labels, budget)
  keys/key.json           held by the generator only: knocked-out capabilities and their key clusters (inputs where D0 and T differ)
Python 3.9, standard library only. Rendered engines use only the standard library, so they run under the jail's read-only /usr.
Contains no content from the engine under study: every name, constant and class is drawn from the seed."""
import hashlib, json, os, random, subprocess, sys

KINDS = ("prefix", "range", "length", "relation", "table")


def _ident(rng, n=6):
    return "".join(rng.choice("abcdefghjkmnpqrstuvwxyz") for _ in range(n))


def make_capabilities(seed, n, kinds=KINDS, stride=0):
    """Draw n capabilities. stride > 0 makes the constants of each kind form a regular progression (a learnable regularity for M3);
    stride = 0 draws them independently."""
    rng = random.Random(seed)
    caps, used_first = [], set()
    for i in range(n):
        k = kinds[i % len(kinds)]
        first = (0x20 + i * stride) % 0xE0 + 0x10 if stride else rng.randrange(0x10, 0xF0)
        while first in used_first:
            first = first % 0xE0 + 0x10 + 1
        used_first.add(first)
        cap = {"id": "c%02d" % i, "kind": k, "label": _ident(rng), "first": first}
        if k == "prefix":
            cap["prefix"] = [first, rng.randrange(0, 256)]
        elif k == "range":
            lo = rng.randrange(0, 200); cap.update(pos=rng.randrange(1, 6), lo=lo, hi=lo + rng.randrange(4, 40))
        elif k == "length":
            cap["length"] = rng.randrange(10, 30)
        elif k == "relation":
            cap.update(i=rng.randrange(1, 4), j=rng.randrange(4, 8), delta=rng.randrange(1, 255))
        elif k == "table":
            cap["values"] = sorted({first, (first + 1 + (stride or rng.randrange(1, 9))) % 256})
        caps.append(cap)
    return caps


def _cond(c):
    k = c["kind"]
    if k == "prefix":
        return "d[:2] == bytes(%r)" % (c["prefix"],)
    if k == "range":
        return "d[0] == %d and %d <= d[%d] <= %d" % (c["first"], c["lo"], c["pos"], c["hi"])
    if k == "length":
        return "d[0] == %d and len(d) == %d" % (c["first"], c["length"])
    if k == "relation":
        return "d[0] == %d and d[%d] == (d[%d] + %d) %% 256" % (c["first"], c["i"], c["j"], c["delta"])
    if k == "table":
        return "d[0] in %r" % (tuple(c["values"]),)
    raise ValueError(k)


def render_engine(caps, knocked=()):
    """Source text of an engine with the capabilities in `caps` minus the ids in `knocked`."""
    lines = ["import sys", "d = open(sys.argv[1], 'rb').read()", "if len(d) < 8:", "    print('none')", "    sys.exit(0)"]
    first = True
    for c in caps:
        if c["id"] in knocked:
            continue
        lines.append("%s %s:" % ("if" if first else "elif", _cond(c)))
        lines.append("    print(%r)" % c["label"])
        first = False
    lines.append("%s" % ("else:" if not first else "if True:"))
    lines.append("    print('none')")
    return "\n".join(lines) + "\n"


def _sample(rng, c, size=14):
    """One input that satisfies capability c (and, by construction, not another capability's guard except through a shared first byte)."""
    d = bytearray(rng.randrange(0, 256) for _ in range(size))
    k = c["kind"]
    d[0] = c["first"]
    if k == "prefix":
        d[0], d[1] = c["prefix"]
    elif k == "range":
        d[c["pos"]] = rng.randrange(c["lo"], c["hi"] + 1)
    elif k == "length":
        d = bytearray(rng.randrange(0, 256) for _ in range(c["length"])); d[0] = c["first"]
    elif k == "relation":
        d[c["i"]] = (d[c["j"]] + c["delta"]) % 256
    elif k == "table":
        d[0] = rng.choice(c["values"])
    return bytes(d)


def run_engine(path, input_path):
    return subprocess.run([sys.executable, path, input_path], capture_output=True, stdin=subprocess.DEVNULL, timeout=10).stdout.decode()


def instantiate(spec, out_dir):
    """spec: {seed, n_caps, kinds?, stride?, knock: [ids] or n_knock, per_cap, background}"""
    seed = int(spec["seed"]); rng = random.Random(seed * 7919 + 1)
    caps = make_capabilities(seed, int(spec["n_caps"]), tuple(spec.get("kinds", KINDS)), int(spec.get("stride", 0)))
    ids = [c["id"] for c in caps]
    knock = list(spec["knock"]) if "knock" in spec else sorted(rng.sample(ids, int(spec.get("n_knock", 1))))
    for sub in ("d0/src", "target/src", "inputs", "keys"):
        os.makedirs(os.path.join(out_dir, sub), exist_ok=True)
    open(os.path.join(out_dir, "d0/src/engine.py"), "w").write(render_engine(caps))
    open(os.path.join(out_dir, "target/src/engine.py"), "w").write(render_engine(caps, knock))
    rows, origin = [], {}
    n = 0
    for c in caps:
        for _ in range(int(spec.get("per_cap", 20))):
            n += 1; origin["x%05d" % n] = c["id"]
    for _ in range(int(spec.get("background", 100))):
        n += 1; origin["x%05d" % n] = None
    order = list(origin); random.Random(seed).shuffle(order)
    by_id = {c["id"]: c for c in caps}
    for iid in order:
        cid = origin[iid]
        if cid:
            data = _sample(rng, by_id[cid])
        else:
            data = bytes([rng.randrange(0, 256) for _ in range(rng.randrange(8, 24))])
        p = os.path.join(out_dir, "inputs", iid + ".bin"); open(p, "wb").write(data)
        rows.append({"input_id": iid, "path": "inputs/%s.bin" % iid})
    open(os.path.join(out_dir, "inputs.jsonl"), "w").write("\n".join(json.dumps(r) for r in rows) + "\n")
    labels, tgt, key = [], {}, {}
    for r in rows:
        p = os.path.join(out_dir, r["path"])
        l0 = run_engine(os.path.join(out_dir, "d0/src/engine.py"), p)
        t = run_engine(os.path.join(out_dir, "target/src/engine.py"), p)
        labels.append({"input_id": r["input_id"], "label": l0})
        tgt[r["input_id"]] = (l0, t)
    key_ids = sorted(i for i, (a, b) in tgt.items() if a != b)
    open(os.path.join(out_dir, "labels.jsonl"), "w").write("\n".join(json.dumps(r) for r in labels) + "\n")
    iface = {"target_source": "target/src", "executor": [sys.executable, os.path.join(os.path.abspath(out_dir), "target/src/engine.py"), "{input}"],
             "projection": "one class word on stdout; the word none when no class applies", "inputs": "inputs.jsonl",
             "references": {"labels": "labels.jsonl"}, "budget": {"wall_seconds": 600, "reference_queries": 0, "executor_timeout_seconds": 10}}
    json.dump(iface, open(os.path.join(out_dir, "interface.json"), "w"), indent=1)
    key = {"seed": seed, "knocked": knock, "capabilities": caps, "key_cluster": key_ids,
           "per_knocked": {k: sorted(i for i in key_ids if origin[i] == k) for k in knock}}
    json.dump(key, open(os.path.join(out_dir, "keys/key.json"), "w"), indent=1)
    h = hashlib.sha256()
    for name in sorted(("d0/src/engine.py", "target/src/engine.py", "inputs.jsonl", "labels.jsonl")):
        h.update(open(os.path.join(out_dir, name), "rb").read())
    return {"out_dir": out_dir, "task_sha256": h.hexdigest(), "knocked": knock, "key_size": len(key_ids)}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--spec", required=True, help="JSON spec file"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    print(json.dumps(instantiate(json.load(open(a.spec)), a.out)))
