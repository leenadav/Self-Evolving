"""E19 seeded single-family mutants of ported datagram validators (researcher-supplied operators).

usage: mutate.py list SRC_DIR            -> JSON list of mutants (fam, op, file, offset, old, new, split)
       mutate.py apply SRC_DIR MUT.json  -> writes the mutant into SRC_DIR in place (one mutant)
Operators (one site per family x operator, site = sha256("e19site|fam|op") mod #sites, stable):
  NEG  '==' <-> '!='
  BND  '<' -> '<=', '<=' -> '<', '>' -> '>=', '>=' -> '>'
  CST  decimal integer literal directly beside a relational operator -> literal + 1
Scope: the body text of the family's validator function(s) only. Strings, runes and comments are skipped.
"""
import hashlib, json, pathlib, re, sys

TARGETS = {  # family -> (file, [functions])
    "netflow": ("datagram_services.go", ["netflowDatagram"]),
    "sflow": ("datagram_services.go", ["sflowDatagram"]),
    "stun": ("datagram_services.go", ["stunDatagram"]),
    "dhcp": ("datagram_services.go", ["dhcpDatagram"]),
    "radius": ("datagram_services.go", ["radiusDatagram"]),
    "ssdp": ("datagram_text.go", ["ssdpDatagram"]),
    "sip": ("datagram_text.go", ["sipDatagram"]),
    "tftp": ("datagram_wire.go", ["tftpDatagram", "tftpServer"]),
    "ntp": ("datagram_wire.go", ["ntpDatagram"]),
    "l2tp": ("datagram_wire.go", ["l2tpDatagram", "l2tpWith"]),
    "coap": ("datagram_wire.go", ["coapDatagram"]),
    "rip": ("datagram_wire.go", ["ripDatagram"]),
    "rtcp": ("datagram_wire.go", ["rtcpDatagram"]),
    "lifx-lan": ("datagram_wire.go", ["lifxDatagram"]),
    "tuya-lan": ("datagram_wire.go", ["tuyaDatagram"]),
    "ethernet-ip": ("datagram_wire.go", ["enipDatagram"]),
}
REL = re.compile(r"==|!=|<=|>=|<(?![-<=])|>(?![>=])")


def h(*p):
    return int.from_bytes(hashlib.sha256("|".join(map(str, p)).encode()).digest()[:8], "little")


def split(fam):
    return "dev" if h("e19split", fam) % 3 == 0 else "eval"


def code_mask(src, a, b):
    """True for code characters in src[a:b] (not in strings, runes or comments)."""
    m, i = [True] * (b - a), a
    while i < b:
        c = src[i]
        if src.startswith("//", i):
            j = src.find("\n", i)
        elif src.startswith("/*", i):
            j = src.find("*/", i) + 2
        elif c in "\"'":
            j = i + 1
            while src[j] != c:
                j += 2 if src[j] == "\\" else 1
            j += 1
        elif c == "`":
            j = src.find("`", i + 1) + 1
        else:
            i += 1
            continue
        for k in range(i, min(j, b)):
            m[k - a] = False
        i = j
    return m


def body(src, fn):
    s = src.index("func " + fn + "(")
    i = src.index("{\n", s)  # the signature ends with '{' and a newline
    mask = code_mask(src, i, len(src))
    depth = 0
    for k in range(i, len(src)):
        if not mask[k - i]:
            continue
        depth += {"{": 1, "}": -1}.get(src[k], 0)
        if depth == 0:
            return i, k + 1
    raise ValueError(fn)


def sites(src, fam):
    out = {"NEG": [], "BND": [], "CST": []}
    for fn in TARGETS[fam][1]:
        a, b = body(src, fn)
        mask = code_mask(src, a, b)
        for m in REL.finditer(src, a, b):
            if not mask[m.start() - a] or src[m.start() - 1] in "<>=!:" or src[m.end()] in "<>=-":
                continue
            op = m.group()
            if op in ("==", "!="):
                out["NEG"].append((m.start(), op, "!=" if op == "==" else "=="))
            else:
                out["BND"].append((m.start(), op, {"<": "<=", "<=": "<", ">": ">=", ">=": ">"}[op]))
            for lit in (re.compile(r"\s*(\d+)\b").match(src, m.end()),):
                if lit and mask[lit.start(1) - a] and not src[lit.end(1):lit.end(1) + 1] in ".xX":
                    out["CST"].append((lit.start(1), lit.group(1), str(int(lit.group(1)) + 1)))
    return out


def listing(root):
    muts = []
    for fam, (fn, _) in sorted(TARGETS.items()):
        src = (root / fn).read_text()
        for op, ss in sites(src, fam).items():
            if not ss:
                continue
            off, old, new = ss[h("e19site", fam, op) % len(ss)]
            muts.append({"id": f"{fam}:{op}", "fam": fam, "op": op, "file": fn, "offset": off, "old": old,
                         "new": new, "nsites": len(ss), "split": split(fam),
                         "line": src.count("\n", 0, off) + 1})
    return muts


def apply(root, m):
    p = root / m["file"]
    src = p.read_text()
    o = m["offset"]
    assert src[o:o + len(m["old"])] == m["old"], m
    p.write_text(src[:o] + m["new"] + src[o + len(m["old"]):])


if __name__ == "__main__":
    root = pathlib.Path(sys.argv[2])
    if sys.argv[1] == "list":
        print(json.dumps(listing(root), indent=1))
    else:
        apply(root, json.load(open(sys.argv[3])))
