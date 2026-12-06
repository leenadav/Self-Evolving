#!/usr/bin/env python3
"""OBS-1 Step A (dev only, measure only, no engine change): which guard terms can the EDv0 adapter not observe, and what
input would reach each one.

One probe build of the BASE tree (no knockout) instruments every eligible guard term, as run/threshold.py does and as
research/rnd/candidate_expansion/reach.py counted them (747 terms on e5c0f90). Then:
  T  every dev traffic row is replayed the way the adapter replays it (adapter frames, default config): the reached set.
     The terms T never reaches are the unreachable terms (139 in RESULTS.md, Fable's scout quotes it).
  P  every case of the frozen parity file (migration/fixtures/cases.json at --base) is replayed AS IS, with its own config,
     hint and session packets, alone, on the same probe build. Each term records which kinds of case reach it.
Each unreachable term gets the first class that reaches it, cheapest first:
  0  a default single-message parity case (stream/datagram, no config, no hint): no adapter change. Split by whether
     any such reaching case is a dev traffic row (0a: in the dev traffic, so the adapter's own framing loses it) or none
     is (0b: only cases the dev traffic leaves out, the deterministic holdout split of make_traffic.py)
  1  a stream/datagram case with a non-default config or a hint
  2  a session case, first hit on a server-direction packet (two-way input)
  3  a session case, first hit on a client packet after an earlier client payload packet (multi-message state)
  3b a session case, first hit on the first client payload packet (session framing of one message)
  4  no case of the frozen parity file reaches it
For session cases the packet of the first hit is found by replaying packet prefixes. Classes are what WOULD reach a term,
never which knockout or hidden gap needs it. Reads: the protocol-detector clone at --base, its frozen cases.json, the
dev traffic file, the research/evo/edv0 modules. Never a holdout traffic file, sealed data or a hidden draw.

  python3 -B obs_reach.py --self-test
  EVO_GOROOT=... python3 -B obs_reach.py --work DIR --traffic T.jsonl [--repo PD] [--base e5c0f90] [--out F]
"""
# ruff: noqa: UP031
import argparse
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
EDV0 = os.path.normpath(os.path.join(HERE, "..", "..", "evo", "edv0"))
CLASSES = ("0a", "0b", "1", "2", "3", "3b", "4")


def frame_info(hexframe, linktype):
    """(src_ip, payload_len) of one IPv4 TCP/UDP frame, or None. Ethernet (1, with one optional VLAN tag) or raw IPv4."""
    b = bytes.fromhex(hexframe)
    if linktype == 1:
        if len(b) < 14:
            return None
        et, off = int.from_bytes(b[12:14], "big"), 14
        if et == 0x8100 and len(b) >= 18:
            et, off = int.from_bytes(b[16:18], "big"), 18
        if et != 0x0800:
            return None
    else:
        off = 0
    ip = b[off:]
    if len(ip) < 20 or ip[0] >> 4 != 4:
        return None
    ihl, total, proto = (ip[0] & 15) * 4, int.from_bytes(ip[2:4], "big"), ip[9]
    l4 = ip[ihl:total if total else len(ip)]
    if proto == 6 and len(l4) >= 20:
        n = len(l4) - (l4[12] >> 4) * 4
    elif proto == 17 and len(l4) >= 8:
        n = len(l4) - 8
    else:
        return None
    return ip[12:16].hex(), max(n, 0)


def packet_role(packets, i):
    """Role of packet i of a session: 'server', 'client-first' (first client payload), 'client-later', or None."""
    infos = [frame_info(p["frame"], p.get("linktype", 1)) for p in packets[:i + 1]]
    if not infos or infos[0] is None or infos[i] is None:
        return None
    client = infos[0][0]
    src, n = infos[i]
    if src != client:
        return "server"
    earlier = any(x is not None and x[0] == client and x[1] > 0 for x in infos[:i])
    return "client-later" if earlier else "client-first"


def case_kind(c):
    if c["kind"] == "session":
        return "session"
    return "config_hint" if (c.get("config") or c.get("hint")) else "default"


def classify(term_ids, reach):
    """reach: {term_id: set of tags} with tags 'default', 'config_hint', 'session:server', 'session:client-later',
    'session:client-first'. Returns {term_id: class}, first class that reaches it."""
    order = (("0", "default"), ("1", "config_hint"), ("2", "session:server"), ("3", "session:client-later"),
             ("3b", "session:client-first"))
    out = {}
    for t in term_ids:
        tags = reach.get(t, set())
        out[t] = next((c for c, tag in order if tag in tags), "4")
    return out


def self_test():
    eth = "02" * 6 + "04" * 6 + "0800"
    ip = "4500" + "%04x" % 44 + "00004000" + "4006" + "0000" + "c000020a" + "c6336414"
    tcp = "cb201f40" + "00000000" * 2 + "5018ffff" + "00000000"
    f = eth + ip + tcp + "41424344"
    assert frame_info(f, 1) == ("c000020a", 4), frame_info(f, 1)
    srv = eth + ip.replace("c000020ac6336414", "c6336414c000020a") + tcp + "41424344"
    pk = [{"frame": f}, {"frame": srv}, {"frame": f}]
    assert [packet_role(pk, i) for i in range(3)] == ["client-first", "server", "client-later"]
    r = classify(["a", "b", "c", "d"], {"a": {"config_hint", "session:server"}, "b": {"session:client-first"},
                                        "c": set(), "d": {"default", "config_hint"}})
    assert r == {"a": "1", "b": "3b", "c": "4", "d": "0"}, r
    print("obs_reach self-test ok")


def replay_case(art, case, doc, tmp, timeout=60):
    cp, rp = os.path.join(tmp, "c.json"), os.path.join(tmp, "r.json")
    with open(cp, "w") as f:
        json.dump({"schema": doc["schema"], "canonicalization": doc["canonicalization"], "reference": doc["reference"],
                   "cases": [case]}, f)
    try:
        return subprocess.run([art, "replay", "--cases", cp, "--out", rp], capture_output=True, text=True, timeout=timeout,
                              check=False, cwd=tmp).stderr
    except subprocess.TimeoutExpired:
        return ""


def main():
    if sys.argv[1:] == ["--self-test"]:
        return self_test()
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--repo", default="/home/user/protocol-detector")
    ap.add_argument("--base", default="e5c0f90")
    ap.add_argument("--out")
    a = ap.parse_args()
    os.environ["GOPROXY"], os.environ["GOTOOLCHAIN"] = "off", "local"
    sys.path.insert(0, EDV0)
    from adapter.protocol import adapter as A, clone as CL, observe as OB
    from run import edv0 as E, threshold as TS
    os.makedirs(a.work, exist_ok=True)
    clone = os.path.join(a.work, "d0_clone")
    if not os.path.exists(clone):
        CL.materialize(clone, a.repo, a.base)
    files = E.library_files(type("Ad", (), {"clone_dir": clone})())
    terms = []
    for p, t in sorted(files.items()):
        terms += TS.guards(p, t.split("\n"), range(1, t.count("\n") + 2))
    new = TS.probe_edits(files, terms)
    diff = "".join(E.Run._unified(p, files[p], new[p]) for p in sorted(new))
    ad = A.ProtocolAdapter(clone, os.path.join(a.work, "ad"), [a.traffic], m1_arm="R-label",
                           **A.e2e1_kwargs(os.path.join(clone, "PROTOCOLS.md")))
    b = ad.build(diff)
    if not b.get("ok"):
        raise SystemExit("probe build failed")
    art = b["artifact"]
    ids = sorted(ad.by_id)
    tids = [TS.probe_id(g) for g in terms]
    # T: the adapter's view of the dev traffic
    reached_t = set()
    for iid, err in TS.replay_stderr(ad, art, ids).items():
        reached_t |= set(TS.parse_hits(err))
    unreach = [t for t in tids if t not in reached_t]
    # P: every frozen parity case as is
    with open(os.path.join(clone, "migration", "fixtures", "cases.json")) as f:
        doc = json.load(f)
    cases = doc["cases"]
    kinds = {}
    for c in cases:
        kinds[case_kind(c)] = kinds.get(case_kind(c), 0) + 1
    with open(a.traffic) as f:   # the parity case id of every dev traffic row ("... id=<case id>")
        dev_cases = {json.loads(ln).get("source", "").rsplit(" id=", 1)[-1] for ln in f if ln.strip()}
    target, reach, by_default, n_rep = set(unreach), {}, {}, 0
    with open(OB.content_for(art), "rb") as f:
        pack = f.read()
    with tempfile.TemporaryDirectory(prefix="evo_obs_") as tmp:
        with open(os.path.join(tmp, "content.json"), "wb") as f:
            f.write(pack)
        for c in cases:
            hits = set(TS.parse_hits(replay_case(art, c, doc, tmp))) & target
            n_rep += 1
            if not hits:
                continue
            k = case_kind(c)
            if k != "session":
                for t in hits:
                    reach.setdefault(t, set()).add(k)
                    if k == "default":
                        by_default.setdefault(t, set()).add(c["id"])
                continue
            left = set(hits)   # the packet of each term's first hit, by prefix replay
            for i in range(1, len(c["packets"]) + 1):
                if not left:
                    break
                pre = dict(c, packets=c["packets"][:i])
                got = set(TS.parse_hits(replay_case(art, pre, doc, tmp))) & left
                n_rep += 1
                role = packet_role(c["packets"], i - 1) or "client-first"
                for t in got:
                    reach.setdefault(t, set()).add("session:" + role)
                left -= got
            for t in left:   # reached only by the full case (finish): counted as two-way
                reach.setdefault(t, set()).add("session:server")
    cls = classify(unreach, reach)
    for t, v in cls.items():
        if v == "0":
            cls[t] = "0a" if by_default.get(t, set()) & dev_cases else "0b"
    table = {c: sum(1 for v in cls.values() if v == c) for c in CLASSES}
    res = {"base": a.base, "n_terms": len(tids), "reached_by_dev_traffic": len(reached_t & set(tids)), "unreachable": len(unreach),
           "dev_inputs": len(ids), "parity_cases": len(cases), "parity_case_kinds": kinds,
           "non_default_config_or_hint": kinds.get("config_hint", 0), "replays": len(ids) + n_rep,
           "class_counts": table, "dev_traffic_cases": len(dev_cases)}
    print(json.dumps(res, sort_keys=True))
    if a.out:
        rows = [{"term": t, "class": cls[t], "reached_by": sorted(reach.get(t, set())),
                 "default_cases": sorted(by_default.get(t, set()))[:20]} for t in unreach]
        with open(a.out, "w") as f:
            json.dump(dict(res, rows=rows), f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
