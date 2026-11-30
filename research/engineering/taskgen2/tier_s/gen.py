"""Tier S on taskgen/2 (rev 6.1): tasks whose planted primitive is a PARITY relation over bit 0 of 2 or 3 single-byte fields (key k only), or the placebo P0 (1 field, no interaction).
Each task carries one parity site, a fresh pid and fresh offsets; nothing is shared across tasks. The probes are drawn WITHOUT agreement conditioning: every witness (site rules, pos, mut, splice)
leaves the parity bits as fair coin flips, so the parity relation holds on about half of them and the label comes from the oracle. PROPOSAL, nothing frozen; public seeds only here."""
import hashlib, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import engine_model as EM   # noqa: E402
import errors as E   # noqa: E402
import plant as P   # noqa: E402
import pool as PL   # noqa: E402
import probes as PR   # noqa: E402

CHAIN_K = (2, 3)


def entry(seed, j, k):
    return {"pid": "s" + hashlib.sha256(("tier-s-pid:%s:%d" % (seed, j)).encode()).hexdigest()[:10], "atom_kind": "parity", "field_widths": [1] * k}


def build(seed, n, kind="chain", indep_share=0.125, free_parity=True, agree_share=None):
    """n tasks. kind 'chain': k = 2 or 3 by a seeded fair coin; 'placebo': k = 1. Returns [{id, k, kind, task, parts, redraws}]."""
    rng = random.Random("tier-s-plan:%s:%s" % (kind, seed))
    out, taken = [], set()
    for j in range(n):
        k = 1 if kind == "placebo" else rng.choice(CHAIN_K)
        ent = entry(seed, j, k)
        tseed = "%s:%s:%d" % (kind, seed, j)
        for attempt in range(50):
            task = P.make_task(tseed if attempt == 0 else "%s:re%d" % (tseed, attempt), [ent], [ent["pid"]], parity_free=free_parity)
            q = PL._quick_ids(task)
            if not (q & taken):
                taken |= q
                break
        else:
            raise E.RedrawExceeded("tier S task %d: no fresh MF4 ids in 50 redraws" % j)
        if agree_share is not None:
            task["parity_agree_share"] = float(agree_share)
        eng, ora = EM.compile_src(task["engine_src"]), EM.compile_src(task["oracle_src"])
        prng = random.Random("tier-s-probes:" + tseed)
        parts = {part: PR.make_part(task, prng, 180, eng, ora, indep_share=indep_share, part_seed="%s:%s" % (tseed, part)) for part in ("train", "holdout")}
        site = next(f for f in task["rules_oracle"][0][1] + task["rules_oracle"][1][1] + task["rules_oracle"][2][1] if f.get("atom") == "parity")
        out.append({"id": "s" + hashlib.sha256(("tier-s-id:" + tseed).encode()).hexdigest()[:12], "k": k, "kind": kind, "task": task, "parts": parts,
                    "fields": sorted([site["o"]] + list(site["srcs"])), "target": site["o"], "c": site["c"]})
    return out


def write_pool(tasks, out):
    """Emit tier S tasks as the arms see them (same files as pool.write: engine.py, probes_train.jsonl, probes_holdout.jsonl, task.json; oracle.py and claims beside, never inside)."""
    for r in tasks:
        d = os.path.join(out, "pool", r["id"])
        os.makedirs(d, exist_ok=True)
        PL._text(os.path.join(d, "engine.py"), r["task"]["engine_src"])
        for part, rows in r["parts"].items():
            with open(os.path.join(d, "probes_%s.jsonl" % part), "w") as f:
                for m, lab, _ in rows:
                    f.write(__import__("json").dumps({"hex": m.hex(), "label": lab}) + "\n")
        k = os.path.join(out, "keyholder", r["id"])
        os.makedirs(k, exist_ok=True)
        PL._dump({"fields": r["fields"], "target": r["target"], "c": r["c"], "k": r["k"], "kind": r["kind"]}, os.path.join(k, "claims.json"), sort_keys=True)
