"""Pool writer for a PUBLIC dev draw (the key holder runs the sealed draw with their own seed and V; the code path is the same). Layout as in the public interface:
<out>/pool/<task_id>/{engine.py, oracle.py, probes_train.jsonl, probes_holdout.jsonl, task.json} and <out>/keyholder/<task_id>/claims.json (declared primitive, cycle, role) beside, never inside, a task dir."""
import difflib, hashlib, json, os, random


def _dump(obj, path, **kw):
    with open(path, "w") as f:
        json.dump(obj, f, **kw)


def _text(path, text):
    with open(path, "w") as f:
        f.write(text)

import chain as C
import errors as E
import engine_model as EM
import plant as P
import probes as PR
import spec as S
import vocab as V


def _quick_ids(task):
    """eng, gap and site ids as the key holder's mf4_ids.py computes them (the hidden-set id needs the probes and is collision-free in practice); used only to redraw a colliding task."""
    h = lambda b: hashlib.sha256(b).hexdigest()
    diff = "".join(l for l in difflib.unified_diff(task["engine_src"].splitlines(True), task["oracle_src"].splitlines(True), n=0) if l[:1] in "+-" and not l.startswith(("---", "+++")))
    out = {"eng:" + h(task["engine_src"].encode()), "gap:" + h(diff.encode())}
    out |= {"site:" + h(("%s|%s|%s" % (x["label"], "site:" + x["fix_sha"], x["edit"])).encode()) for x in task["site_ids"]}
    return out


def draw_one(spec, vocab_entries, pids, seed, taken):
    """One task and its probe parts from a task seed: the per-task body of build(), used unchanged by build() and by the B-V11T draw (one task per seed). `taken` (a set of MF4 ids) is updated."""
    for attempt in range(50):   # tasks sharing a primitive share nothing else: redraw (fresh task seed) when any MF4 id is already taken
        task = P.make_task(seed if attempt == 0 else "%s:re%d" % (seed, attempt), vocab_entries, pids, pad_rules=spec.get("pad_rules", False))
        q = _quick_ids(task)
        if not (q & taken):
            taken |= q
            redraws = attempt
            break
    else:
        raise E.RedrawExceeded("could not draw a task with fresh MF4 ids in 50 redraws")
    eng, ora = EM.compile_src(task["engine_src"]), EM.compile_src(task["oracle_src"])
    rng = random.Random("taskgen2:probes:" + seed)
    parts, extras = {}, {}
    for part in ("train", "holdout"):
        parts[part] = PR.make_part(task, rng, spec.get("n_probes", 180), eng, ora, indep_share=spec["indep_share"], part_seed="%s:%s" % (seed, part),
                                 site_full=spec.get("n_site_full", 0), site_miss=spec.get("n_site_miss", 0))
        extras[part] = PR.make_part.last_extra
    return task, redraws, parts, extras


def build(spec, vocab_entries, salt="0"):
    """Returns the list of task records (in memory): plan, then each task made from its seed. No file is written."""
    pids = [e["pid"] for e in vocab_entries]
    plan = C.plan_a(pids, spec["plan_seed"], spec["hubs"], spec["decoys"], spec["K"], spec["tasks_per_cycle"])
    C.check(plan, spec["tasks_per_cycle"])
    tasks, taken = [], set()
    for c, cyc in enumerate(plan["cycles"]):
        for j, t in enumerate(cyc):
            seed = "%s:%d:%d" % (spec["plan_seed"], c + 1, j) if salt == "0" else "%s:%d:%d:salt%s" % (spec["plan_seed"], c + 1, j, salt)   # same declared sets, fresh task seeds
            task, redraws, parts, extras = draw_one(spec, vocab_entries, t, seed, taken)
            role = "hub" if t[0] in plan["hubs"] else "decoy"
            tid = "t" + hashlib.sha256(("taskgen2:id:" + seed).encode()).hexdigest()[:12]
            tasks.append({"id": tid, "cycle": c + 1, "role": role, "pids": t, "task": task, "parts": parts, "extras": extras, "redraws": redraws})
    return plan, tasks


def write_task(r, out):
    """Write one task record: <out>/pool/<id>/ (what the arms see) and <out>/keyholder/<id>/claims.json beside, never inside."""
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
    _dump({"planted_sites": [{"rule": x["label"], "tag": "site:" + x["fix_sha"], "edit": x["edit"]} for x in r["task"]["site_ids"]], "declared": r["pids"], "role": r["role"], "cycle": r["cycle"], "provenance": {p: [t for _, _, t in rows] for p, rows in r["parts"].items()}}, os.path.join(k, "claims.json"), sort_keys=True)


def write(plan, tasks, out):
    for r in tasks:
        write_task(r, out)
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
