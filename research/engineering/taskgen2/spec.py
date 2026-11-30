"""Reads spec_params.json. The generator refuses to run while plan_seed is null unless a dev seed is passed explicitly by the caller (public dev draws only)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path=None, plan_seed=None):
    with open(path or os.path.join(HERE, "spec_params.json")) as f:
        p = json.load(f)
    assert p["spec"] == "taskgen/2" and p["plan"] == "A" and p["tasks_per_task_primitives"] == 1
    assert 2 * p["hubs"] + p["decoys"] == p["tasks_per_cycle"], "2h + d must equal the tasks per cycle"
    if plan_seed is not None:
        assert p["plan_seed"] is None, "the spec fixes the plan seed; a caller may not override it"
        p = dict(p, plan_seed=plan_seed, plan_seed_source="caller (public dev draw)")
    assert p["plan_seed"] is not None, "plan_seed is null: the key holder supplies it after the spec is frozen"
    return p
