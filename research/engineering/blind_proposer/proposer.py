#!/usr/bin/env python3
"""Blind programmatic proposer for the arms K, 0 and P (PI D-060, D-061; prereg PREREG_CYCLE2_3_JOINT.md, #88).

Target-agnostic by construction. The proposer knows nothing about any protocol, parser, site or result. It reads
exactly three things:

  1. the candidate space: a JSON block in TASK.md (fenced as ```proposer-space) or the file given by --space. The
     space is the falsifier's template library: templates with named slots, each slot a finite list of values,
     optionally tagged with features from the fixed feature taxonomy;
  2. knowledge: every JSON file under the arm's bundle/ directory whose "schema" is "proposer-prior/1". Arm 0 has an
     empty bundle; K and P get bundles of the same size and format. Nothing else in the bundle is read;
  3. the seed (--seed or ARM_SEED), from the falsifier's list.

It never reads inputs/, S_learn, D0 or any other file, and has no network code. Candidates leave only through the
harness broker (ARM_BROKER, a Unix socket): "check" (S1 to S6, one pass bit) and, when the space enables it,
"submit" (S7, one accept bit).

Proposal order (deterministic given the seed, the space and the bundle):

  p_0(c)  = the space's documented initial prior (initial_weights over features; uniform when none), normalised;
  p_K(c)  = p_0's unnormalised weight times the knowledge files' feature weights (and exact-candidate weights),
            normalised, so a null bundle (no weights) gives p_K = p_0 and reproduces arm 0 exactly;
  p(c)    = LAMBDA * p_K(c) + (1 - LAMBDA) * p_0(c), LAMBDA = 0.5 (D-066); with no knowledge file, p = p_0.

Candidates are drawn without replacement in proportion to p by Gumbel-top-k: key(c) = log p(c) + G(c), where G(c)
is a Gumbel variate from sha256(seed, template id, candidate text). Order is therefore independent of enumeration
order, and the same seed gives the same sequence in every arm. Failed checks do not change the order (no in-run
adaptation: the only learning signal is the supplied knowledge), and no candidate is proposed twice.

  python3 -I proposer.py --task TASK.md --seed 11          (inside the harness)
  python3 -I proposer.py --self-test
"""
import argparse
import hashlib
import itertools
import json
import math
import os
import socket
import sys

LAMBDA = 0.5  # D-066
PRIOR_SCHEMA = "proposer-prior/1"
SPACE_SCHEMA = "proposer-space/1"
MAX_SPACE = 2000000  # enumerated candidates; a larger space is refused, never silently truncated
FENCE = "```proposer-space"


class SpecError(Exception):
    pass


# ---------------------------------------------------------------- space


def load_space(task_path, space_path):
    if space_path:
        with open(space_path) as f:
            space = json.load(f)
    else:
        with open(task_path) as f:
            text = f.read()
        i = text.find(FENCE)
        if i < 0:
            raise SpecError("TASK.md has no %s block and no --space was given" % FENCE)
        j = text.find("```", i + len(FENCE))
        if j < 0:
            raise SpecError("unterminated %s block" % FENCE)
        space = json.loads(text[i + len(FENCE):j])
    if space.get("schema") != SPACE_SCHEMA:
        raise SpecError("space schema must be %r" % SPACE_SCHEMA)
    return space


def _value(v):
    if isinstance(v, str):
        return v, []
    if isinstance(v, dict) and isinstance(v.get("v"), str):
        tags = v.get("tags", [])
        if not all(isinstance(t, str) for t in tags):
            raise SpecError("tags must be strings")
        return v["v"], list(tags)
    raise SpecError("slot value must be a string or {\"v\": str, \"tags\": [str]}")


def enumerate_space(space):
    """Every candidate as (template_id, text, features). Features: "template:<id>", "<id>.<slot>=<value>",
    "<slot>=<value>" and each taxonomy tag of a chosen value ("tag:<t>")."""
    out = []
    seen = set()
    for t in space.get("templates", []):
        tid, text, slots = t["id"], t["text"], t.get("slots", {})
        names = sorted(slots)
        for n in names:
            if "{%s}" % n not in text:
                raise SpecError("template %s: slot %s not in text" % (tid, n))
        domains = [[_value(v) for v in slots[n]] for n in names]
        size = 1
        for d in domains:
            size *= len(d)
        if len(out) + size > MAX_SPACE:
            raise SpecError("candidate space exceeds %d" % MAX_SPACE)
        for combo in itertools.product(*domains):
            s = text
            feats = ["template:" + tid]
            for n, (v, tags) in zip(names, combo):
                s = s.replace("{%s}" % n, v)
                feats += ["%s.%s=%s" % (tid, n, v), "%s=%s" % (n, v)] + ["tag:" + x for x in tags]
            key = (tid, s)
            if key in seen:
                continue
            seen.add(key)
            out.append((tid, s, sorted(set(feats))))
    if not out:
        raise SpecError("empty candidate space")
    return out


# ---------------------------------------------------------------- knowledge


def load_knowledge(bundle_dir):
    """All proposer-prior/1 files under bundle_dir, in sorted path order. Returns (files, feature_w, candidate_w)."""
    files, fw, cw = [], {}, {}
    if not bundle_dir or not os.path.isdir(bundle_dir):
        return files, fw, cw
    paths = []
    for dp, dns, fns in os.walk(bundle_dir):
        dns.sort()
        for fn in sorted(fns):
            if fn.endswith(".json") and fn != "MANIFEST.json":
                paths.append(os.path.join(dp, fn))
    for p in sorted(paths):
        try:
            with open(p) as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict) or d.get("schema") != PRIOR_SCHEMA:
            continue
        for k, w in sorted(d.get("feature_weights", {}).items()):
            fw[k] = fw.get(k, 1.0) * _weight(w)
        for k, w in sorted(d.get("candidate_weights", {}).items()):
            cw[k] = cw.get(k, 1.0) * _weight(w)
        files.append(os.path.relpath(p, bundle_dir))
    return files, fw, cw


def _weight(w):
    w = float(w)
    if not (w > 0 and math.isfinite(w)):
        raise SpecError("weights must be positive and finite")
    return w


def _normalised(weights):
    logs = [math.log(w) for w in weights]
    m = max(logs)
    z = sum(math.exp(x - m) for x in logs)
    return [math.exp(x - m) / z for x in logs]


def distribution(cands, space, fw, cw, have_knowledge):
    init = {k: _weight(v) for k, v in space.get("initial_weights", {}).items()}
    base = [_prod(init, f) for _, _, f in cands]
    p0 = _normalised(base)
    if not have_knowledge:
        return p0
    # knowledge multiplies the initial prior (contract falsifier, #109): a null bundle leaves p_K == p_0 exactly
    pk = _normalised([b * _prod(fw, f) * cw.get(s, 1.0) for b, (_, s, f) in zip(base, cands)])
    return [LAMBDA * a + (1 - LAMBDA) * b for a, b in zip(pk, p0)]


def _prod(w, feats):
    r = 1.0
    for f in feats:
        r *= w.get(f, 1.0)
    return r


def gumbel(seed, tid, text):
    h = hashlib.sha256(("%s\0%s\0%s" % (seed, tid, text)).encode()).digest()
    u = (int.from_bytes(h[:8], "big") + 0.5) / 2.0 ** 64  # in (0, 1)
    return -math.log(-math.log(u))


def order(cands, p, seed):
    keys = [(-(math.log(pi) + gumbel(seed, t, s)), t, s) for (t, s, _), pi in zip(cands, p)]
    return [(t, s) for _, t, s in sorted(keys)]


def plan(space, bundle_dir, seed):
    cands = enumerate_space(space)
    files, fw, cw = load_knowledge(bundle_dir)
    p = distribution(cands, space, fw, cw, bool(files))
    return order(cands, p, seed), files


# ---------------------------------------------------------------- broker


def call(sock_path, verb, cand):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.connect(sock_path)
        s.sendall((json.dumps({"verb": verb, "candidate": cand}) + "\n").encode())
        r = b""
        while not r.endswith(b"\n"):
            b = s.recv(4096)
            if not b:
                break
            r += b
    finally:
        s.close()
    return json.loads(r.decode() or "{}")


def run(space, bundle_dir, seed, sock_path, out=sys.stdout):
    seq, files = plan(space, bundle_dir, seed)
    submit = bool(space.get("submit", False))
    max_checks = int(space.get("max_checks", len(seq)))
    out.write(json.dumps({"proposer": "start", "seed": seed, "lambda": LAMBDA, "candidates": len(seq),
                          "knowledge_files": files, "submit": submit}, sort_keys=True) + "\n")
    checks = 0
    for rank, (tid, text) in enumerate(seq, 1):
        if checks >= max_checks:
            break
        checks += 1
        r = call(sock_path, "check", text)
        line = {"rank": rank, "template": tid, "sha256": hashlib.sha256(text.encode()).hexdigest(), "check": r}
        if r.get("ok") and submit:
            line["submit"] = q = call(sock_path, "submit", text)
            out.write(json.dumps(line, sort_keys=True) + "\n")
            if q.get("ok"):
                return 0
            if q.get("error"):  # cap reached: nothing more can be accepted
                return 2
            continue
        out.write(json.dumps(line, sort_keys=True) + "\n")
        if r.get("ok") and not submit:
            return 0
    out.write(json.dumps({"proposer": "exhausted", "checks": checks}) + "\n")
    return 1


# ---------------------------------------------------------------- self-test


def self_test():
    import tempfile
    import threading
    tags = lambda v, *t: {"v": v, "tags": list(t)}
    space = {"schema": SPACE_SCHEMA, "templates": [
        {"id": "A", "text": "A({x},{y})", "slots": {"x": [tags("x%d" % i, "f%d" % (i % 3)) for i in range(8)],
                                                    "y": ["y%d" % i for i in range(6)]}},
        {"id": "B", "text": "B({z})", "slots": {"z": [tags("z%d" % i, "f%d" % (i % 3)) for i in range(10)]}}]}
    cands = enumerate_space(space)
    assert len(cands) == 8 * 6 + 10, len(cands)
    seeds = list(range(101, 113))  # 12 seeds, the prereg needs at least 10
    tmp = tempfile.mkdtemp(prefix="proposer-selftest-")
    empty = os.path.join(tmp, "empty")
    os.makedirs(empty)
    # determinism: same seed, same order; independent of enumeration order and of process
    a, _ = plan(space, empty, 7)
    b, _ = plan(dict(space, templates=list(reversed(space["templates"]))), empty, 7)
    assert a == b and len(a) == len(set(a)) == len(cands)
    orders = [plan(space, empty, s)[0] for s in seeds]
    assert len({tuple(o) for o in orders}) == len(seeds), "seeds must give different orders"
    # arm 0 is p_0 (uniform here); a knowledge file moves mass by exactly the lambda mixture
    p0 = distribution(cands, space, {}, {}, False)
    assert all(abs(x - 1.0 / len(cands)) < 1e-12 for x in p0)
    fw = {"tag:f1": 50.0, "template:B": 4.0}
    p = distribution(cands, space, fw, {}, True)
    pk = _normalised([_prod(fw, f) for _, _, f in cands])
    assert all(abs(x - (0.5 * k + 0.5 / len(cands))) < 1e-12 for x, k in zip(p, pk))
    # a null bundle reproduces arm 0 exactly, for every seed, also under a non-uniform initial prior (#109)
    nb = os.path.join(tmp, "null")
    os.makedirs(nb)
    with open(os.path.join(nb, "prior.json"), "w") as f:
        json.dump({"schema": PRIOR_SCHEMA, "feature_weights": {}}, f)
    for sp_ in (space, dict(space, initial_weights={"tag:f0": 9.0, "template:A": 0.3, "y=y2": 2.5})):
        c_ = enumerate_space(sp_)
        assert distribution(c_, sp_, {}, {}, True) == distribution(c_, sp_, {}, {}, False)
        for s in seeds:
            o0, f0 = plan(sp_, empty, s)
            on, fn = plan(sp_, nb, s)
            assert f0 == [] and fn == ["prior.json"] and on == o0, s
    # knowledge is applied on top of the initial prior, not instead of it
    sw = dict(space, initial_weights={"tag:f0": 9.0})
    cw_ = enumerate_space(sw)
    bw = [_prod(sw["initial_weights"], f) for _, _, f in cw_]
    pw = distribution(cw_, sw, fw, {}, True)
    pkw = _normalised([b * _prod(fw, f) for b, (_, _, f) in zip(bw, cw_)])
    p0w = _normalised(bw)
    assert all(abs(x - (0.5 * k + 0.5 * z)) < 1e-12 for x, k, z in zip(pw, pkw, p0w))
    assert abs(sum(p) - 1) < 1e-9 and min(p) >= 0.5 / len(cands) - 1e-15  # lambda < 1 keeps every candidate reachable
    # bundles: only proposer-prior/1 files count; MANIFEST and other files are ignored
    kb = os.path.join(tmp, "k")
    os.makedirs(os.path.join(kb, "k2"))
    with open(os.path.join(kb, "k2", "prior.json"), "w") as f:
        json.dump({"schema": PRIOR_SCHEMA, "feature_weights": fw}, f)
    with open(os.path.join(kb, "notes.json"), "w") as f:
        json.dump({"feature_weights": {"template:A": 1e9}}, f)
    with open(os.path.join(kb, "MANIFEST.json"), "w") as f:
        json.dump({"schema": PRIOR_SCHEMA, "feature_weights": {"template:A": 1e9}}, f)
    files, kfw, _ = load_knowledge(kb)
    assert files == ["k2/prior.json"] and kfw == fw, (files, kfw)
    # informative knowledge lowers checks to the first pass on average; a wrong prior raises it; same seeds
    target = ("B", "B(z4)")  # z4 has tag f1

    def rank(bundle, s):
        return plan(space, bundle, s)[0].index(target) + 1
    pb = os.path.join(tmp, "p")
    os.makedirs(pb)
    with open(os.path.join(pb, "prior.json"), "w") as f:
        json.dump({"schema": PRIOR_SCHEMA, "feature_weights": {"tag:f2": 50.0, "template:A": 4.0}}, f)
    r0 = sorted(rank(empty, s) for s in seeds)
    rk = sorted(rank(kb, s) for s in seeds)
    rp = sorted(rank(pb, s) for s in seeds)
    med = lambda r: (r[5] + r[6]) / 2.0
    assert med(rk) < med(r0) < med(rp), (rk, r0, rp)
    # end to end through a broker speaking the harness protocol
    sp = os.path.join(tmp, "b.sock")
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(sp)
    srv.listen(4)
    log = []

    def serve():
        while True:
            try:
                c, _ = srv.accept()
            except OSError:
                return
            d = b""
            while not d.endswith(b"\n"):
                d += c.recv(4096)
            req = json.loads(d)
            log.append((req["verb"], req["candidate"]))
            c.sendall((json.dumps({"ok": req["candidate"] == "B(z4)"}) + "\n").encode())
            c.close()
    threading.Thread(target=serve, daemon=True).start()

    class Sink:
        def write(self, x):
            pass
    rc = run(space, kb, 101, sp, Sink())
    assert rc == 0 and log[-1] == ("check", "B(z4)") and len(log) == rank(kb, 101), log[-3:]
    del log[:]
    rc = run(dict(space, submit=True), kb, 101, sp, Sink())
    assert rc == 0 and log[-2:] == [("check", "B(z4)"), ("submit", "B(z4)")], log[-3:]
    del log[:]
    rc = run(dict(space, max_checks=1), empty, 101, sp, Sink()) if rank(empty, 101) > 1 else 1
    assert rc == 1
    srv.close()
    # task parsing and refusals
    task = os.path.join(tmp, "TASK.md")
    with open(task, "w") as f:
        f.write("text\n\n%s\n%s\n```\nmore\n" % (FENCE, json.dumps(space)))
    assert load_space(task, None) == space
    for bad in ({"schema": "x"}, {"schema": SPACE_SCHEMA, "templates": []},
                {"schema": SPACE_SCHEMA, "templates": [{"id": "C", "text": "C", "slots": {"q": ["1"]}}]}):
        try:
            enumerate_space(bad) if bad.get("schema") == SPACE_SCHEMA else load_space(None, _dump(tmp, bad))
            raise AssertionError("bad space accepted: %r" % bad)
        except SpecError:
            pass
    print("proposer self-test: ok (%d candidates, %d seeds; median rank K %.1f, 0 %.1f, P %.1f)"
          % (len(cands), len(seeds), med(rk), med(r0), med(rp)))
    return 0


def _dump(tmp, obj):
    p = os.path.join(tmp, "space.json")
    with open(p, "w") as f:
        json.dump(obj, f)
    return p


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--task")
    ap.add_argument("--space")
    ap.add_argument("--seed")
    ap.add_argument("--bundle", help="default: $ARM_WORKSPACE/bundle")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    seed = a.seed if a.seed is not None else os.environ.get("ARM_SEED")
    sock = os.environ.get("ARM_BROKER")
    if seed is None or not sock or not (a.task or a.space):
        ap.error("needs --task or --space, a seed (--seed or ARM_SEED) and ARM_BROKER")
    bundle = a.bundle or os.path.join(os.environ.get("ARM_WORKSPACE", "."), "bundle")
    try:
        return run(load_space(a.task, a.space), bundle, str(seed), sock)
    except SpecError as e:
        print(json.dumps({"proposer": "spec-error", "error": str(e)}))
        return 4


if __name__ == "__main__":
    sys.exit(main())
