#!/usr/bin/env python3
"""Independent guard audit for every registered E-CUM store representation (independently agent-authored, not human-authored).
Public M3 dev tasks only; no sealed data, no LLM. Each representation is a black box behind the IE's interface:
representations.REGISTRY, rep.build(log) (logs written through production accept_log.append), rep.shuffle, rep.store_order
and representations.arm_order(rep, cands, store_bytes). interleave.py is pinned by hash; the representation files' hashes are recorded.

Per task (100 public dev tasks, 3 COLD orders), per representation, these stores go through arm_order:
  decoy      20 copies of the accepted decoy that ranks the true fix lowest under THIS representation (best of --trials decoys)
  cover      one accept for every candidate that shares no template, vrule or offset with the true fix (the count-store adversary)
  trained    the true fixes of the E1 tasks (SELF-like), and SHUFFLED = rep.shuffle(trained, seed)
  empty-log  rep.build of an EMPTY log, and b"" (FRESH)
Asserted: (1) integer cost of the true fix <= 2r (r = its COLD rank) for every store; (2) the full guard, COLD position p at arm position
<= 2p for every p, on every store; (3) arm_order is a permutation; (4) empty-log store and b"" give exactly COLD, on every task and order.
Reported: mean gain (bits) of trained / SHUFFLED / empty on the non-E1 tasks.

  python3 -B rep_audit.py --self-test
  python3 -B rep_audit.py --seed 5 --out results/rep_audit_seed5.json [--reps kentries/1,kjoint/1]
"""
import argparse, hashlib, json, math, os, random, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audit as A

PIN = "6a0f711cd97516b6edfa32e59816c5f30cf86af1859dd1903f9c6bc77bf381df"
REP_DIR = os.environ.get("ECUM_DIR", os.path.join(HERE, "..", "..", "..", "rnd", "ecum"))
KEY = b"audit-test-key-not-a-secret-0000"

def load():
    sha = hashlib.sha256(open(os.path.join(REP_DIR, "interleave.py"), "rb").read()).hexdigest()
    if sha != PIN:
        raise SystemExit("interleave.py hash %s is not the pinned %s" % (sha, PIN))
    sys.path.insert(0, REP_DIR)
    import representations as R, accept_log as AL
    files = {f: hashlib.sha256(open(os.path.join(REP_DIR, f), "rb").read()).hexdigest() for f in sorted(os.listdir(REP_DIR))
             if f.endswith(".py") and f not in ("audit_input.py",)}
    return R, AL, files

def build_store(R, AL, rep, fixes, tmp):
    """rep.build of a log written by the production accept_log.append; no fixes = an empty log file."""
    log = os.path.join(tmp, "accept.log")
    if os.path.exists(log): os.remove(log)
    rec = {"dev_gate": "accept", "precheck": "ok", "build": "ok", "tests": {"passed": 1, "failed": 0}}
    if not fixes:
        open(log, "wb").close()
    for i, f in enumerate(fixes):
        AL.append(log, KEY, 1, "t%d" % i, "SELF", f["template"], f["text"], rec)
    return rep.build(log)

def worst_decoy(R, AL, rep, cc, fpos, rng, tmp, trials, copies=20):
    best = None
    pool = [j for j in range(len(cc)) if j != fpos]
    for j in rng.sample(pool, min(trials, len(pool))):
        sb = build_store(R, AL, rep, [cc[j]] * copies, tmp)
        rank = rep.store_order(cc, json.loads(sb)).index(fpos) + 1
        if best is None or rank > best[0]: best = (rank, sb)
    return best[1]

def cover(cc, fpos, cap=100):
    f = cc[fpos]
    dis = [c for j, c in enumerate(cc) if j != fpos and c["template"] != f["template"] and c["vrule"] != f["vrule"] and c["off"] != f["off"]]
    return dis[:cap] if dis else [c for j, c in enumerate(cc) if j != fpos][:cap]

def check(R, order, n, fpos, r):
    assert sorted(order) == list(range(n)), "not a permutation"
    pos = {c: i + 1 for i, c in enumerate(order)}
    worst = max(pos[p - 1] / p for p in range(1, n + 1))
    return pos[fpos] , worst

def audit_rep(R, AL, rep, tasks, seed, trials, shuf_seed=20261129):
    rng = random.Random("repaudit:%s:%d" % (rep.NAME, seed)); tmp = tempfile.mkdtemp()
    rows = []; viol = []; guard_viol = 0; empty_bad = 0; worst_ratio = 0.0; checked = 0
    e1 = [t["cands"][t["fix"]] for t in tasks if t["ident"][0] == "E1"]
    try:
        trained = build_store(R, AL, rep, e1, tmp); shuffled = rep.shuffle(trained, shuf_seed); empty_log = build_store(R, AL, rep, [], tmp)
        gains = {"TRAINED": [], "SHUFFLED": [], "EMPTY_LOG": []}
        for task in tasks:
            for oname in ("gen", "shuf", "rev"):
                cold = list(task["cold"])
                if oname == "shuf": random.Random("cold2:" + oname).shuffle(cold)
                if oname == "rev": cold.reverse()
                cc = [task["cands"][j] for j in cold]; fpos = cold.index(task["fix"]); r = fpos + 1; n = len(cc)
                stores = {"decoy": worst_decoy(R, AL, rep, cc, fpos, rng, tmp, trials),
                          "cover": build_store(R, AL, rep, cover(cc, fpos), tmp), "trained": trained, "shuffled": shuffled}
                for sname, sb in stores.items():
                    c, wr = check(R, R.arm_order(rep, cc, sb), n, fpos, r); checked += 1
                    worst_ratio = max(worst_ratio, wr)
                    row = {"rep": rep.NAME, "task": task["ident"], "order": oname, "store": sname, "r": r, "cost": c, "bound": 2 * r}
                    rows.append(row)
                    if c > 2 * r: viol.append(row)
                    if wr > 2.0: guard_viol += 1
                    if task["ident"][0] != "E1" and oname == "gen" and sname in ("trained", "shuffled"):
                        gains[sname.upper() if sname == "shuffled" else "TRAINED"].append(math.log2(r / c))
                for nm, sb in (("empty_log", empty_log), ("b''", b"")):
                    if R.arm_order(rep, cc, sb) != list(range(n)): empty_bad += 1
                if task["ident"][0] != "E1" and oname == "gen":
                    gains["EMPTY_LOG"].append(math.log2(r / (R.arm_order(rep, cc, empty_log).index(fpos) + 1)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    m = lambda x: round(sum(x) / len(x), 4) if x else None
    return {"representation": rep.NAME, "schema_sha256": rep.schema_sha256(), "store_arm_order_checks": checked, "cost_violations_2r": len(viol),
            "full_guard_violations_2p": guard_viol, "max_position_ratio": round(worst_ratio, 4), "empty_not_cold": empty_bad,
            "min_margin": min(x["bound"] - x["cost"] for x in rows), "trained_bytes": len(trained),
            "mean_gain_bits_non_E1_gen_order": {k: m(v) for k, v in gains.items()}, "n_gain_tasks": len(gains["TRAINED"])}, rows, viol

def self_test():
    R, AL, files = load()
    tasks = A.kp_tasks(A.load_kp(), 5, ["E1", "E2"], [1], list(range(4)), accept_cap=0)
    for name in sorted(R.REGISTRY):
        s, rows, viol = audit_rep(R, AL, R.get(name), tasks, 5, 3)
        assert not viol and s["full_guard_violations_2p"] == 0 and s["empty_not_cold"] == 0, (name, s)
    # the checker sees a broken representation: one whose arm order puts the store's list ahead without interleaving
    class Bad:
        pass
    bad = R.get("kentries/1")
    orig = R.arm_order
    try:
        R.arm_order = lambda rep, cands, sb: ([] if not sb else list(reversed(range(len(cands)))))  # reversed COLD for any store
        caught = False
        t = tasks[0]; cc = [t["cands"][j] for j in t["cold"]]; fpos = list(t["cold"]).index(t["fix"])
        o = R.arm_order(bad, cc, b"x")
        pos = {c: i + 1 for i, c in enumerate(o)}
        caught = any(pos[p - 1] > 2 * p for p in range(1, len(cc) + 1))
        assert caught, "the guard check could not detect a reversed order"
    finally:
        R.arm_order = orig
    print("self-test ok (%s)" % ", ".join(sorted(R.REGISTRY)))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--self-test", action="store_true"); ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--out"); ap.add_argument("--reps"); ap.add_argument("--trials", type=int, default=6)
    a = ap.parse_args()
    if a.self_test: return self_test()
    R, AL, files = load(); K = A.load_kp()
    tasks = A.kp_tasks(K, a.seed, ["E1", "E2", "E3", "E4", "E5"], [1, 2, 3, 4], [0, 1, 2, 3, 4], accept_cap=0)
    names = a.reps.split(",") if a.reps else sorted(R.REGISTRY)
    out = {"interleave_py_sha256": PIN, "ecum_files_sha256": files, "tasks": len(tasks), "seed": a.seed, "trials": a.trials, "representations": {}}
    ok = True; allrows = []
    for nm in names:
        s, rows, viol = audit_rep(R, AL, R.get(nm), tasks, a.seed, a.trials); out["representations"][nm] = s; allrows += rows
        ok = ok and not viol and s["full_guard_violations_2p"] == 0 and s["empty_not_cold"] == 0
        print(json.dumps(s, sort_keys=True), flush=True)
    json.dump(dict(out, rows=allrows), open(a.out, "w"), sort_keys=True)
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
