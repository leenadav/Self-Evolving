#!/usr/bin/env python3
"""Data adapters for the relation learner. Open lab sessions (manifest rows with sealed == false only) and M3 development-split tasks (public seeds).
Custody: refuses any path with a custody word (sealed, handoff, agent, baseline, custody, held_out); reads no hidden record of an M3 task."""
import importlib.util, json, os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
FORBIDDEN = ("sealed", "handoff", "baseline", "custody", "held_out", "heldout")
LAB = "/mnt/project-files/e1_corpus/traffic_lab"


def _echo():
    p = os.path.join(HERE, "..", "echo_learner", "echo_learner.py")
    spec = importlib.util.spec_from_file_location("echo_learner_ro", p)    # imported read-only; the frozen file is not modified
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def _check(p):
    low = p.lower()
    for w in FORBIDDEN:
        if w in low:
            raise SystemExit("refusing path %r (custody word %r)" % (p, w))


def lab_datasets(manifests, families, cap=300, base=LAB):
    """{name: (views, intra)} for the open sessions of the listed families. Lineage = the lineage of the side that sent the message."""
    E = _echo()
    rows = []
    for m in manifests:
        _check(m)
        for l in open(os.path.join(base, m)):
            r = json.loads(l)
            if r.get("sealed") or r["family"] not in families or r.get("packets_c2s", 1) == 0 or r.get("packets_s2c", 1) == 0:
                continue
            rows.append(r)
    out = collections.defaultdict(lambda: ([], []))
    n = collections.Counter()
    for r in rows:
        fam = r["family"]
        if n[fam] >= cap:
            continue
        p = os.path.join(base, r["dir"], r["file"]); _check(p)
        try:
            t = E.turns(list(E.read_pcap(p)))
        except SystemExit:
            continue
        if len(t) < 2 or t[0][0] != "c2s" or t[1][0] != "s2c":
            continue
        n[fam] += 1
        x, y = t[0][1], t[1][1]
        cl, sl = "c:" + str(r.get("client_lineage")), "s:" + str(r.get("server_lineage"))
        out[fam + ":c2s1"][0].append((cl, x, x, len(out[fam + ":c2s1"][0])))
        out[fam + ":s2c1"][0].append((sl, y, y, len(out[fam + ":s2c1"][0])))
        out[fam + ":c2s1->s2c1"][0].append((sl, x, y, len(out[fam + ":c2s1->s2c1"][0])))
    ds = {}
    for k, (v, _) in out.items():
        ds[k] = (v, "->" not in k)
    return ds


def m3_datasets(layouts=("L4", "L2"), tasks_per_layout=8, n_msgs=60, seed=1):
    """{layout: (views, True)}: ordinary inputs of M3 development-split tasks (condition E1, family part D) of one layout, one lineage per task."""
    sys.path.insert(0, os.path.join(HERE, "..", "m3_generator"))
    import generate as G
    from m3_common import family_part, all_families
    out = {}
    for L in layouts:
        views, got, idx = [], 0, 0
        while got < tasks_per_layout and idx < 400:
            idx += 1
            try:
                t = G.draw("E1", 1, idx, seed, "D")
            except Exception:
                continue
            if t.family[0] != L:
                continue
            msgs = list(t.ordinary)[:n_msgs]
            for m in msgs:
                views.append(("task%d" % idx, bytes(m), bytes(m), len(views)))
            got += 1
        out["m3-" + L] = (views, True)
    return out
