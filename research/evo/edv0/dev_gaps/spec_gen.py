#!/usr/bin/env python3
"""A small spec-derived generator for the three dev families (supplied knowledge: published header layouts).
The parity cases hold too few positives (lifx-lan has 6 in the dev split), so the triage floor of 8 would call the
gaps thin. Every generated input is kept ONLY if the unmodified base detector (352b00c) identifies it as the family:
the base detector is the reference for a knockout. Deterministic (seeded).

  python3 spec_gen.py cases OUT_CASES_JSON          write candidate inputs in the cases.json shape (for `protodetect replay`)
  python3 spec_gen.py keep OUT_CASES_JSON RESULTS_JSON TRAFFIC_DIR   keep the base-identified ones and append rows

Layouts used (from the public specifications, not from the detector's code paths):
  lifx-lan          LIFX LAN protocol header: 36 bytes, size le16, protocol 1024 | addressable | tagged, source, target,
                    reserved, ack/res flags, sequence, type le16, reserved; payload sized per message type
  tplink-smarthome  Kasa UDP: JSON of module objects under the XOR autokey 171
  tacacs-plus       RFC 8907 header: version 0xc0/0xc1, type 1..3, seq 1, flags (0x01 unencrypted, 0x04 single-connect),
                    session id, body length; obfuscated (flags 0) bodies of random length"""
import hashlib
import json
import os
import random
import sys

LIFX = [(2, 0), (3, 5), (14, 0), (15, 20), (16, 0), (17, 14), (20, 0), (21, 2), (22, 2), (23, 0), (25, 32), (32, 0), (33, 12),
        (34, 0), (35, 24), (45, 0), (48, 0), (51, 0), (58, 64), (101, 0), (102, 13), (107, 52), (116, 0), (117, 6), (118, 2)]
KASA = [{"system": {"get_sysinfo": {}}}, {"emeter": {"get_realtime": {}}}, {"time": {"get_time": {}}},
        {"system": {"set_relay_state": {"state": 1}}}, {"schedule": {"get_rules": {}}}, {"cnCloud": {"get_info": {}}},
        {"netif": {"get_scaninfo": {"refresh": 0}}}, {"system": {"get_sysinfo": {}}, "emeter": {"get_realtime": {}}},
        {"smartlife.iot.smartbulb.lightingservice": {"get_light_state": {}}}, {"count_down": {"get_rules": {}}},
        {"anti_theft": {"get_rules": {}}}, {"smartlife.iot.dimmer": {"get_dimmer_parameters": {}}},
        {"smartlife.iot.common.emeter": {"get_realtime": {}}}, {"context": {"source": "abc"}, "system": {"get_sysinfo": {}}}]


def lifx(r):
    out = []
    for t, size in LIFX:
        for tagged in (0, 1):
            h = bytearray(36)
            h[0:2] = (36 + size).to_bytes(2, "little")
            h[2:4] = (1024 | 0x1000 | (0x2000 if tagged else 0)).to_bytes(2, "little")
            h[4:8] = bytes(r.randrange(256) for _ in range(4))
            if not tagged:
                h[8:14] = bytes(r.randrange(256) for _ in range(6))
            h[22] = r.choice([0, 1, 2])
            h[23] = r.randrange(256)
            h[32:34] = t.to_bytes(2, "little")
            out.append(("udp", bytes(h) + bytes(r.randrange(256) for _ in range(size))))
    return out


def kasa_enc(text):
    key, out = 171, bytearray()
    for b in text.encode():
        c = b ^ key
        out.append(c)
        key = c
    return bytes(out)


def kasa(r):
    return [("udp", kasa_enc(json.dumps(m))) for m in KASA] + [("udp", kasa_enc(json.dumps(m, separators=(",", ":")))) for m in KASA]


def tacacs(r):
    out = []
    for ver in (0xc0, 0xc1):
        for typ in (1, 2, 3):
            for flags in (0x00, 0x04):
                for _ in range(2):
                    n = r.randrange(8, 64)
                    h = bytes([ver, typ, 1, flags]) + bytes(r.randrange(256) for _ in range(4)) + n.to_bytes(4, "big")
                    out.append(("tcp", h + bytes(r.randrange(256) for _ in range(n))))
    return out


GENS = {"lifx-lan": lifx, "tplink-smarthome": kasa, "tacacs-plus": tacacs}


def cases():
    r = random.Random("edv0-dev-spec-gen-1")
    out = []
    for fam, g in sorted(GENS.items()):
        for i, (tr, b) in enumerate(g(r)):
            cid = "gen/%s/%03d" % (fam, i)
            c = {"id": cid, "kind": "datagram" if tr == "udp" else "stream", "label": fam, "hint": None, "config": {}, "expected": {}}
            if tr == "udp":
                c["payload"] = b.hex()
            else:
                c["chunks"], c["end"] = [b.hex()], None
            out.append(c)
    return out


def main(a):
    if a[0] == "cases":
        with open(a[1], "w") as f:
            json.dump({"schema": 1, "reference": {}, "cases": cases()}, f)
        return
    with open(a[1]) as f:
        cs = json.load(f)["cases"]
    with open(a[2]) as f:
        res = json.load(f)["results"]
    kept = {}
    for c in cs:
        s = json.dumps(res.get(c["id"], {}))
        if '"application_protocol": "%s"' % c["label"] in s and '"status": "identified"' in s:
            h = hashlib.sha256(c["id"].encode()).hexdigest()
            row = {"input_id": "sg-" + h[:12], "transport": "udp" if c["kind"] == "datagram" else "tcp",
                   "hex": c.get("payload") or "".join(c["chunks"]), "label": c["label"], "family_case": True,
                   "provenance": "supplied", "source": "spec_gen.py %s, identified by the base detector 352b00c" % c["id"],
                   "split": "dev" if int(h[-1], 16) % 2 == 0 else "holdout"}
            kept.setdefault(row["split"], []).append(row)
    for split, rows in kept.items():
        with open(os.path.join(a[3], "traffic_%s.jsonl" % split), "a") as f:
            for row in rows:
                f.write(json.dumps(row, sort_keys=True) + "\n")
    print(json.dumps({"generated": len(cs), "kept": {k: len(v) for k, v in kept.items()}}))


if __name__ == "__main__":
    if not sys.argv[1:] or sys.argv[1] not in ("cases", "keep"):
        sys.exit(__doc__)
    main(sys.argv[1:])
