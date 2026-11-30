#!/usr/bin/env python3
"""The three DEVELOPMENT knockouts (the key holder's dev set, relayed by the PI on 30 Nov 18:43Z) against protocol-detector 352b00c.
Public by design; disjoint from E2E-1 per the key holder. Each one is a single exact replacement that must occur once.

  python3 knockouts.py apply TREE KO-ID     apply one knockout to an extracted tree (git archive 352b00c)
  python3 knockouts.py list
  python3 knockouts.py --self-test
A knockout that does not apply cleanly is an error (replace it, never patch it)."""
import json
import os
import sys

KNOCKOUTS = {
    "ko-tplink": {"family": "tplink-smarthome", "type": "missing_family", "transport": "udp",
                  "file": "go/internal/protocols/framed/kasa.go",
                  "old": 'func init() { datagramValidators["tplink-smarthome"] = kasaDatagram }\n',
                  "new": ""},
    "ko-lifx": {"family": "lifx-lan", "type": "over_strict_bound", "transport": "udp",
                "file": "go/internal/protocols/framed/datagram_wire.go",
                "old": "\tif len(data) < 36 {\n\t\treturn nil, parsing.Malformed(\"LIFX LAN header requires 36 bytes\")",
                "new": "\tif len(data) < 37 {\n\t\treturn nil, parsing.Malformed(\"LIFX LAN header requires 36 bytes\")"},
    "ko-tacacs": {"family": "tacacs-plus", "type": "dispatch_drop", "transport": "tcp",
                  "file": "go/internal/protocols/framed/sessions.go",
                  "old": "\t\t\tif h[0] != 0xc0 && h[0] != 0xc1 {\n",
                  "new": "\t\t\tif h[0] != 0xc0 {\n"},
}


def apply(tree, ko):
    k = KNOCKOUTS[ko]
    p = os.path.join(tree, k["file"])
    with open(p) as f:
        s = f.read()
    if s.count(k["old"]) != 1:
        raise SystemExit("%s: the knockout text occurs %d times in %s; replace the knockout, never patch it" % (ko, s.count(k["old"]), k["file"]))
    with open(p, "w") as f:
        f.write(s.replace(k["old"], k["new"]))
    return k


def self_test():
    for ko, k in KNOCKOUTS.items():
        assert k["old"] != k["new"] and k["file"].startswith("go/internal/") and k["transport"] in ("tcp", "udp"), ko
    print("knockouts self-test ok (%d)" % len(KNOCKOUTS))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--self-test"]:
        self_test()
    elif a == ["list"]:
        print(json.dumps(KNOCKOUTS, indent=1, sort_keys=True))
    elif len(a) == 3 and a[0] == "apply":
        print(json.dumps(apply(a[1], a[2])["family"]))
    else:
        sys.exit(__doc__)
