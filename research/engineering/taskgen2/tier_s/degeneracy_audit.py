"""Tier S SHUFFLED_S degeneracy audit through the real K-builder (rev 6.1 §4 rule: joints(SHUFFLED_S) == joints(SELF) in more than 25% of cycles = representation ineligible). PUBLIC dev draws only.
SELF's accept log is built from what the arms' solver accepts on each task: the fix candidate found by t_adapter_s (site of the host atom, kind to-parity-k<K>, vrule v-parity, rank of the true partner set), one entry per task, cycles of 32 tasks. For each cycle j >= 2 (cycle 1 has an empty prefix, n_entries = 0, not counted)
the store is k_builder.prefix(log, j) -> build; the shuffle is k_builder.shuffle(store, "<seed>:c<j>"); degenerate = joints equal (harness.py rule)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
TG = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, TG)
sys.path.insert(0, os.path.join(TG, "..", "..", "rnd", "ecum")); sys.path.insert(0, os.path.join(TG, "..", "..", "rnd", "t_space"))
import gen, t_adapter_s as TA, k_builder as KB   # noqa: E402


def accept_rows(seed, cycles=4, per=32):
    ts = gen.build(seed, cycles * per)
    rows = []
    for i, t in enumerate(ts):
        d = tempfile.mkdtemp()
        with open(d + "/engine.py", "w") as f:
            f.write(t["task"]["engine_src"])
        with open(d + "/probes_train.jsonl", "w") as f:
            for m, lab, _ in t["parts"]["train"]:
                f.write(json.dumps({"hex": m.hex(), "label": lab}) + "\n")
        T = TA.task(d)
        site = [s for s in T.sites if s["key"] == "u8@C==C" and T.atom(s).left.args[1].value == t["target"]][0]
        kind = "to-parity-k%d" % t["k"]
        r = T.values(site, kind)["v-parity"]
        off = r.index((tuple(sorted(set(t["fields"]) - {t["target"]})), t["c"]))
        rows.append((i // per + 1, "SELF", t["id"], "su8@C==C." + kind, "%s %s v-parity %d" % (site["id"], kind, off), t["k"]))
    return rows


def audit(seed, shuffle_seed, cycles=4, per=32):
    rows = accept_rows(seed, cycles, per)
    d = tempfile.mkdtemp()
    log = os.path.join(d, "self.jsonl")
    KB._write_log(log, b"dev-audit-key", [(r[0], r[1], r[3], r[4]) for r in rows])
    res = []
    for j in range(2, cycles + 1):
        b = KB.prefix(log, j)
        # prefix returns raw log lines; build the store from them
        pl = os.path.join(d, "pre%d.jsonl" % j)
        open(pl, "wb").write(b)
        st = KB.build(pl)
        sb = KB.shuffle(st, "%s:c%d" % (shuffle_seed, j))
        res.append({"cycle": j, "n_entries": json.loads(st)["n_entries"], "degenerate": KB.joints(sb) == KB.joints(st), "moved_fraction": round(KB.moved_fraction(st, sb), 4),
                    "distinct_keys": sorted({e["key"] for e in json.loads(st)["entries"]}), "kinds": sorted({e["kind"] for e in json.loads(st)["entries"]})})
    return res


if __name__ == "__main__":
    out = audit(sys.argv[1], sys.argv[2])
    x = sum(r["degenerate"] for r in out)
    print(json.dumps({"seed": sys.argv[1], "shuffle_seed": sys.argv[2], "k_builder_sha256": __import__("hashlib").sha256(open(KB.__file__, "rb").read()).hexdigest(), "cycles": out, "degenerate": "%d/%d" % (x, len(out))}, indent=1))
