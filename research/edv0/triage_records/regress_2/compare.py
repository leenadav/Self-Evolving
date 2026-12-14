"""REGRESS-2 compare: ledger_norm (main 5f6c6b96) on two ledgers (argv: base ledger, base workdir, new ledger, new workdir), then classify per the pre-run classes A/B/B?/C."""
import json, sys, hashlib
sys.path.insert(0, "/home/user/regress2/src/research/evo/edv0/dev_gaps")
import ledger_norm as N

BASE = (sys.argv[1], sys.argv[2])
NEW = (sys.argv[3], sys.argv[4])
A_KEYS = {"tree", "tree_id", "base_tree", "head", "commit", "edv0_tree"}
DEFAULT_OFF = {"threshold_search", "threshold_scope", "probe_triage", "meters", "replay_timeout_budget", "replay_call_cap",
               "loc_widen", "floor_acquire", "triage_group", "typed_exact_builds", "config_hint", "local_go_test"}


def load(path, work):
    recs, dropped = [], {}
    for line in open(path):
        r = json.loads(line)
        recs.append(N.norm({k: v for k, v in r.items() if k not in ("entry_sha256", "prev")}, work, dropped))
    return recs, dropped


def flat(d, pre=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat(v, pre + k + "."))
        else:
            out[pre + k] = v
    return out


def main():
    b, bd = load(*BASE)
    n, nd = load(*NEW)
    dumps = lambda r: json.dumps(r, sort_keys=True, separators=(",", ":"))
    res = {"records": [len(b), len(n)], "dropped_keys": [bd, nd], "classes": {"A": [], "B": [], "B?": [], "C": []}}
    res["norm_sha256"] = [hashlib.sha256("\n".join(map(dumps, x)).encode()).hexdigest() for x in (b, n)]
    for i in range(max(len(b), len(n))):
        rb, rn = (b[i] if i < len(b) else None), (n[i] if i < len(n) else None)
        if rb is not None and rn is not None and dumps(rb) == dumps(rn):
            continue
        stage = (rb or rn).get("payload", {}).get("stage")
        if stage != "run_start" or rb is None or rn is None:
            res["classes"]["C"].append({"index": i, "stage_base": rb and rb.get("payload", {}).get("stage"),
                                        "stage_new": rn and rn.get("payload", {}).get("stage"), "kind": (rb or rn).get("kind")})
            continue
        fb, fn = flat(rb), flat(rn)
        for k in sorted(set(fb) | set(fn)):
            if fb.get(k, "<absent>") == fn.get(k, "<absent>"):
                continue
            leaf = k.split(".")[-1]
            cls = "A" if leaf in A_KEYS or "path" in leaf or "work" in leaf else ("B" if leaf in DEFAULT_OFF else "B?")
            res["classes"][cls].append({"index": i, "key": k, "base": fb.get(k, "<absent>"), "new": fn.get(k, "<absent>")})
    adm = []
    for x in (b, n):
        ends = [r["payload"] for r in x if r.get("payload", {}).get("stage") == "run_end"]
        adm.append(ends[-1].get("admitted") if ends else None)
    res["admitted"] = adm
    c = res["classes"]
    res["verdict"] = ("REGRESSION FOUND" if c["C"] else "IDENTICAL" if not (c["A"] or c["B"] or c["B?"])
                      else "IDENTICAL EXCEPT " + ",".join(k for k in ("A", "B", "B?") if c[k]))
    json.dump(res, sys.stdout, indent=1, sort_keys=True, default=str)


main()
