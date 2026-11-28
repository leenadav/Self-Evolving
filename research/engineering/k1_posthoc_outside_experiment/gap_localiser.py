#!/usr/bin/env python3
"""K1, the proposer's own gap localiser (PI D-054; theory/CYCLE2_K_BUNDLE_AND_HEADROOM.md section 6).

It answers "where does D0 fail on this family?" from two inputs only: the D0 binary and S_learn (the open rows,
sealed:false, of the traffic-lab manifests). For every open session it runs `D0 analyze --json` twice, once unhinted
and once with the family's hint, takes the engine's answer on the first message of each direction, and keeps the
sessions where D0 does not identify the manifest's family. Each failure is localised to a site: the engine reason
string, and the source line(s) of D0 that emit it (a string-literal search in the D0 source tree). Failures are then
clustered by (family, direction, mode, status, reason) and ranked by lineages, then sessions.

Mode tells dispatch gaps from parser gaps: a failure that disappears with the hint is a dispatch gap (cycle 1, NTP);
one that stays with the hint is a parser gap (cycle 2 candidate, IKEv2).

Never read: sealed rows or any path with a sealed, custody, held-out, handoff, baseline or annotation component, and
the falsifier's first-failure recorder or its output (this tool is independent of it by construction; the falsifier
compares the two). Python 3.9, standard library only.

  python3 -B gap_localiser.py --d0 BIN --d0-src TREE --lab DIR --manifest M [--manifest M ...] --out DIR
  python3 -B gap_localiser.py --self-test
"""
import argparse
import collections
import concurrent.futures
import hashlib
import json
import os
import re
import subprocess
import sys
import time

FORBIDDEN = re.compile(r"(^|[/_.-])(sealed|custody|held[-_]?out|heldout|handoff|baseline|baselines|annotation)([/_.-]|$)",
                       re.IGNORECASE)

# manifest family -> (engine application_protocol names that count as correct, udp hint, tcp hint)
FAMILIES = {
    "NTP": ({"ntp"}, "ntp", None), "DTLS": ({"dtls"}, "dtls", None), "QUIC": ({"quic"}, "quic", None),
    "IKE": ({"ikev2"}, "ikev2", None), "OpenVPN": ({"openvpn"}, "openvpn", "openvpn"),  # hints: D0's own choice lists
    "WireGuard": ({"wireguard"}, "wireguard", None), "RTMP": ({"rtmp"}, None, None),
    "DNS": ({"dns"}, "dns", "dns"), "FTP": ({"ftp"}, None, None), "HTTP": ({"http", "http2"}, None, None),
    "MQTT": ({"mqtt"}, None, "mqtt"), "Memcached": ({"memcached"}, "memcached", "memcached"),
    "SNMP": ({"snmp"}, "snmp", None), "TLS": ({"tls"}, None, "tls"), "WebSocket": ({"websocket"}, None, "websocket"),
    "CoAP": ({"coap"}, "coap", None), "DHCP": ({"dhcp"}, "dhcp", None), "STUN/TURN": ({"stun"}, "stun", "stun"),
    "Syslog": ({"syslog"}, "syslog", "syslog"),
}


def refuse(path):
    if FORBIDDEN.search(path.replace(os.sep, "/")):
        raise SystemExit("gap_localiser: refused path %s (sealed, custody, held-out, handoff, baseline or annotation)" % path)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def open_rows(manifests):
    rows = []
    for m in manifests:
        refuse(m)
        with open(m) as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                if r.get("sealed") is not False:  # only rows explicitly open
                    continue
                refuse(r["dir"])
                rows.append(r)
    return rows


def run(d0, pcap, hint_flag=None, hint=None, timeout=60):
    args = [d0, "analyze", pcap, "--json"]
    if hint_flag:
        args += [hint_flag, hint]
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    if p.returncode != 0:
        return None, p.stderr.decode(errors="replace").strip()[:200]
    return [json.loads(l) for l in p.stdout.decode().splitlines() if l.strip()], None


def first_answers(frames, client, transport="udp"):
    """UDP: the engine's answer on the first datagram of each direction ({"c2s": obs, "s2c": obs}). TCP: the engine
    classifies the connection, not a direction, so the answer is the connection's last classification ({"conn": obs})."""
    out = {}
    if transport == "tcp":
        last = None
        for fr in frames:
            if fr.get("classification"):
                last = fr["classification"]
        return {"conn": last} if last else {}
    for fr in frames:
        if "frame" not in fr or not fr.get("source") or not fr.get("classification"):
            continue
        src = "%s:%s" % (fr["source"][0], fr["source"][1])
        d = "c2s" if src == client else "s2c"
        if d not in out:
            out[d] = fr["classification"]
    return out


def names(o):
    """Family names an identified answer claims: application_protocol and encryption (version suffix dropped), and the
    values of evidence tuples for those two fields. DTLS, QUIC, TLS and OpenVPN report in encryption."""
    out = set()
    for v in (o.get("application_protocol"), o.get("encryption")):
        if v:
            out.add(v.split("/")[0])
    for e in o.get("evidence") or []:
        f, v = (e.get("field"), e.get("value")) if isinstance(e, dict) else (e[0], e[1])
        if f in ("application_protocol", "encryption") and v:
            out.add(str(v).split("/")[0])
    return out


def lineage(r, d):
    if d == "conn":
        return "%s/%s" % (r.get("client_lineage"), r.get("server_lineage"))
    return r.get("client_lineage") if d == "c2s" else r.get("server_lineage")


def analyse_session(d0, lab, r):
    fam = r["family"]
    ok_names, uh, th = FAMILIES.get(fam, (set(), None, None))
    hint = uh if r.get("transport") == "udp" else th
    hint_flag = "--udp-hint" if r.get("transport") == "udp" else "--tcp-hint"
    pcap = os.path.join(lab, r["dir"], r["file"])
    refuse(pcap)
    res = []
    for mode, hf, hv in (("unhinted", None, None), ("hinted", hint_flag, hint)):
        if mode == "hinted" and not hv:
            continue
        frames, err = run(d0, pcap, hf, hv)
        if frames is None:
            res.append({"mode": mode, "dir": "-", "status": "tool-error", "reason": err, "ok": False})
            continue
        ans = first_answers(frames, r["client_side"], r.get("transport", "udp"))
        for d in ("c2s", "s2c", "conn"):
            o = ans.get(d)
            if o is None:
                continue
            ok = o.get("status") == "identified" and bool(names(o) & ok_names)
            res.append({"mode": mode, "dir": d, "status": o.get("status"), "reason": o.get("reason"),
                        "got": o.get("application_protocol"), "ok": ok})
    return res


def reason_sites(src, reasons):
    """Map each reason to the D0 source lines that hold it as a string literal (non-test Go files)."""
    sites = {r: [] for r in reasons if r}
    lits = {r: json.dumps(r) for r in sites}  # Go and JSON quoting agree for these ASCII messages
    for root, dirs, files in os.walk(src):
        dirs[:] = [x for x in dirs if x not in ("vendor", ".git", "testdata")]
        for fn in files:
            if not fn.endswith(".go") or fn.endswith("_test.go"):
                continue
            p = os.path.join(root, fn)
            with open(p, errors="replace") as f:
                for i, line in enumerate(f, 1):
                    if '"' not in line:
                        continue
                    for r, lit in lits.items():
                        if lit in line:
                            sites[r].append("%s:%d" % (os.path.relpath(p, src), i))
    return sites


def localise(rows, results, src):
    clusters = collections.defaultdict(lambda: {"sessions": 0, "lineages": set(), "scenarios": set(), "got": collections.Counter()})
    totals = collections.defaultdict(lambda: collections.Counter())
    for r, res in zip(rows, results):
        for x in res:
            key = (r["family"], x["dir"], x["mode"])
            totals[key]["sessions"] += 1
            if x["ok"]:
                totals[key]["identified"] += 1
                continue
            c = clusters[(r["family"], x["dir"], x["mode"], x["status"], x["reason"])]
            c["sessions"] += 1
            c["lineages"].add(lineage(r, x["dir"]) or "?")
            c["scenarios"].add(r["scenario"])
            c["got"][str(x.get("got"))] += 1
    sites = reason_sites(src, {k[4] for k in clusters})
    out = []
    for (fam, d, mode, st, reason), c in clusters.items():
        hinted_too = mode == "hinted"
        out.append({"family": fam, "dir": d, "mode": mode, "status": st, "reason": reason,
                    "sites": sites.get(reason, []), "sessions": c["sessions"], "lineages": sorted(c["lineages"]),
                    "n_lineages": len(c["lineages"]), "scenarios": len(c["scenarios"]),
                    "answered_as": dict(c["got"]),
                    "kind": "parser-or-profile gap (stays with the hint)" if hinted_too else "unhinted failure"})
    out.sort(key=lambda x: (x["mode"] != "hinted", -x["n_lineages"], -x["sessions"], x["family"], x["dir"], str(x["reason"])))
    tot = [{"family": k[0], "dir": k[1], "mode": k[2], "sessions": v["sessions"], "identified": v["identified"]}
           for k, v in sorted(totals.items())]
    return out, tot


def summarise(totals, clusters):
    """Per (family, direction): sessions, identified unhinted and hinted, misidentified (identified as another family),
    and the gap class: dispatch (fails unhinted, passes with the hint), parser/profile (still fails with the hint)."""
    t = {(x["family"], x["dir"], x["mode"]): x for x in totals}
    mis = collections.Counter()
    for c in clusters:
        if c["status"] == "identified":
            mis[(c["family"], c["dir"], c["mode"])] += c["sessions"]
    out = []
    for fam, d in sorted({(k[0], k[1]) for k in t if k[1] != "-"}):
        u, h = t.get((fam, d, "unhinted")), t.get((fam, d, "hinted"))
        row = {"family": fam, "dir": d, "sessions": u["sessions"] if u else 0,
               "unhinted_identified": u["identified"] if u else None, "hinted_identified": h["identified"] if h else None,
               "unhinted_misidentified": mis[(fam, d, "unhinted")]}
        if h and h["identified"] < h["sessions"]:
            row["gap"] = "parser/profile"
        elif u and u["identified"] < u["sessions"]:
            row["gap"] = "dispatch" if h else "unhinted (no hint in D0 for this family)"
        else:
            row["gap"] = "none"
        out.append(row)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--d0")
    ap.add_argument("--d0-src")
    ap.add_argument("--lab")
    ap.add_argument("--manifest", action="append", default=[])
    ap.add_argument("--out")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not (a.d0 and a.d0_src and a.lab and a.manifest and a.out):
        ap.error("--d0, --d0-src, --lab, --manifest and --out are required")
    for p in [a.d0, a.d0_src, a.lab, a.out]:
        refuse(p)
    t0 = time.time()
    rows = open_rows(a.manifest)
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
        results = list(ex.map(lambda r: analyse_session(a.d0, a.lab, r), rows))
    clusters, totals = localise(rows, results, a.d0_src)
    os.makedirs(a.out, exist_ok=True)
    inputs = {"d0_sha256": sha256_file(a.d0), "manifests": {os.path.basename(m): sha256_file(m) for m in a.manifest},
              "open_sessions": len(rows), "tool_sha256": sha256_file(os.path.abspath(__file__))}
    summary = summarise(totals, clusters)
    rep = {"inputs": inputs, "summary": summary, "totals": totals, "clusters": clusters,
           "wall_seconds": round(time.time() - t0, 1)}
    with open(os.path.join(a.out, "k1_localisation.json"), "w") as f:
        json.dump(rep, f, indent=1, sort_keys=True)
        f.write("\n")
    for x in summary:
        print("%-9s %-4s n=%-4d unhinted=%-4s hinted=%-4s misid=%-3d %s" % (x["family"], x["dir"], x["sessions"], x["unhinted_identified"],
                                                                   x["hinted_identified"], x["unhinted_misidentified"], x["gap"]))
    for c in clusters[:40]:
        print("%-9s %-3s %-8s %-10s lin=%d sess=%-4d %s  %s" % (c["family"], c["dir"], c["mode"], c["status"], c["n_lineages"],
                                                               c["sessions"], c["reason"], ",".join(c["sites"][:2])))
    return 0


def self_test():
    assert FORBIDDEN.search("traffic_lab/sealed/x.pcap")
    assert FORBIDDEN.search("ike_session_annotation_batch2.jsonl")
    assert FORBIDDEN.search("/mnt/project-files/heldout_training/a")
    assert not FORBIDDEN.search("traffic_lab/IKE/IKE__strongswan/sess_000000.pcap")
    fr = [{"frame": 1, "source": ["10.0.0.2", 500], "classification": {"status": "unknown", "reason": "r"}},
          {"frame": 2, "source": ["10.0.0.1", 500], "classification": {"status": "identified", "application_protocol": "ikev2"}},
          {"summary": {}}]
    a = first_answers(fr, "10.0.0.2:500")
    assert a["c2s"]["status"] == "unknown" and a["s2c"]["application_protocol"] == "ikev2"
    t = first_answers(fr + [{"frame": 3, "classification": None}], "10.0.0.2:500", "tcp")
    assert list(t) == ["conn"] and t["conn"]["application_protocol"] == "ikev2"
    rows = [{"family": "IKE", "scenario": "s", "client_lineage": "A", "server_lineage": "B"}]
    res = [[{"mode": "hinted", "dir": "c2s", "status": "unknown", "reason": "zzz-no-such-literal", "ok": False},
            {"mode": "hinted", "dir": "s2c", "status": "identified", "reason": "", "got": "ikev2", "ok": True}]]
    cl, tot = localise(rows, res, os.path.dirname(os.path.abspath(__file__)))
    assert len(cl) == 1 and cl[0]["lineages"] == ["A"] and cl[0]["sites"] == [], cl
    assert {t["dir"]: t["identified"] for t in tot} == {"c2s": 0, "s2c": 1}
    assert names({"application_protocol": "ntp/4"}) == {"ntp"}
    assert names({"encryption": "openvpn", "evidence": [{"field": "encryption", "value": "openvpn"}]}) == {"openvpn"}
    assert names({"evidence": [["application_protocol", "dns", "wire", "structural"]]}) == {"dns"}
    print("gap_localiser self-test: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
