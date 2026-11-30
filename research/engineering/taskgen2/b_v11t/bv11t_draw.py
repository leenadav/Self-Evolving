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


def vocab_sha(ents):
    return hashlib.sha256(json.dumps(ents, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def draw(out, first, last, n_accept=200):
    spec = S.load(mode="dev")
    ents = V.make_dev(64)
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
        json.dump({"vocab_sha256": vocab_sha(ents), "refused": refused, "accepted": len(rows)}, f, sort_keys=True)
    return len(rows), refused


if __name__ == "__main__":
    n, ref = draw(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 200)
    print(json.dumps({"accepted": n, "refused": len(ref)}))
