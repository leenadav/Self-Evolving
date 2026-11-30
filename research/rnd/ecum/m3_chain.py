"""E-CUM M3 pilot chains (PREREG_E_CUM §10): assemble a chain spec for the harness, the ORACLE stores and the
oracle-ceiling rows. Public M3 generator, family part D, stage 1, public seeds only. No key, sealed table or hidden
file is read. Nothing here runs an arm.

  python3 -B m3_chain.py assemble --chain A --keys 3,4,5 --seed 2026120101 --late E1 --out DIR [--n 32] [--K 4]
      [--rep kentries/1] [--irrelevant-log LOG] [--oracle]
  python3 -B m3_chain.py crosscheck --reports A/assembly_report.json B/... --out CROSS.json   (MF4 across chains)
  python3 -B m3_chain.py --self-test

**Assembly rule (hashed with this file before any arm runs).**
- Cycle j (1..K) draws from seed stream seed_j = seed * 100 + j under condition `early` (E1; E5 for the IRRELEVANT
  source chain) for j <= 2 and `late` for j > 2.
- It walks index 1, 2, ... and keeps a draw iff it is feasible and its shape key is in the declared set D, until it
  has n tasks. The key is the declared primitive, so every task of a later cycle shares it with an earlier cycle.
- MF4 disjointness: no (family, task_seed) and no shown-engine hash (sha256 of the broken engine source) occurs in two
  tasks of the chain. A repeat is skipped at assembly (the next index is taken), and the report counts the skips.
  What the chain shares on purpose is the declared key and, through it, the recipe table; recipes are not made
  disjoint, because they are the knowledge a store can carry.
- The variants of one chain (late = E1, E2, E3, E4) share cycles 1 and 2 exactly.

**What the arms see.** Each task directory holds only m3task.json = {cond, stage, index, seed, part, id_sha256}. The
reference fix, the recipe and the companion sets are never written there. The ORACLE rows file (true_fix per late
task, for oracle.py's ceilings) and the assembly report are the key-holder side and stay outside the task dirs.

**ORACLE store.** For cycle j, the true tables of cycle j's condition restricted to D (key weights renormalised, the
recipe table of each key, offset 0 with probability 0.96 and 1 with 0.04 as in oracle.py) give a seeded synthetic
accept log of ORACLE_N entries; the representation's own builder turns it into the store. So ORACLE is the true
knowledge in the store's schema, built by the same code as SELF's store."""
import argparse
import hashlib
import json
import os
import random
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import k_builder as KB  # noqa: E402
import representations as R  # noqa: E402
import solver as SV  # noqa: E402

SCHEMA = "ecum-m3-assembly/1"
ORACLE_N = 256
POFF = (("0", 0.96), ("1", 0.04))
EARLY = 2


def _gen():
    if SV.M3_DIR not in sys.path:
        sys.path.insert(0, SV.M3_DIR)
    import generate as G
    import m3_task as T
    return G, T


def sha(b):
    return hashlib.sha256(b).hexdigest()


def cond_of(j, late, early="E1"):
    return early if j <= EARLY else late


def assemble(chain, keys, seed, late, out, n=32, K=4, part="D", max_index=20000, early="E1"):
    """Writes the task dirs and returns (spec without arms, report, oracle_rows)."""
    G, T = _gen()
    keys = set(keys)
    pool = os.path.join(out, "pool")
    os.makedirs(pool, exist_ok=True)
    seen_ft, seen_eng = set(), set()
    cycles, tasks, report_cycles, rows, ids = [], {}, [], [], []
    for j in range(1, K + 1):
        cond, sj = cond_of(j, late, early), seed * 100 + j
        cyc, skipped = [], {"infeasible": 0, "off_key": 0, "repeat": 0}
        idx = 0
        while len(cyc) < n:
            idx += 1
            if idx > max_index:
                raise RuntimeError("chain %s cycle %d: only %d tasks in %d draws" % (chain, j, len(cyc), max_index))
            key, _, _ = G.draw_key_recipe(cond, 1, idx, sj)
            if key not in keys:
                skipped["off_key"] += 1
                continue
            try:
                t = G.draw(cond, 1, idx, sj, part)
            except T.Infeasible:
                skipped["infeasible"] += 1
                continue
            ft, eng = (tuple(t.family), t.seed), sha(t.srcT.encode())
            if ft in seen_ft or eng in seen_eng:
                skipped["repeat"] += 1
                continue
            seen_ft.add(ft)
            seen_eng.add(eng)
            tid = "%s_%s_c%d_i%d" % (chain, cond, j, idx)
            d = os.path.join(pool, tid)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, SV.M3_FILE), "w") as f:
                json.dump({"cond": cond, "stage": 1, "index": idx, "seed": sj, "part": part,
                           "id_sha256": SV.m3_id_sha256(t)}, f, sort_keys=True)
            tasks[tid] = {"dir": d, "family": "%s/%s/%s/%s" % tuple(t.family), "stage": j, "t_chain": chain,
                          "key": t.key}
            cyc.append(tid)
            ids.append({"task": tid, "cycle": j, "family": list(t.family), "task_seed": t.seed, "engine_sha256": eng})
            if j > EARLY:
                rows.append({"task": tid, "index": idx, "seed": sj, "condition": cond, "key": t.key,
                             "true_fix": t.true_fix(), "N": len(SV.M3Task(d).candidates())})
        cycles.append(cyc)
        report_cycles.append({"cycle": j, "condition": cond, "seed": sj, "n": len(cyc), "last_index": idx,
                              "skipped": skipped, "keys": sorted({tasks[t]["key"] for t in cyc})})
    for j, cyc in enumerate(cycles, 1):  # canary point 9b: the m3task.json of every later cycle
        later = {}
        for cyc2 in cycles[j:]:
            for t2 in cyc2:
                later["%s/%s" % (t2, SV.M3_FILE)] = sha_file(os.path.join(tasks[t2]["dir"], SV.M3_FILE))
        for t in cyc:
            tasks[t]["later_stage_files"] = later
    for t in tasks.values():
        del t["key"]
    spec = {"schema": "ecum-chain/1", "chain": "%s_%s" % (chain, late), "cap": 4096, "cycles": cycles, "tasks": tasks,
            "public_files": [SV.M3_FILE], "verify_cost": True}
    report = {"schema": SCHEMA, "chain": chain, "declared_keys": sorted(keys), "seed": seed, "early": early,
              "late": late, "n": n,
              "K": K, "part": part, "cycles": report_cycles, "mf4": mf4_counts(ids),
              "feasibility": "a draw is feasible iff generate.draw returns a task (m3_task.Infeasible otherwise): a "
                             "property of the generator and its tables, never of any arm or solver outcome",
              "tasks": ids, "assembler_sha256": sha_file(os.path.abspath(__file__))}
    return spec, report, rows


def mf4_counts(ids):
    """Measured on the assembled tasks (not assumed from the skip rule): repeats of (family, task_seed) and of the
    shown-engine hash among distinct tasks, plus the number of tasks."""
    ft = [json.dumps([i["family"], i["task_seed"]]) for i in ids]
    eng = [i["engine_sha256"] for i in ids]
    return {"tasks": len(ids), "family_task_seed_repeats": len(ft) - len(set(ft)),
            "engine_hash_repeats": len(eng) - len(set(eng)), "method": "skip at assembly; counted after"}


def cross_check(reports):
    """MF4 across chains (CF gate 2): over every task of every chain's assembly reports, no (family, task_seed) and
    no engine hash occurs in two different chains. The variants of one chain share their cycles 1 and 2 (same task
    ids), which are expected and counted once per chain; that is the only exclusion."""
    by_chain = {}
    for r in reports:
        for i in r["tasks"]:
            by_chain.setdefault(r["chain"], {})[i["task"]] = i
    owner_ft, owner_eng, clash = {}, {}, []
    for ch in sorted(by_chain):
        for tid, i in sorted(by_chain[ch].items()):
            for owner, k in ((owner_ft, json.dumps([i["family"], i["task_seed"]])), (owner_eng, i["engine_sha256"])):
                if k in owner and owner[k][0] != ch:
                    clash.append({"key": k, "chains": [owner[k][0], ch], "tasks": [owner[k][1], tid]})
                owner.setdefault(k, (ch, tid))
    return {"schema": "ecum-m3-crosschain/1", "chains": sorted(by_chain),
            "tasks_per_chain": {c: len(v) for c, v in sorted(by_chain.items())},
            "cross_chain_repeats": len(clash), "clashes": clash,
            "within_chain_repeats": {c: mf4_counts(list(v.values())) for c, v in sorted(by_chain.items())}}


def sha_file(p):
    with open(p, "rb") as f:
        return sha(f.read())


def oracle_log(path, keys, cond, seed, n=ORACLE_N):
    """A synthetic ORACLE accept log drawn from the true tables of `cond` restricted to `keys`."""
    G, _ = _gen()
    tables, kw = G.condition_tables(cond)
    ks = sorted(k for k in keys if k in kw)
    rng = random.Random("ecum-oracle:%s:%s:%s" % (cond, ",".join(map(str, ks)), seed))
    rows = []
    for i in range(n):
        k = rng.choices(ks, [kw[k] for k in ks])[0]
        recs = sorted(tables[k])
        kind, vrule = rng.choices(recs, [tables[k][r] for r in recs])[0]
        off = rng.choices([o for o, _ in POFF], [p for _, p in POFF])[0]
        rows.append((1, "ORACLE", "s%d.%s" % (k, kind), "k%d.oracle %s %s %s" % (k, kind, vrule, off)))
    KB._write_log(path, b"oracle-log-is-public-no-secret", rows)
    return path


def oracle_stores(rep_name, keys, late, seed, K, out, early="E1"):
    """{cycle: store path} for the ORACLE arm, built by the representation's own builder."""
    rep = R.get(rep_name)
    paths = {}
    os.makedirs(out, exist_ok=True)
    for j in range(1, K + 1):
        cond = cond_of(j, late, early)
        lg = oracle_log(os.path.join(out, "oracle_%s_c%d.log" % (cond, j)), keys, cond, seed)
        p = os.path.join(out, "oracle_%s_%s_c%d.store" % (rep_name.replace("/", "_"), cond, j))
        with open(p, "wb") as f:
            f.write(rep.build(lg))
        paths[str(j)] = p
        paths["log:%d" % j] = lg
    return paths


def write(out, spec, report, rows, rep=None, irrelevant_log=None, oracle=False, arms=None):
    keys, seed, K, late = report["declared_keys"], report["seed"], report["K"], report["late"]
    ps = oracle_stores(rep or "kentries/1", keys, late, seed, K, os.path.join(out, "oracle"), report["early"]) \
        if oracle else None
    spec = dict(spec, representation=rep or "kentries/1", shuffle_seed="m3-shuffle-%d" % seed,
                harmstop_seed="m3-harmstop-%d" % seed, irrelevant_log=irrelevant_log,
                oracle_stores={k: v for k, v in ps.items() if not k.startswith("log:")} if ps else None,
                oracle_logs={k[4:]: v for k, v in ps.items() if k.startswith("log:")} if ps else None,
                oracle_n=ORACLE_N, oracle_seed=seed)
    spec["arms"] = arms or (["FRESH", "SELF", "SHUFFLED"] + (["IRRELEVANT"] if irrelevant_log else [])
                            + (["ORACLE"] if oracle else []))
    for name, obj in (("spec.json", spec), ("assembly_report.json", report),
                      ("oracle_rows.json", {"schema": "ecum-m3-oracle-rows/1", "rows": rows})):
        with open(os.path.join(out, name), "w") as f:
            json.dump(obj, f, indent=1, sort_keys=True)
    return spec


def self_test():
    d = tempfile.mkdtemp()
    try:
        spec, rep, rows = assemble("T", (2, 3), 77, "E3", os.path.join(d, "a"), n=2, K=3)
        assert [len(c) for c in spec["cycles"]] == [2, 2, 2] and len(rows) == 2
        assert all(r["condition"] == "E3" for r in rows) and rep["cycles"][0]["condition"] == "E1"
        spec2, rep2, _ = assemble("T", (2, 3), 77, "E1", os.path.join(d, "b"), n=2, K=3)
        assert spec["cycles"][:2] == spec2["cycles"][:2] and spec["cycles"][2] != spec2["cycles"][2]  # shared early cycles
        for t, v in spec["tasks"].items():
            files = os.listdir(v["dir"])
            assert files == [SV.M3_FILE], files  # the arm sees m3task.json only
            m = json.load(open(os.path.join(v["dir"], SV.M3_FILE)))
            assert set(m) == {"cond", "stage", "index", "seed", "part", "id_sha256"}
        lg = oracle_log(os.path.join(d, "o.log"), (2, 3), "E1", 77, n=40)
        es = KB.verify(lg)
        assert len(es) == 40 and all(e["arm"] == "ORACLE" for e in es)
        assert {e["template"][1:].split(".")[0] for e in es} <= {"2", "3"}
        for rn in sorted(R.REGISTRY):
            ps = oracle_stores(rn, (2, 3), "E3", 77, 3, os.path.join(d, "o_" + rn.replace("/", "_")))
            assert R.get(rn).n_entries(open(ps["1"], "rb").read()) == ORACLE_N
        # one tiny chain through the harness: the M3 task mode, A0, ORACLE and the validity field
        import harness as H
        sp, rp, rw = assemble("H", (2,), 78, "E1", os.path.join(d, "h"), n=1, K=2)
        spec = write(os.path.join(d, "h"), sp, rp, rw, "kentries/1", None, True, ["FRESH", "SELF", "A0", "ORACLE"])
        seal = H.run(spec, os.urandom(32), os.path.join(d, "h", "run"))
        rws = [json.loads(x) for x in open(os.path.join(d, "h", "run", "rows.jsonl"))]
        assert seal["n_rows"] == 8 and all("validity" in r for r in rws)
        cost = {(r["arm"], r["task"]): r["cost"] for r in rws}
        assert all(cost[("A0", t)] == cost[("FRESH", t)] for t in spec["tasks"])  # A0 = the empty-store solver
        # A0 and FRESH rows are identical apart from the arm name and the compute accounting (CPU seconds vary)
        strip = lambda r: {k: v for k, v in r.items() if k not in H.ACCT_FIELDS and k != "arm"}  # noqa: E731
        by = {(r["arm"], r["cycle"], r["task"]): strip(r) for r in rws}
        assert all(by[("A0", c, t)] == by[("FRESH", c, t)] for (a, c, t) in by if a == "A0")
        assert all(r["arm_cpu_s"] > 0.0 for r in rws)  # the compute accounting is recorded on M3 rows too
        assert all(r["validity"] in (True, False) for r in rws if not r["censored"])
        assert all(r["access_trace"] and set(r["access_trace"]) <= set(SV.M3_ALLOWED) for r in rws)  # CF gate 1
        assert all(r["received_store_sha256"] == sha(b"") for r in rws if r["arm"] == "A0")
        doc = json.load(open(os.path.join(d, "h", "run", "AUDIT_INPUT.json")))
        assert len(doc["oracle"]) == 2 and all(o["built_store_sha256"] == o["received_store_sha256"]
                                               for o in doc["oracle"])  # CF gate 3
        assert rp["mf4"]["family_task_seed_repeats"] == 0 and rp["mf4"]["tasks"] == 2
        # the trace refuses a read outside space/check_detail, and records what it allowed
        import m3_trace as MT
        tt = MT.TracedTask(_gen()[0].draw("E1", 1, 4, 20261201, "D"))
        tt.space()
        for bad in ("true_fix", "submit", "recipe", "key"):
            try:
                getattr(tt, bad)
                raise AssertionError("the trace let the arm read %s" % bad)
            except MT.Refused:
                pass
        assert MT.ACCESSED == {"space": 1} and MT.REFUSED == ["true_fix", "submit", "recipe", "key"]
        bad = os.path.join(d, "bad_trace.json")
        json.dump({"accessed": {"space": 1}, "refused": ["true_fix"]}, open(bad, "w"))
        assert MT.check(bad)[0] is False and MT.check(os.path.join(d, "none.json"))[0] is False
        # cross-chain MF4: two chains, then the same report twice under two names (a forced clash)
        _, rb, _ = assemble("U", (3,), 79, "E1", os.path.join(d, "u"), n=1, K=2)
        cc = cross_check([rp, rb, rep, rep2])
        assert cc["cross_chain_repeats"] == 0 and sorted(cc["chains"]) == ["H", "T", "U"], cc
        assert cross_check([rp, dict(rp, chain="H2")])["cross_chain_repeats"] == 4
        print("m3_chain self-test: ok")
    finally:
        for dp, dns, _ in os.walk(d):  # the harness leaves read-only store and audit dirs
            for x in dns:
                os.chmod(os.path.join(dp, x), 0o755)
        shutil.rmtree(d, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--chain")
    ap.add_argument("--keys")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--late", default="E1")
    ap.add_argument("--early", default="E1", help="cycles 1 and 2 (E5 for the IRRELEVANT source chain)")
    ap.add_argument("--out")
    ap.add_argument("--n", type=int, default=32)
    ap.add_argument("--K", type=int, default=4)
    ap.add_argument("--rep")
    ap.add_argument("--irrelevant-log")
    ap.add_argument("--oracle", action="store_true")
    ap.add_argument("--arms")
    ap.add_argument("--reports", nargs="*", help="crosscheck: the chains' assembly_report.json files")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if a.cmd == "crosscheck":
        reps = [json.load(open(p)) for p in a.reports]
        cc = cross_check(reps)
        with open(a.out, "w") as f:
            json.dump(cc, f, indent=1, sort_keys=True)
        print(json.dumps({"cross_chain_repeats": cc["cross_chain_repeats"], "sha256": sha_file(a.out)}))
        return 0 if cc["cross_chain_repeats"] == 0 else 1
    keys = [int(x) for x in a.keys.split(",")]
    spec, report, rows = assemble(a.chain, keys, a.seed, a.late, a.out, a.n, a.K, early=a.early)
    write(a.out, spec, report, rows, a.rep, a.irrelevant_log, a.oracle, a.arms.split(",") if a.arms else None)
    print(json.dumps({"spec_sha256": sha_file(os.path.join(a.out, "spec.json")),
                      "report_sha256": sha_file(os.path.join(a.out, "assembly_report.json")),
                      "cycles": [c["n"] for c in report["cycles"]]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
