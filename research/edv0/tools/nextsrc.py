#!/usr/bin/env python3
"""NEXTSRC-1: a reusable third-party-implementation loopback source with a built-in step-0 gate (dev only).

Turns the DATA-2 route into one tool. A SPEC (custody; ledgered by sha) lists implementations and their operations. `run`
executes every operation once, inside a network namespace with loopback only and project paths masked, against a sink, and
records the first client payload of each flow. `gate` takes those rows plus the existing rows and applies, in order: the K1
triple rule against existing rows (D1 byte copy, D2 edit distance < 3), the independent-group count, the per-family gate (>= 3 new
groups), the pooled feasibility stop (P), and the D3 MEMORISE-NN pin (1-NN label, no distance cap, Levenshtein on the first client
payload, ties are a hit if any tied row has the own label, a group is hit only if all its rows are hit). It prints counts only.

The code holds no family name, no constant of any protocol and no implementation name: families are opaque tokens given in the
inputs. The spec, the rows, the existing rows and the label map stay in custody; only counts and shas leave. No capture, no
network beyond loopback, no spend. It runs the 22 dev families only: it refuses a spec whose `scope` is not "dev".
Python 3.9, standard library only.

  nextsrc.py spec-sha SPEC                      sha256 of the spec and per-implementation operation-list shas (for the ledger)
  nextsrc.py run SPEC --out ROWS [--limit N]    run the flows (Linux, needs unshare -n -m, usually root); one run per operation.
                                                Refuses: an empty `mask`, or a namespace that cannot be set up (nothing is run). Inside
                                                the namespace the runner refuses to run an op if any interface other than lo exists.
                                                The run output carries the mask list sha256 for the ledger.
  nextsrc.py gate ROWS --existing FILE [--existing FILE ...] --label-map MAP [--kh FILE] [--out-iv TOKENS] [--json]
  nextsrc.py --self-test

SPEC (JSON): {"scope": "dev", "python": INTERPRETER, "mask": [PATHS to hide], "limit": 20,
              "impls": [{"token": T, "family": F, "transport": "tcp"|"udp", "port": null|N,
                         "ops": [{"op": NAME, "code": SOURCE}]}]}
  The op code runs with HOST and PORT defined and asyncio available; it must use only the implementation's documented API.
"payload_hex" is every byte the client sends to the sink until 0.8 s of silence (TCP) or the first datagram (UDP), one operation per
flow; a client that waits for a server banner sends nothing and is counted as "no client payload", never worked around. This is the
same runner as DATA-2 step 0, so the DATA-2 rows were produced the same way. Triples are (implementation token, operation); each
operation is one message, so there is no message-type part.
Groups are built per family. The gate prints `cross_family_close_pairs` (pairs of rows of different families at edit distance <= 2);
in the DATA-2 step 0 it is 0, so merging across families changes nothing there; a non-zero value must be handled by the reviewer.
The gate is G5 partial: it prints D1-D3 and the pooled stop only. The exact upper 95% Clopper-Pearson bound, the row-level MEMORISE-NN
recall with the group-size distribution (M2), the slot-projected D2/D3 (M3) and the D4 histogram are computed by the KH; the output
says so ("g5") and its best outcome reads "D1-D3 pass (G5 partial)".
ROWS (JSONL): one line per flow: token, family, op, idx, transport, payload_hex, err, client_done, source, spec_sha256.
  source is always "third-party-loopback". Rows are labelled by their source and never by a seed or by the detector.
EXISTING (JSONL): {"hex": ..., "label": ...} rows of any label (training and holdout). MAP (JSON): {family token: existing label}.
KH (text or JSONL): hex payloads of generator output in custody, unlabelled, used as D1/D2 reference rows only.
OUT-IV (JSON list or lines): implementation tokens that are OUT as a validation source (their flows are development-only).
"""
import argparse
import collections
import hashlib
import json
import os
import subprocess
import sys
import tempfile

SOURCE = "third-party-loopback"
D3_BAR = 0.50
GROUP_GATE = 3
P_CANNOT_DECIDE = 6
P_UNDERPOWERED = 12
G5_NOTE = ("G5 partial: D1-D3 and the pooled stop only. Not computed here (KH computes them): exact upper 95% Clopper-Pearson bound, "
           "row-level MEMORISE-NN recall with the group-size distribution (M2), slot-projected D2/D3 (M3), the D4 histogram")


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- distances
def lev_bounded(a, b, cap):
    """Levenshtein distance of a and b, or cap + 1 as soon as it must exceed cap."""
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        lo = i
        for j, y in enumerate(b, 1):
            v = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y))
            cur[j] = v
            if v < lo:
                lo = v
        if lo > cap:
            return cap + 1
        prev = cur
    return prev[-1]


def near(b, refs, k=2):
    """(byte copy, edit distance <= k) of b against an iterable of byte strings."""
    copy = False
    close = False
    for r in refs:
        if r == b:
            copy = True
            close = True
            break
        if not close and lev_bounded(b, r, k) <= k:
            close = True
    return copy, close


def nearest(b, refs):
    """(minimum distance, set of labels at that distance) over (bytes, label) pairs. No cap."""
    best = None
    labs = set()
    for r, lab in refs:
        cap = best if best is not None else max(len(b), len(r))
        d = lev_bounded(b, r, cap)
        if best is None or d < best:
            best, labs = d, {lab}
        elif d == best:
            labs.add(lab)
    return best, labs


# ---------------------------------------------------------------- spec
def load_spec(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    spec = json.loads(raw)
    if spec.get("scope") != "dev":
        raise SystemExit("refused: spec scope must be 'dev' (the 22 dev families only)")
    toks = [i["token"] for i in spec["impls"]]
    if len(toks) != len(set(toks)):
        raise SystemExit("refused: duplicate implementation token")
    return spec, sha(raw)


def oplist_sha(impl):
    return sha(json.dumps([[o["op"], o["code"]] for o in impl["ops"]], sort_keys=True).encode())


# ---------------------------------------------------------------- run (one operation, in a sandbox)
_RUN_OP = r'''
import json, socket, sys, threading, asyncio, os, fcntl, struct
spec = json.loads(sys.argv[1])
s0 = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
try:
    fl = struct.unpack('16sH14s', fcntl.ioctl(s0, 0x8913, struct.pack('16sH14s', b'lo', 0, b'')))[1]
    fcntl.ioctl(s0, 0x8914, struct.pack('16sH14s', b'lo', fl | 1, b''))
except OSError:
    pass            # not permitted outside a fresh namespace; the host loopback is already up
tr, fixed, code = spec["transport"], spec.get("port"), spec["code"]
rec = {"payload_hex": "", "err": None}
if spec.get("isolated", True):
    ifs = [l.split(":")[0].strip() for l in open("/proc/net/dev").read().splitlines()[2:] if ":" in l]
    if [i for i in ifs if i != "lo"]:
        print(json.dumps({"payload_hex": "", "err": "not_isolated"})); sys.stdout.flush(); os._exit(0)
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM if tr == "udp" else socket.SOCK_STREAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock.bind(("127.0.0.1", fixed or 0))
HOST, PORT = "127.0.0.1", sock.getsockname()[1]
buf = bytearray()
def sink():
    try:
        if tr == "udp":
            sock.settimeout(8); d, _ = sock.recvfrom(65535); buf.extend(d)
        else:
            sock.listen(4); sock.settimeout(8); c, _ = sock.accept(); c.settimeout(0.8)
            while True:
                try:
                    d = c.recv(65535)
                except socket.timeout:
                    break
                if not d:
                    break
                buf.extend(d)
    except Exception as e:
        rec["sink_err"] = type(e).__name__
t = threading.Thread(target=sink, daemon=True); t.start()
def client():
    try:
        exec(compile(code, "op", "exec"), {"HOST": HOST, "PORT": PORT, "asyncio": asyncio, "__name__": "op"})
    except BaseException as e:
        rec["err"] = type(e).__name__
c = threading.Thread(target=client, daemon=True); c.start()
c.join(7.0); t.join(2.0)
rec["payload_hex"] = bytes(buf).hex(); rec["client_done"] = not c.is_alive()
print(json.dumps(rec)); sys.stdout.flush(); os._exit(0)
'''


def sandbox_cmd(spec, runner, arg):
    masks = " ".join(json.dumps(m) for m in spec.get("mask", []))
    inner = ('for d in %s; do [ -d "$d" ] && mount -t tmpfs none "$d"; done; exec "$@"' % masks) if masks else 'exec "$@"'
    return ["unshare", "-n", "-m", "sh", "-c", inner, "sh", spec["python"], runner, arg]


def mask_sha(spec):
    return sha(json.dumps(sorted(spec.get("mask", []))).encode())


def netns_available():
    try:
        return subprocess.run(["unshare", "-n", "-m", "true"], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def run_flows(spec, spec_sha, limit, wrap, isolated=True):
    """Run each operation once. wrap(spec, runner, arg) builds the command; production passes sandbox_cmd (a netns plus masks)."""
    with tempfile.TemporaryDirectory() as td:
        runner = os.path.join(td, "run_op.py")
        with open(runner, "w") as f:
            f.write(_RUN_OP)
        rows = []
        for impl in spec["impls"]:
            for idx, op in enumerate(impl["ops"][:limit]):          # list order, no wrapping
                arg = json.dumps({"transport": impl["transport"], "port": impl.get("port"), "code": op["code"], "isolated": isolated})
                try:
                    r = subprocess.run(wrap(spec, runner, arg), capture_output=True, text=True, timeout=40)
                    rec = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {"payload_hex": "", "err": "norun"}
                except Exception as e:                               # a failed run is recorded, never retried
                    rec = {"payload_hex": "", "err": "harness:" + type(e).__name__}
                rec.update({"token": impl["token"], "family": impl["family"], "op": op["op"], "idx": idx,
                            "transport": impl["transport"], "source": SOURCE, "spec_sha256": spec_sha})
                rows.append(rec)
    return rows


def cmd_run(args):
    spec, spec_sha = load_spec(args.spec)
    if not spec.get("mask"):
        raise SystemExit("refused: the spec needs a non-empty 'mask' (project and custody paths hidden inside the sandbox)")
    if not netns_available():
        raise SystemExit("refused: a network and mount namespace cannot be set up here (unshare -n -m); nothing was run")
    limit = args.limit or spec.get("limit", 20)
    rows = run_flows(spec, spec_sha, limit, sandbox_cmd, isolated=True)
    with open(args.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    print(json.dumps({"flows": len(rows), "with_payload": sum(1 for r in rows if r["payload_hex"]),
                      "not_isolated": sum(1 for r in rows if r.get("err") == "not_isolated"),
                      "spec_sha256": spec_sha, "mask_list_sha256": mask_sha(spec)}))


# ---------------------------------------------------------------- gate
def read_jsonl(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def read_hexes(path):
    out = []
    for l in open(path):  # noqa: SIM115
        l = l.strip()
        if not l:
            continue
        if l.startswith("{"):
            l = json.loads(l).get("hex", "")
        if l:
            out.append(bytes.fromhex(l))
    return out


def gate(rows, existing, label_map, kh=(), out_iv=()):
    """rows: dicts with token, family, op, payload_hex. existing: [(bytes, label)]. kh: [bytes]. Returns the counts dict."""
    out_iv = set(out_iv)
    ex_bytes = [b for b, _ in existing]
    pay = []
    for r in rows:
        r = dict(r)
        r["b"] = bytes.fromhex(r["payload_hex"]) if r.get("payload_hex") else b""
        if r["b"]:
            r["d1"], r["d2"] = near(r["b"], ex_bytes)
            r["k1"], r["k2"] = near(r["b"], kh) if kh else (False, False)
        pay.append(r)
    used = {(r["token"], r["op"]) for r in pay if r["b"] and r["d2"]}          # K1: one hit makes the triple used
    fams = sorted({r["family"] for r in rows})
    res, groups_new = {}, []
    for fam in fams:
        allr = [r for r in pay if r["family"] == fam]
        fr = [r for r in allr if r["b"]]
        st = collections.Counter({k: 0 for k in ("new_groups", "d3_groups", "d3_hit_groups", "not_new_K1_used", "not_new_out_iv_dev_only", "not_new_kh_generator")})
        st["flows"] = len(allr)
        st["no_client_payload"] = len(allr) - len(fr)
        st["implementations"] = len({r["token"] for r in allr})
        st["implementations_out_iv"] = len({r["token"] for r in allr if r["token"] in out_iv})
        st["triples"] = len({(r["token"], r["op"]) for r in fr})
        st["triples_lost_K1"] = len({(r["token"], r["op"]) for r in fr} & used)
        unused = {(r["token"], r["op"]) for r in fr} - used
        st["unused_triples"] = len(unused)
        st["unused_triples_usable"] = len({t for t in unused if t[0] not in out_iv})
        uniq = sorted({r["b"] for r in fr})
        par = {p: p for p in uniq}

        def find(x):
            while par[x] != x:
                par[x] = par[par[x]]
                x = par[x]
            return x
        for i, p in enumerate(uniq):
            for q in uniq[i + 1:]:
                if lev_bounded(p, q, 2) <= 2:
                    par[find(p)] = find(q)
        comp = collections.defaultdict(list)
        for r in fr:
            comp[find(r["b"])].append(r)
        st["groups_all"] = len(comp)
        for rs in comp.values():
            if any((r["token"], r["op"]) in used for r in rs):
                st["not_new_K1_used"] += 1
            elif any(r["token"] in out_iv for r in rs):
                st["not_new_out_iv_dev_only"] += 1
            elif any(r["k2"] for r in rs):
                st["not_new_kh_generator"] += 1
            else:
                st["new_groups"] += 1
                groups_new.append((fam, rs))
        res[fam] = st
    # D3, as pinned: reference = existing (labelled) + KH rows (unlabelled, never a hit) + rows of every OTHER new group (labelled by family)
    own = {f: label_map[f] for f in fams}
    for gi, (fam, rs) in enumerate(groups_new):
        refs = [(b, lab) for b, lab in existing] + [(b, None) for b in kh]
        refs += [(r["b"], own[f2]) for gj, (f2, rs2) in enumerate(groups_new) if gj != gi for r in rs2]
        hit = all(own[fam] in nearest(r["b"], refs)[1] for r in rs)
        res[fam]["d3_hit_groups"] += hit
        res[fam]["d3_groups"] += 1
    n = sum(s["d3_groups"] for s in res.values())
    h = sum(s["d3_hit_groups"] for s in res.values())
    pooled = (h / n) if n else None
    cross = 0                                   # groups are built per family; this makes a cross-family close pair visible
    pays = [(r["family"], r["b"]) for r in pay if r["b"]]
    for i, (f1, b1) in enumerate(pays):
        for f2, b2 in pays[i + 1:]:
            cross += f1 != f2 and lev_bounded(b1, b2, 2) <= 2
    out = {"g5": G5_NOTE, "cross_family_close_pairs": cross, "per_family": {f: dict(s) for f, s in res.items()}, "d3_pooled_hits": h, "d3_pooled_groups": n, "d3_pooled_recall": pooled}
    if n and pooled > D3_BAR:
        out["outcome"] = "not independent by D3"
        out["passing_families"], out["P"] = [], 0
        return out
    keep = []
    for f, s in res.items():
        d3_fail = s["d3_groups"] >= GROUP_GATE and s["d3_hit_groups"] / s["d3_groups"] > D3_BAR
        s["d3_family_fail"] = bool(d3_fail)
        if s["new_groups"] >= GROUP_GATE and not d3_fail:
            keep.append(f)
    P = sum(res[f]["unused_triples_usable"] for f in keep) / 2.0
    out["passing_families"], out["P"] = sorted(keep), P
    out["outcome"] = ("cannot decide" if P < P_CANNOT_DECIDE else "likely underpowered" if P < P_UNDERPOWERED else "D1-D3 pass (G5 partial)")
    return out


def cmd_gate(args):
    rows = read_jsonl(args.rows)
    existing = []
    for p in args.existing:
        existing += [(bytes.fromhex(r["hex"]), r["label"]) for r in read_jsonl(p)]
    kh = read_hexes(args.kh) if args.kh else []
    iv = []
    if args.out_iv:
        t = open(args.out_iv).read().strip()
        iv = json.loads(t) if t.startswith("[") else [x for x in t.split() if x]
    out = gate(rows, existing, json.load(open(args.label_map)), kh, iv)
    out["rows_sha256"] = sha(open(args.rows, "rb").read())
    print(json.dumps(out, sort_keys=True, indent=1 if args.json else None))
    return 0


def cmd_spec_sha(args):
    spec, s = load_spec(args.spec)
    print(json.dumps({"spec_sha256": s, "impls": [{"token": i["token"], "family": i["family"], "ops": len(i["ops"]),
                                                    "oplist_sha8": oplist_sha(i)[:8]} for i in spec["impls"]]}, sort_keys=True))


# ---------------------------------------------------------------- self-test
def self_test():
    assert lev_bounded(b"abc", b"abc", 2) == 0 and lev_bounded(b"abc", b"abd", 2) == 1 and lev_bounded(b"abc", b"xyz", 2) == 3
    assert near(b"abc", [b"abc"]) == (True, True) and near(b"abcd", [b"abxd"]) == (False, True) and near(b"aaaa", [b"zzzz"]) == (False, False)
    d, labs = nearest(b"abc", [(b"abd", "x"), (b"abe", "y"), (b"zzz", "z")])
    assert d == 1 and labs == {"x", "y"}
    ex = [(b"\x01\x01\x01\x01\x01\x01", "L0"), (b"\x02" * 8, "L1")]
    mk = lambda t, f, o, p: {"token": t, "family": f, "op": o, "payload_hex": p.hex()}
    rows = [mk("a", "F1", "o1", b"\x01\x01\x01\x01\x01\x01"),                      # byte copy: triple used (K1)
            mk("a", "F1", "o2", b"\x09" * 10), mk("b", "F1", "o1", b"\x0a" * 12), mk("b", "F1", "o2", b"\x0b" * 14),
            mk("c", "F2", "o1", b"\x03" * 9), mk("c", "F2", "o2", b"")]
    r = gate(rows, ex, {"F1": "L0", "F2": "L1"})
    f1, f2 = r["per_family"]["F1"], r["per_family"]["F2"]
    assert f1["triples_lost_K1"] == 1 and f1["new_groups"] == 3 and f1["not_new_K1_used"] == 1, f1
    assert f2["no_client_payload"] == 1 and f2["new_groups"] == 1
    assert r["outcome"] in ("not independent by D3", "cannot decide"), r["outcome"]
    # out_iv implementations are never new groups
    r2 = gate(rows, ex, {"F1": "L0", "F2": "L1"}, out_iv=["b"])
    assert r2["per_family"]["F1"]["new_groups"] == 1 and r2["per_family"]["F1"]["not_new_out_iv_dev_only"] == 2
    # KH generator rows only lower D3 hits, never count as a hit
    r3 = gate(rows, ex, {"F1": "L0", "F2": "L1"}, kh=[b"\x09" * 10])
    assert r3["per_family"]["F1"]["not_new_kh_generator"] == 1
    # a spec outside the dev scope is refused
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "s.json")
        with open(p, "w") as fh:
            fh.write(json.dumps({"scope": "reserve", "impls": []}))
        try:
            load_spec(p)
            raise AssertionError("scope check")
        except SystemExit:
            pass
        with open(p, "w") as fh:
            fh.write(json.dumps({"scope": "dev", "python": "python3", "impls": [{"token": "t", "family": "F", "transport": "tcp", "ops": [{"op": "o", "code": "x=1"}]}]}))
        s, h = load_spec(p)
        assert len(h) == 64 and len(oplist_sha(s["impls"][0])) == 64
    print("nextsrc self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("spec-sha"); p.add_argument("spec")
    p = sub.add_parser("run"); p.add_argument("spec"); p.add_argument("--out", required=True); p.add_argument("--limit", type=int)
    p = sub.add_parser("gate"); p.add_argument("rows"); p.add_argument("--existing", action="append", required=True)
    p.add_argument("--label-map", required=True); p.add_argument("--kh"); p.add_argument("--out-iv"); p.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if a.cmd == "spec-sha":
        return cmd_spec_sha(a) or 0
    if a.cmd == "run":
        return cmd_run(a) or 0
    if a.cmd == "gate":
        return cmd_gate(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
