"""B-V11T main-run draw (DRAFT, not registered): one taskgen/2 task per seed, through pool.draw_one (the per-task body of pool.build, the same code that makes the real chain pools) and pool.write_task.
Recipe: seed s -> task seed "bv11t:<s>"; the declared primitive is chosen by random.Random("bv11t-pid:<s>").choice over the public dev vocabulary V (vocab.make_dev(64), sha256 of its canonical JSON recorded in the manifest);
plan A one site per task (pids = [pid]); MF4 ids kept disjoint across the whole draw by a shared `taken` set; the public dev spec (spec.load(mode="dev")) supplies indep_share. Seeds ascending, no skipping; a refused draw
(RedrawExceeded) is logged and consumed; stops at the n-th accepted or at the last seed. Writes <out>/pool/<id>/..., <out>/keyholder/<id>/claims.json, <out>/manifest.jsonl (seed -> task id, sha256 of engine.py and probes_train.jsonl)
and <out>/rows.jsonl for b_v11t.py (task_dir, gap_index, family = the declared pid, tags = the provenance of every probes_train line, key holder side).
Usage: bv11t_draw.py OUT FIRST_SEED LAST_SEED [N_ACCEPTED]"""
import hashlib, json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TG = os.path.dirname(HERE)
sys.path.insert(0, TG); sys.path.insert(0, HERE)
import errors as E, pool as PL, spec as S, vocab as V, b_v11t as B   # noqa: E402


REGISTERED_B_V11T_SHA = "5b6916e2a810891aba001f3e353c37bc85e5be50bdcee447b31a1a50329cde2f"   # ledger seq 2 (acd6487)
REGISTERED_VOCAB_SHA = "8a12ad8de31b56e55a3f705f7a8d9a5241e269c051b57b3c9346692ab1ff3660"     # vocab.make_dev(64), CF-computed; recorded in the seq 3 entry BEFORE the draw


def vocab_sha(ents):
    return hashlib.sha256(json.dumps(ents, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def draw(out, first, last, n_accept=200):
    bsha = hashlib.sha256(open(B.__file__.replace(".pyc", ".py"), "rb").read()).hexdigest()
    assert bsha == REGISTERED_B_V11T_SHA, "b_v11t.py is not the registered file: %s" % bsha
    spec = S.load(mode="dev")
    ents = V.make_dev(64)
    assert vocab_sha(ents) == REGISTERED_VOCAB_SHA, "vocabulary differs from the registered one"
    pids = [e["pid"] for e in ents]
    taken, rows, man, refused = set(), [], [], []
    for s in range(first, last + 1):
        if len(rows) >= n_accept:
            break
        pid = random.Random("bv11t-pid:%d" % s).choice(pids)
        seed = "bv11t:%d" % s
        try:
            task, redraws, parts, extras = PL.draw_one(spec, ents, [pid], seed, taken)
        except E.RedrawExceeded as ex:
            refused.append({"seed": s, "why": str(ex)}); continue
        tid = "t" + hashlib.sha256(("bv11t:id:" + seed).encode()).hexdigest()[:12]
        assert "parity_free" not in task and "parity_agree_share" not in task, "tier S flag present in a drawn task"
        r = {"id": tid, "cycle": 1, "role": "hub", "pids": [pid], "task": task, "parts": parts, "extras": extras, "redraws": redraws}
        PL.write_task(r, out)
        d = os.path.join(out, "pool", tid)
        gi = B.gap_index_from_diff(task["engine_src"], task["oracle_src"])
        tags = [t for _, _, t in parts["train"]]
        man.append({"seed": s, "task": tid, "pid": pid, "redraws": redraws, "engine_sha256": hashlib.sha256(open(os.path.join(d, "engine.py"), "rb").read()).hexdigest(),
                    "probes_train_sha256": hashlib.sha256(open(os.path.join(d, "probes_train.jsonl"), "rb").read()).hexdigest()})
        rows.append({"task_dir": d, "gap_index": gi, "family": pid, "tags": tags})
    with open(os.path.join(out, "manifest.jsonl"), "w") as f:
        for m in man:
            f.write(json.dumps(m, sort_keys=True) + "\n")
    with open(os.path.join(out, "rows.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    with open(os.path.join(out, "refused.json"), "w") as f:
        json.dump({"vocab_sha256": vocab_sha(ents), "b_v11t_sha256": bsha, "tier_s_flag_absent_in_all_tasks": True, "refused": refused, "accepted": len(rows),
                   "result_if_short": ("n < 200, not a pass" if len(rows) < n_accept else None)}, f, sort_keys=True)
    return len(rows), refused


def dir_hash(out):
    """sha256 over the sorted (relative path, file sha256) of the pool/ and keyholder/ trees of a draw output dir."""
    h = hashlib.sha256()
    for top in ("pool", "keyholder"):
        for root, _, files in sorted(os.walk(os.path.join(out, top))):
            for f in sorted(files):
                p = os.path.join(root, f)
                h.update(os.path.relpath(p, out).encode()); h.update(hashlib.sha256(open(p, "rb").read()).digest())
    return h.hexdigest()


def log_seeds(out, first, last, registry):
    """Append every consumed seed (accepted or refused) to the seeds registry with the draw output dir hash. Run by the Engineer AFTER the draw."""
    dh = dir_hash(out)
    acc = {json.loads(x)["seed"] for x in open(os.path.join(out, "manifest.jsonl"))}
    ref = {r["seed"] for r in json.load(open(os.path.join(out, "refused.json")))["refused"]}
    with open(registry, "a") as f:
        for s in sorted(acc | ref):
            f.write(json.dumps({"note": "B-V11T main draw %s (bv11t_draw.py), output dir hash recorded" % ("refused" if s in ref else "accepted"), "draw_dir_sha256": dh, "seed": s}, sort_keys=True) + "\n")
    return dh


if __name__ == "__main__":
    n, ref = draw(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 200)
    print(json.dumps({"accepted": n, "refused": len(ref)}))
