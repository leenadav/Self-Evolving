#!/usr/bin/env python3
"""Development traffic for the three dev knockouts, from the detector's own frozen parity cases (supplied knowledge).

  python3 make_traffic.py CASES_JSON OUTDIR [FAMILIES BASE]   # CASES_JSON = migration/fixtures/cases.json of protocol-detector 352b00c
  FAMILIES (comma-separated) and BASE (the commit named in each row's source) default to the first dev set on 352b00c; the
  key holder's blind second dev set uses e.g. "rip,onc-rpc e5c0f90".
  python3 make_traffic.py CASES_JSON OUTDIR FAMILIES BASE by-label
                                                             # also a case whose REFERENCE ANSWER is a dev family, though its id
                                                             # does not name it (e.g. stream/messaging-44-onc-sys-gids is onc-rpc);
                                                             # without it such a case is only in the 1/4 control sample by chance
  python3 make_traffic.py CASES_JSON OUTDIR - BASE all       # every stream/datagram case, no control sampling (dev reach: the
                                                             # 1/4 sample leaves 3/4 of the other families' cases out)
  python3 make_traffic.py CASES_JSON OUTDIR - BASE config-hint
                                                             # OBS-1 step B (opt-in): the stream/datagram cases WITH a hint or
                                                             # a config, as rows carrying replay_options (session options), DEV
                                                             # split only (traffic_config_hint_dev.jsonl); the adapter refuses
                                                             # them unless its replay_options flag is on. Supplied knowledge (R).

Rows: {input_id, transport, hex, label, provenance: "supplied", source, split}
  label   the reference's answer: the application protocol when status is "identified", else "!" + status
  split   "dev" (the loop sees it) or "holdout" (kept for the gate / scoring), by sha256(case id) parity (deterministic)
Included: every stream or datagram case whose id or label names a dev family, plus a fixed control sample of other
families (every case whose sha256(id) starts with 0-3, about 1/4) so that harm and collisions can be measured.
Cases with a non-default config or a hint are left out (the adapter replays with the default config)."""
import hashlib
import json
import os
import sys

FAMILIES = ("tplink-smarthome", "lifx-lan", "tacacs-plus")


def label_of(c):
    obs = c["expected"].get("observation") if c["kind"] == "datagram" else c["expected"].get("final")
    if not obs:
        return "!none"
    return obs["application_protocol"] if obs.get("status") == "identified" and obs.get("application_protocol") else "!" + str(obs.get("status"))


def rows(cases, src_sha, families=FAMILIES, base="352b00c", by_label=False, every=False):
    out = []
    for c in cases:
        if c["kind"] not in ("stream", "datagram") or c.get("config") or c.get("hint"):
            continue
        h = hashlib.sha256(c["id"].encode()).hexdigest()
        fam = every or any(f in c["id"] or f == c.get("label") or (by_label and f == label_of(c)) for f in families)
        if not fam and h[0] not in "0123":
            continue
        hexs = c["payload"] if c["kind"] == "datagram" else "".join(c["chunks"])
        if not hexs:
            continue
        out.append({"input_id": "pc-" + h[:12], "transport": "udp" if c["kind"] == "datagram" else "tcp", "hex": hexs,
                    "label": label_of(c), "family_case": fam, "provenance": "supplied",
                    "source": "protocol-detector %s migration/fixtures/cases.json (sha256 %s) id=%s" % (base, src_sha[:16], c["id"]),
                    "split": "dev" if int(h[-1], 16) % 2 == 0 else "holdout"})
    return out


SESSION_CONFIG = ("fingerprints", "certificates", "heuristics", "continuation")   # stream/datagram config keys a session case takes


def replay_options(c):
    """The session options that replay case c's hint and config, or None when its config has a key a session cannot take."""
    cfg = c.get("config") or {}
    if any(k not in SESSION_CONFIG for k in cfg):
        return None
    opts = dict(cfg)
    if c.get("hint"):
        opts["tcp_hint" if c["kind"] == "stream" else "udp_hint"] = c["hint"]
    return opts


def config_hint_rows(cases, src_sha, base):
    """Dev-split rows for the config/hint stream and datagram cases (same id, label and split rule as rows()). Returns
    (dev rows, counts): the holdout split is counted, never written."""
    out, n = [], {"config_hint_cases": 0, "not_a_session_option": 0, "empty": 0, "dev": 0, "holdout_not_written": 0}
    for c in cases:
        if c["kind"] not in ("stream", "datagram") or not (c.get("config") or c.get("hint")):
            continue
        n["config_hint_cases"] += 1
        opts = replay_options(c)
        if opts is None:
            n["not_a_session_option"] += 1
            continue
        hexs = c["payload"] if c["kind"] == "datagram" else "".join(c["chunks"])
        if not hexs:
            n["empty"] += 1
            continue
        h = hashlib.sha256(c["id"].encode()).hexdigest()
        if int(h[-1], 16) % 2 != 0:
            n["holdout_not_written"] += 1
            continue
        n["dev"] += 1
        out.append({"input_id": "pc-" + h[:12], "transport": "udp" if c["kind"] == "datagram" else "tcp", "hex": hexs,
                    "label": label_of(c), "family_case": True, "provenance": "supplied", "replay_options": opts,
                    "knowledge": "R, supplied (frozen config/hint parity case)",
                    "source": "protocol-detector %s migration/fixtures/cases.json (sha256 %s) id=%s" % (base, src_sha[:16], c["id"]),
                    "split": "dev"})
    return out, n


def main_config_hint(path, outdir, base):
    with open(path, "rb") as f:
        raw = f.read()
    rs, n = config_hint_rows(json.loads(raw)["cases"], hashlib.sha256(raw).hexdigest(), base)
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "traffic_config_hint_dev.jsonl"), "w") as f:
        for r in rs:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    print(json.dumps(n, sort_keys=True))


def main(path, outdir, families=FAMILIES, base="352b00c", by_label=False, every=False):
    with open(path, "rb") as f:
        raw = f.read()
    rs = rows(json.loads(raw)["cases"], hashlib.sha256(raw).hexdigest(), families, base, by_label, every)
    os.makedirs(outdir, exist_ok=True)
    for split in ("dev", "holdout"):
        with open(os.path.join(outdir, "traffic_%s.jsonl" % split), "w") as f:
            for r in rs:
                if r["split"] == split:
                    f.write(json.dumps(r, sort_keys=True) + "\n")
    print(json.dumps({s: sum(1 for r in rs if r["split"] == s) for s in ("dev", "holdout")}))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 5, 6) or (len(sys.argv) == 6 and sys.argv[5] not in ("by-label", "all", "config-hint")):
        sys.exit(__doc__)
    if len(sys.argv) == 6 and sys.argv[5] == "config-hint":
        main_config_hint(sys.argv[1], sys.argv[2], sys.argv[4])
    elif len(sys.argv) == 6 and sys.argv[5] == "all":
        main(sys.argv[1], sys.argv[2], (), sys.argv[4], every=True)
    elif len(sys.argv) >= 5:
        main(sys.argv[1], sys.argv[2], tuple(sys.argv[3].split(",")), sys.argv[4], len(sys.argv) == 6)
    else:
        main(sys.argv[1], sys.argv[2])
