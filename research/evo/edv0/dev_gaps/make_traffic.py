#!/usr/bin/env python3
"""Development traffic for the three dev knockouts, from the detector's own frozen parity cases (supplied knowledge).

  python3 make_traffic.py CASES_JSON OUTDIR     # CASES_JSON = migration/fixtures/cases.json of protocol-detector 352b00c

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


def rows(cases, src_sha):
    out = []
    for c in cases:
        if c["kind"] not in ("stream", "datagram") or c.get("config") or c.get("hint"):
            continue
        h = hashlib.sha256(c["id"].encode()).hexdigest()
        fam = any(f in c["id"] or f == c.get("label") for f in FAMILIES)
        if not fam and h[0] not in "0123":
            continue
        hexs = c["payload"] if c["kind"] == "datagram" else "".join(c["chunks"])
        if not hexs:
            continue
        out.append({"input_id": "pc-" + h[:12], "transport": "udp" if c["kind"] == "datagram" else "tcp", "hex": hexs,
                    "label": label_of(c), "family_case": fam, "provenance": "supplied",
                    "source": "protocol-detector 352b00c migration/fixtures/cases.json (sha256 %s) id=%s" % (src_sha[:16], c["id"]),
                    "split": "dev" if int(h[-1], 16) % 2 == 0 else "holdout"})
    return out


def main(path, outdir):
    with open(path, "rb") as f:
        raw = f.read()
    rs = rows(json.loads(raw)["cases"], hashlib.sha256(raw).hexdigest())
    os.makedirs(outdir, exist_ok=True)
    for split in ("dev", "holdout"):
        with open(os.path.join(outdir, "traffic_%s.jsonl" % split), "w") as f:
            for r in rs:
                if r["split"] == split:
                    f.write(json.dumps(r, sort_keys=True) + "\n")
    print(json.dumps({s: sum(1 for r in rs if r["split"] == s) for s in ("dev", "holdout")}))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
