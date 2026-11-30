#!/usr/bin/env python3
"""Greedy two-edit closure of the T space (math lane, M12). Prereg: PREREG_TWO_EDIT.md.

Python 3.9, standard library only, LLM off, no network. Reads only the PUBLIC demo pool's engine.py,
probes_train.jsonl, probes_holdout.jsonl and task.json (stage only), through research/rnd/t_space (T grammar rev 1).
Never reads oracle.py, claims.json, INDEX.json or any sealed pool.

  python3 -B two_edit.py run --pool /mnt/project-files/t_public/demo_pool --out results/two_edit.json [--beam 5]
  python3 -B two_edit.py --self-test

Per task:
  step 1: enumerate the single-edit space (grammar rev 1). A FULL fix agrees with every training probe. A CLEAN
          PARTIAL lowers the number of training disagreements and changes no training probe that T already gets right.
  step 2 (only when step 1 has no full fix): for each of the best B clean partials (fewest disagreements left, ties
          by space order), rebuild the space on the edited engine and look for a full fix of it.
Holdout probes are used only to score a fix, never to choose one.
"""
import argparse
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "t_space"))
import t_adapter as TA  # noqa: E402
import t_space as TS  # noqa: E402

PUBLIC_FILES = ("engine.py", "probes_train.jsonl", "probes_holdout.jsonl")


def candidates(d):
    t = TA.task(d)
    tab = TA.table(d)
    sp = TS.build(TA.sites(d), tab["admissible"], tab["vrule_order"], TA.offsets(), tab["initial_weights"])
    for tp in sp["templates"]:
        kind = tp["text"].split()[1]
        for s in tp["slots"]["site"]:
            for r in tp["slots"]["vrule"]:
                for o in tp["slots"]["off"]:
                    yield t, "%s %s %s %s" % (s["v"], kind, r["v"], o)


def scan(d):
    """(full fixes in space order, clean partials as (left, order, text, src), checks, base disagreements)."""
    full, partial, seen, checks = [], [], set(), 0
    t = TA.task(d)
    fn0 = TA._classify(t.src)
    right0 = [fn0(m) == lab for m, lab in t.probes]
    base = sum(not x for x in right0)
    for order, (t, text) in enumerate(candidates(d)):
        src = t.materialise(text)
        if src is None or src in seen:
            continue
        seen.add(src)
        checks += 1
        try:
            fn = TA._classify(src)
            wrong = [fn(m) != lab for m, lab in t.probes]
        except Exception:
            continue
        left = sum(wrong)
        if left == 0:
            full.append((text, src))
        elif left < base and not any(w and r for w, r in zip(wrong, right0)):
            partial.append((left, order, text, src))
    partial.sort()
    return full, partial, checks, base


def holdout_ok(d, src):
    fn = TA._classify(src)
    return all(fn(m) == lab for m, lab in TA.read_probes(d, "probes_holdout.jsonl"))


def edited_dir(d, src, tmp):
    e = tempfile.mkdtemp(dir=tmp)
    for f in PUBLIC_FILES:
        shutil.copy(os.path.join(d, f), os.path.join(e, f))
    with open(os.path.join(e, "engine.py"), "w") as f:
        f.write(src)
    return e


def run_task(d, beam, tmp):
    full, partial, checks, base = scan(d)
    r = {"base_disagreements": base, "checks_step1": checks, "n_full_1": len(full), "n_clean_partial": len(partial)}
    if full:
        r.update(single_train=True, single_all=holdout_ok(d, full[0][1]), fix=[full[0][0]])
        r["single_any_all"] = any(holdout_ok(d, s) for _, s in full)
        return r
    r.update(single_train=False, single_all=False, single_any_all=False)
    for bi, (left, _, text, src) in enumerate(partial[:beam]):
        e = edited_dir(d, src, tmp)
        try:
            full2, _, c2, _ = scan(e)
        except Exception:
            full2, c2 = [], 0
        r["checks_step2"] = r.get("checks_step2", 0) + c2
        if full2:
            r.update(two_train=True, two_all=holdout_ok(d, full2[0][1]), two_rank=bi + 1,
                     fix=[text, full2[0][0]], two_any_all=any(holdout_ok(d, s) for _, s in full2))
            if bi == 0:
                r["greedy_train"], r["greedy_all"] = True, r["two_all"]
            return r
        if bi == 0:
            r["greedy_train"], r["greedy_all"] = False, False
    r.setdefault("greedy_train", False)
    r.setdefault("greedy_all", False)
    r.update(two_train=False, two_all=False)
    return r


def summarise(rows):
    n = len(rows)
    s = {"tasks": n}
    for k in ("single_train", "single_all", "greedy_train", "greedy_all", "two_train", "two_all"):
        s[k] = sum(bool(r.get(k)) for r in rows.values())
    s["covered_all_single"] = s["single_all"]
    s["covered_all_greedy"] = s["single_all"] + s["greedy_all"]
    s["covered_all_beam"] = s["single_all"] + s["two_all"]
    s["partial_not_full"] = sum(1 for r in rows.values() if not r["single_train"] and r["n_clean_partial"] > 0)
    tr2 = [r for r in rows.values() if r.get("two_train")]
    s["two_holdout_pass_rate"] = (sum(r["two_all"] for r in tr2) / len(tr2)) if tr2 else None
    s["checks_step1_total"] = sum(r["checks_step1"] for r in rows.values())
    s["checks_step2_total"] = sum(r.get("checks_step2", 0) for r in rows.values())
    return s


def self_test():
    s = summarise({"a": {"single_train": True, "single_all": True, "n_clean_partial": 0, "checks_step1": 3},
                   "b": {"single_train": False, "single_all": False, "n_clean_partial": 2, "checks_step1": 4,
                         "greedy_train": True, "greedy_all": True, "two_train": True, "two_all": True, "checks_step2": 5}})
    assert s["covered_all_greedy"] == 2 and s["partial_not_full"] == 1 and s["checks_step2_total"] == 5, s
    print("two_edit self-test: ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--out")
    ap.add_argument("--beam", type=int, default=5)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    rows = {}
    tmp = tempfile.mkdtemp(prefix="two_edit_")
    try:
        for tid in sorted(os.listdir(a.pool)):
            d = os.path.join(a.pool, tid)
            if not os.path.isfile(os.path.join(d, "engine.py")):
                continue
            with open(os.path.join(d, "task.json")) as f:
                stage = json.load(f).get("stage")
            r = run_task(d, a.beam, tmp)
            r["stage"] = stage
            rows[tid] = r
            print(tid, json.dumps(r), flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out = {"beam": a.beam, "summary": summarise(rows), "tasks": rows}
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print(json.dumps(out["summary"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
