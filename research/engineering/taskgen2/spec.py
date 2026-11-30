"""Reads spec_params.json. plan_seed in the file is ALWAYS null: the key holder's draw seed is secret and is passed at run time, never stored in the repo.
Three modes: "frozen" (the real draw: the caller passes the key holder's seed; it must differ from the public dev seed), "dev" (the PUBLIC dev plan seed recorded in the file, `dev_plan_seed`, for public dev draws that are logged in v12_seeds_used.jsonl)
and "test" (unit tests only: a made-up seed; the returned spec says mode "test" and no pool of a test spec is ever a dev or sealed draw). Refusals are explicit exceptions (they survive `python -O`)."""
import json, os

import errors as E

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path=None, mode="frozen", seed=None):
    with open(path or os.path.join(HERE, "spec_params.json")) as f:
        p = json.load(f)
    E.require(p["spec"] == "taskgen/2" and p["plan"] == "A" and p["tasks_per_task_primitives"] == 1, "the spec file is not taskgen/2 plan A with one primitive per task", E.SpecRefusal)
    E.require(2 * p["hubs"] + p["decoys"] == p["tasks_per_cycle"], "2h + d must equal the tasks per cycle", E.SpecRefusal)
    E.require(p["plan_seed"] is None, "plan_seed must stay null in the file: the key holder's seed is secret and passed at run time", E.SpecRefusal)
    E.require(p.get("dev_plan_seed"), "the file must record the public dev plan seed", E.SpecRefusal)
    E.require(mode in ("frozen", "dev", "test"), "unknown mode %r" % (mode,), E.SpecRefusal)
    if mode == "dev":
        E.require(seed is None, "dev mode uses the recorded dev plan seed; pass none", E.SpecRefusal)
        seed = p["dev_plan_seed"]
    else:
        E.require(seed is not None, "mode %s needs a plan seed from the caller (frozen: the key holder's)" % mode, E.SpecRefusal)
        E.require(seed != p["dev_plan_seed"], "the key holder's seed must differ from the public dev seed", E.SpecRefusal)
    return dict(p, plan_seed=seed, mode=mode)
