#!/usr/bin/env python3
"""M3 synthetic task generator: draw a task for a condition and write its bundle.
  python3 generate.py --condition E1 --stage 1 --index 17 --seed 5 --out DIR [--part D] [--with-labels] [--with-spec]
Library: draw(condition, stage, index, seed, part) -> Task; write_bundle(task, out_dir, ...) -> info.
Development use only (public seeds, family part D by default, development tables). The sealed run uses the falsifier's tables and HMAC seeds."""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m3_common import (rng_for, admissible, all_families, family_part, family_compatible, dev_tables, NON_PLANTABLE, plantable, r_def, PI, SOURCE_KEYS, NEW_KEYS, SPEC_VERSION, sha256_hex, SET_KEYS)
import m3_task as T
from m3_bundle import Task, QUERY_BUDGET, N_COMPANION_POS, N_COMPANION_NEG

SRC_TABLES = dev_tables(1)
D0_E4 = 0.6   # E4 broad-lift setting (Theorist ruling): the cold-favoured recipe carries 0.6 of the mass; the sealed E4 tables use the same d0
CONDITIONS = ("E1", "E2", "E3", "E4", "E5")


import functools


@functools.lru_cache(maxsize=None)
def condition_tables(cond):
    """Tables per condition with the non-plantable (key, recipe) pairs dropped and each key's row renormalised (Theorist ruling 5)."""
    tables, kw = _raw_condition_tables(cond)
    out = {}
    for k, P in tables.items():
        q = {r: x for r, x in P.items() if (k, r) not in NON_PLANTABLE}
        z = sum(q.values())
        out[k] = {r: x / z for r, x in q.items()}
    return out, kw


def _raw_condition_tables(cond):
    """Tables per condition (spec 6.2), development versions. Returns (table per key, key weights)."""
    keys8 = list(SOURCE_KEYS)
    if cond == "E1":
        return dict(SRC_TABLES), dict(zip(keys8, PI))
    if cond == "E2":
        fresh = dev_tables(2)
        return {k: (SRC_TABLES[k] if k <= 4 else fresh[k]) for k in keys8}, dict(zip(keys8, PI))
    if cond == "E3":
        fresh = dev_tables(3)
        return {k: fresh[k] for k in keys8}, dict(zip(keys8, PI))
    if cond == "E4":
        # key swap with the broad-lift setting (Theorist): d0 = D0_E4 on the cold-favoured recipe r_def(k) and the rest on the swapped source modes
        out = {}
        for k in keys8:
            src = ((k - 1 + 3) % 8) + 1                      # fixed derangement: shift by 3
            rd = r_def(k)
            adm = set(plantable(k)) - {rd}
            p = {r: x for r, x in SRC_TABLES[src].items() if r in adm}
            s = sum(p.values())
            if s <= 0:
                p = {r: 1.0 / len(adm) for r in adm}; s = 1.0
            q = {r: (1 - D0_E4) * x / s for r, x in p.items()}
            q[rd] = D0_E4
            out[k] = q
        return out, dict(zip(keys8, PI))
    if cond == "E5":
        fresh = dev_tables(4)
        return {k: fresh[k] for k in NEW_KEYS}, {k: 0.25 for k in NEW_KEYS}
    raise ValueError(cond)


def draw_key_recipe(cond, stage, index, seed):
    """The (key, recipe) of a draw, from the condition's tables and key weights. No task is built here."""
    tables, kw = condition_tables(cond)
    rng = rng_for("draw", cond, stage, index, seed)
    key = rng.choices(list(kw), list(kw.values()))[0]
    P = tables[key]
    recs = list(P)
    recipe = rng.choices(recs, [P[r] for r in recs])[0]
    return key, recipe, rng


def unbound_keys():
    """Construct keys that work in every dispatch style (keys 1, 2 and 6 are bound to styles by family_compatible)."""
    return [k for k in SOURCE_KEYS + NEW_KEYS if all(family_compatible(f, k) for f in all_families())]


def draw_key_recipe_decorrelated(cond, stage, index, seed):
    """Like draw_key_recipe, but the key is drawn only among the keys that are feasible in every dispatch style, with the condition's key weights renormalised on them. The cells
    that the family constraint makes infeasible (keys 1, 2, 6 outside their styles) are dropped, so the key is independent of the dispatch style (V5 of the discovery variant)."""
    tables, kw = condition_tables(cond)
    ok = set(unbound_keys())
    kw2 = {k: w for k, w in kw.items() if k in ok}
    rng = rng_for("draw-dec", cond, stage, index, seed)
    key = rng.choices(list(kw2), list(kw2.values()))[0]
    P = tables[key]
    recs = list(P)
    return key, rng.choices(recs, [P[r] for r in recs])[0], rng


def draw(cond, stage, index, seed, part="D", tries_per_recipe=40, size_max=None, relabel_share=0.0, decorrelate_dispatch=False, kind_share_beta=None):
    """A task for the condition. If the drawn (key, recipe) is infeasible for a family and seed, only family and seed are redrawn, never the recipe,
    so the realised (key, recipe) distribution equals the table (V7)."""
    key, recipe, rng = (draw_key_recipe_decorrelated if decorrelate_dispatch else draw_key_recipe)(cond, stage, index, seed)
    if part == "H":
        import m3_common
        m3_common.require_h_allowed()
        if m3_common._SALT is not None:  # the H family choice and task seeds come from the salt; key and recipe stay the public draw
            rng = rng_for("draw-H", m3_common._SALT, cond, stage, index, seed)
    # relabel mode (discovery variant): with probability relabel_share the engine has a default class, so the knocked-out capability is answered with a wrong identified label
    # instead of None. The flag comes from its own seeded stream; share 0 leaves every engine, and every default bundle hash, as before.
    relabel = relabel_share > 0.0 and rng_for("relabel-flag", cond, stage, index, seed).random() < relabel_share
    fams = [f for f in all_families() if family_part(f) == part and family_compatible(f, key) and (size_max is None or f[3] <= size_max)]
    refusals, refused_profiles = 0, []   # independent kind-share mode: tasks refused because the smallest kind share is below beta (counted, profile kept, never capped)
    for attempt in range(tries_per_recipe):
        fam = fams[rng.randrange(len(fams))]
        tseed = rng.randrange(1 << 40)
        try:
            task = Task(fam, tseed, key, recipe, relabel, kind_share_beta=kind_share_beta)
            task.draw_info = {"condition": cond, "stage": stage, "index": index, "seed": seed, "part": part, "attempt": attempt}
            if kind_share_beta is not None:
                task.draw_info["kind_share_refusals"] = refusals
                task.draw_info["kind_share_refused_profiles"] = refused_profiles
            if part == "H":
                import m3_common
                task.draw_info["h_status"] = m3_common.h_status()
                task.draw_info["family_salt_sha256"] = m3_common.family_salt_digest()
            return task
        except T.KindShareRefused as e:
            refusals += 1
            if getattr(e, "profile", None):
                refused_profiles.append(e.profile)
            continue
        except T.Infeasible:
            continue
    raise T.Infeasible("recipe %s at key %d infeasible in %d tries" % (recipe, key, tries_per_recipe))


def _doc(task):
    L = ["# Engine notes", "", "Message layout style %s. Each message kind is recognised by its type code and the checks listed." % task.family[0], ""]
    for kd in task.mT["kinds"]:
        parts = []
        for g in kd["guards"]:
            k = g["key"]
            parts.append({3: "count in [%s, %s]" % (g.get("lo"), g.get("hi")), 4: "flags & %s == 0" % g.get("mask"), 5: "body length <= %s" % g.get("lim"),
                          7: "version >= %s" % g.get("ver"), 8: "count <= %s" % g.get("max"), 9: "body checksum in %s" % g.get("set"),
                          10: "version/flags state in %s" % g.get("set"), 11: "first body byte in %s" % g.get("set"), 12: "count mod %s <= %s" % (g.get("m"), g.get("r")),
                          13: "parity of bit 0 over %s is %s" % (g.get("fields"), g.get("c")), 14: "parity of bit 0 over %s is %s" % (g.get("fields"), g.get("c")),
                          15: "bit 0 of %s is %s" % (g.get("fields"), g.get("c"))}[k])
        L.append("- `%s`: type codes %s; %s" % (kd["label"], kd["types"] or "none", "; ".join(parts) if parts else "no further checks"))
    return "\n".join(L) + "\n"


def _constants_table(task):
    """The 'doc string table' reference of the v-doc rule: one documented constant per site; at the gap site it is the truth or a decoy, as the task's recipe says."""
    rows = ["# Documented constants", "", "| site | documented value |", "| --- | --- |"]
    vals_T = {}
    for s in T.sites_of(task.mT):
        rv = T.rule_values(task.mT, s, task.spec_table, task.symptom_fields)
        rows.append("| %s | %s |" % (s["id"], rv["v-doc"]))
    return "\n".join(rows) + "\n"


def _spec(task):
    rows = ["# Engine specification table", "", "| site | construct key | specified value |", "| --- | --- | --- |"]
    for s in T.sites_of(task.mT):
        rv = T.rule_values(task.mT, s, task.spec_table, task.symptom_fields)
        rows.append("| %s | %s | %s |" % (s["id"], s["key"], rv["v-spec"]))
    return "\n".join(rows) + "\n"


def _tests(task):
    import random
    r = random.Random(1)
    cases = [(x.hex(), task.fT(x)) for x in r.sample(task.ordinary, 60)]
    body = ["# generated tests: pass on engine.py", "import sys, os", "sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))",
            "from engine import classify", "CASES = %s" % repr(cases), "",
            "def test_cases():", "    for h, want in CASES:", "        assert classify(bytes.fromhex(h)) == want", "", "if __name__ == '__main__':", "    test_cases(); print('ok')"]
    return "\n".join(body) + "\n"


def write_bundle(task, out_dir, with_labels=False, with_spec=False):
    os.makedirs(os.path.join(out_dir, "tests"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "docs"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "inputs"), exist_ok=True)
    files = {}

    def put(rel, text):
        path = os.path.join(out_dir, rel)
        with open(path, "w") as f:
            f.write(text)
        files[rel] = text

    space = task.space()
    put("engine.py", task.srcT)
    put("tests/test_engine.py", _tests(task))
    put("docs/ENGINE.md", _doc(task))
    put("docs/constants.md", _constants_table(task))
    put("space.json", json.dumps(space, sort_keys=True, separators=(",", ":")))
    put("inputs/symptom.jsonl", "\n".join(json.dumps({"id": "s%03d" % i, "hex": x.hex()}) for i, x in enumerate(task.symptom)) + "\n")
    put("inputs/ordinary.jsonl", "\n".join(json.dumps({"id": "o%03d" % i, "hex": x.hex()}) for i, x in enumerate(task.ordinary)) + "\n")
    if with_labels:
        put("labels.json", json.dumps([{"hex": x.hex(), "label": task.fE(x)} for x in task.labels_sample], separators=(",", ":")))
    if with_spec:
        put("SPEC.md", _spec(task))
    put("TASK.md", "\n".join([
        "# Task", "", "The engine in `engine.py` fails to recognise some inputs that it should classify. The failing inputs are in `inputs/symptom.jsonl`;",
        "`inputs/ordinary.jsonl` is ordinary traffic that the engine handles correctly. Choose a repair from the candidate space in `space.json`",
        "(`proposer-space/1`; a candidate reads `<site> <kind> <value rule> <offset>`).", "",
        "- `check`: runs the local gates on the visible inputs; unlimited, counted as a secondary cost.",
        "- `submit`: the sealed gate; one accept bit; at most %d queries per task." % QUERY_BUDGET, "",
        "Files: " + ", ".join(sorted(files)) + "", ""]))
    sha = sha256_hex("".join("%s\0%s\0" % (k, files[k]) for k in sorted(files)).encode())
    hidden = out_dir.rstrip("/") + ".hidden"
    os.makedirs(hidden, exist_ok=True)
    info = {"spec_version": SPEC_VERSION, "bundle_sha256": sha, "family": list(task.family), "key": task.key, "recipe": list(task.recipe), "site": task.site["id"],
            "info": task.info, "true_fix": task.true_fix(), "beta_est": task.beta_est, "beta_target": task.beta_target, "n_space": _count_space(space),
            "draw": getattr(task, "draw_info", None)}
    with open(os.path.join(hidden, "key.json"), "w") as f:
        json.dump(info, f, sort_keys=True, indent=1)
    with open(os.path.join(hidden, "engine_oracle.py"), "w") as f:
        f.write(task.srcE)
    return {"bundle_sha256": sha, "files": sorted(files), "hidden": hidden, "n_space": info["n_space"], "beta_est": task.beta_est}


def _count_space(space):
    n = 0
    for t in space["templates"]:
        c = 1
        for v in t["slots"].values():
            c *= len(v)
        n += c
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", default="E1", choices=CONDITIONS); ap.add_argument("--stage", type=int, default=1)
    ap.add_argument("--index", type=int, default=0); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--part", default="D", choices=["S", "H", "D"]); ap.add_argument("--out", required=True)
    ap.add_argument("--with-labels", action="store_true"); ap.add_argument("--with-spec", action="store_true")
    ap.add_argument("--family-salt", default=None, help="the falsifier's sealed salt (required for part H; never commit one)")
    a = ap.parse_args()
    if a.family_salt:
        import m3_common
        m3_common.set_family_salt(a.family_salt)
    task = draw(a.condition, a.stage, a.index, a.seed, a.part)
    print(json.dumps(write_bundle(task, a.out, a.with_labels, a.with_spec), sort_keys=True))


if __name__ == "__main__":
    main()
