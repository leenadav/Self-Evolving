"""Determinism and statelessness check of the isolated-matcher server (PROTOCOL_CHECKER_RULE A1; Engineer item). Not a CI test: it needs the built server.
    python3 selfcheck.py XMATCH_BINARY [N=1000] [SEED=7]
Questions are SYNTHETIC (generated here from a fixed seed: random bytes and a few hand-built headers); no traffic file, no fixture and no family name list of the
reference field is read. The same N questions are asked (1) in order, (2) again in order in a NEW server process, (3) in a shuffled order; the answers must be equal
question by question. Also: the same batch asked after a hostile sequence (long garbage, then valid messages) gives the same answers as asked fresh (no state left).
Prints counts and the shas of the question list and the answers."""
import hashlib
import os
import random
import subprocess
import sys

FAMILIES = [("mqtt", "tcp"), ("postgresql", "tcp"), ("rfb", "tcp"), ("dns", "udp"), ("dns", "tcp"), ("ntp", "udp"), ("snmp", "udp"), ("stun", "udp"), ("tftp", "udp"), ("coap", "udp"), ("bacnet", "udp"), ("rip", "udp")]


def make_questions(n, seed):
    r = random.Random(seed); out = []
    heads = [bytes.fromhex(h) for h in ("101000044d51545404020000", "0000000804d2162f", "524642203030332e3030380a", "000100000001000000000000076578616d706c6503636f6d0000010001",
                                          "1b0004fa00010000000100000000", "3026020100040670756c6c69630a", "2112a442", "000100000a", "400100016162", "810a0010", "0201000000020000")]
    for _ in range(n):
        fam, tr = r.choice(FAMILIES)
        body = bytes(r.randrange(256) for _ in range(r.choice((0, 1, 4, 12, 40, 200))))
        h = r.choice(heads) if r.random() < .6 else b""
        out.append((fam, tr, h + body))
    return out


def ask_all(binary, questions):
    p = subprocess.Popen([binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=1, universal_newlines=True)
    got = []
    for fam, tr, data in questions:
        p.stdin.write("ask %s %s %s\n" % (fam, tr, data.hex())); p.stdin.flush(); got.append(p.stdout.readline().strip())
    p.stdin.close(); p.wait(); p.stdout.close()
    return got


def sha(xs):
    return hashlib.sha256("\n".join(xs).encode()).hexdigest()[:16]


def main():
    binary = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 1000; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 7
    qs = make_questions(n, seed)
    a = ask_all(binary, qs); b = ask_all(binary, qs)
    order = list(range(n)); random.Random(seed + 1).shuffle(order)
    c = ask_all(binary, [qs[i] for i in order]); c2 = [None] * n
    for k, i in enumerate(order):
        c2[i] = c[k]
    hostile = [("mqtt", "tcp", b"\xff" * 5000), ("postgresql", "tcp", b"\x00" * 3000)] * 20
    d = ask_all(binary, hostile + qs)[len(hostile):]
    print("questions", n, "answers 1/0/E:", a.count("1"), a.count("0"), a.count("E"))
    print("same order, new process equal:", a == b)
    print("shuffled order equal:", a == c2)
    print("after a hostile sequence equal (no state left):", a == d)
    print("question list sha", hashlib.sha256(repr(qs).encode()).hexdigest()[:16], "answers sha", sha(a))
    return 0 if (a == b and a == c2 and a == d and a.count("E") < n) else 1


if __name__ == "__main__":
    sys.exit(main())
