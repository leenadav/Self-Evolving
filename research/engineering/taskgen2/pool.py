"""Pool writer for a PUBLIC dev draw (the key holder runs the sealed draw with their own seed and V; the code path is the same). Layout as in the public interface:
<out>/pool/<task_id>/{engine.py, oracle.py, probes_train.jsonl, probes_holdout.jsonl, task.json} and <out>/keyholder/<task_id>/claims.json (declared primitive, cycle, role) beside, never inside, a task dir."""
import hashlib, json, os, random


def _dump(obj, path, **kw):
    with open(path, "w") as f:
        json.dump(obj, f, **kw)


def _text(path, text):
    with open(path, "w") as f:
        f.write(text)

import chain as C
import engine_model as EM
import plant as P
import probes as PR
import spec as S
import vocab as V


def build(spec, vocab_entries, plan_seed=None):
    """Returns the list of task records (in memory): plan, then each task made from its seed. No file is written."""
    pids = [e["pid"] for e in vocab_entries]
    plan = C.plan_a(pids, spec["plan_seed"], spec["hubs"], spec["decoys"], spec["K"], spec["tasks_per_cycle"])
    C.check(plan, spec["tasks_per_cycle"])
    tasks = []
    for c, cyc in enumerate(plan["cycles"]):
        for j, t in enumerate(cyc):
            seed = "%s:%d:%d" % (spec["plan_seed"], c + 1, j)
            task = P.make_task(seed, vocab_entries, t)
            eng, ora = EM.compile_src(task["engine_src"]), EM.compile_src(task["oracle_src"])
            rng = random.Random("taskgen2:probes:" + seed)
            parts = {"train": PR.make_part(task, rng, 180, eng, ora), "holdout": PR.make_part(task, rng, 180, eng, ora)}
            role = "hub" if t[0] in plan["hubs"] else "decoy"
            tid = "t" + hashlib.sha256(("taskgen2:id:" + seed).encode()).hexdigest()[:12]
            tasks.append({"id": tid, "cycle": c + 1, "role": role, "pids": t, "task": task, "parts": parts})
    return plan, tasks


def write(plan, tasks, out):
    for r in tasks:
        d = os.path.join(out, "pool", r["id"]); os.makedirs(d, exist_ok=True)
        _text(os.path.join(d, "engine.py"), r["task"]["engine_src"])
        _text(os.path.join(d, "oracle.py"), r["task"]["oracle_src"])
        for part, rows in r["parts"].items():
            with open(os.path.join(d, "probes_%s.jsonl" % part), "w") as f:
                for m, lab, _ in rows:
                    f.write(json.dumps({"hex": m.hex(), "label": lab}) + "\n")
        _dump({"task_id": r["id"], "chain": "c000", "stage": r["cycle"], "labels": r["task"]["labels"], "interface": "classify(msg: bytes) -> str; returns one of LABELS (incl. 'unknown')",
                   "files": ["engine.py", "oracle.py", "probes_train.jsonl", "probes_holdout.jsonl"]}, os.path.join(d, "task.json"), indent=1, sort_keys=True)
        k = os.path.join(out, "keyholder", r["id"]); os.makedirs(k, exist_ok=True)
        _dump({"declared": r["pids"], "role": r["role"], "cycle": r["cycle"], "provenance": {p: [t for _, _, t in rows] for p, rows in r["parts"].items()}}, os.path.join(k, "claims.json"), sort_keys=True)
    _dump({"hubs": plan["hubs"], "decoys": plan["decoys"], "statistic": C.statistic(plan)}, os.path.join(out, "keyholder", "plan.json"), indent=1, sort_keys=True)


def conformance(tasks):
    """The rule objects, the executed oracle source and the probe label agree on every probe of every task (train and holdout); likewise the engine rule objects and the executed engine source on all probes."""
    bad = 0
    for r in tasks:
        t = r["task"]
        eng, ora = EM.compile_src(t["engine_src"]), EM.compile_src(t["oracle_src"])
        for rows in r["parts"].values():
            for m, lab, _ in rows:
                bad += not (lab == EM.classify_rules(t["rules_oracle"], m) == ora(m))
                bad += EM.classify_rules(t["rules_engine"], m) != eng(m)
    return bad
