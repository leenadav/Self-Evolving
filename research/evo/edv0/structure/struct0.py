"""STRUCT-0 (DESIGN_STRUCT0.md rev 1): structure acquisition from labelled dev flows. Dev-only, opt-in, record-only, R.

Given the rows of ONE dev traffic file and a target label T, infers the structure of T's first client message (stable byte
positions with value clusters, length fields, length range, ASCII prefix) and a greedy conjunction of those predicates that keeps
every positive and removes negatives. Writes schema "structure/1". Reads only transport, hex, records and label of each row (not
even input_id); knows no family, port or spec. Targets must be on a declared list of burned labels (--targets FILE); every other
label is used as a negative only. Python 3.9, standard library only.

  python3 -B research/evo/edv0/structure/struct0.py --traffic <dev.jsonl> --targets burned.json --target T --out out.json
  python3 -B research/evo/edv0/structure/struct0.py --traffic <dev.jsonl> --targets burned.json --all-labels --out-dir DIR
  python3 -B research/evo/edv0/structure/struct0.py --self-test"""
import argparse
import hashlib
import json
import os
import re
import sys

SCHEMA = "structure/1"
SOURCE = "struct0: labelled dev flows of the target label"
# Fixed in DESIGN_STRUCT0.md section 3 before any committed result.
MIN_POS = 4
MAX_OFFSET = 64
ENUM_MAX, ENUM_MIN_COUNT = 4, 2
LF_MAX_OFFSET, LF_WIDTHS, LF_ADJ = 16, (1, 2, 4), (-4, 64)
LF_MIN_LENGTHS = 3
LEN_VALUES_MAX = 8
ASCII_SHARE = 0.9
FOLDS = 5
KEEP_KEYS = ("transport", "hex", "records", "label")
REFUSED = ("_h.jsonl", "holdout", "task_source_sealed_7c3e", "m5_selection_sealed_2b9d", "baseline_prompts_fadbd58b34ae",
           "/srv/edv0", "research/evo/gate", "e2e1_hidden", "keyholder", "custody",
           # dev sets under key-holder custody, and files that hold the unburned pool (CF and red team, 14 Dec)
           "dev_knockouts_3", "dev_knockouts_4", "dev_knockouts_5", "dk3", "dk4", "dk5", "DK5",
           "dev_traffic_full", "cases.json", "catalog")
# sha256 of the declared burned target list (/mnt/project-files/edv0/structure/burned_targets.json; PI 14 Dec 16:52Z: the 3 public
# dev set 1 labels). The CLI refuses a --targets file with any other digest unless --targets-sha overrides it for a test.
BURNED_TARGETS_SHA256 = "4fd922e578e4b25b98616f9bdc223d81436f0db6702c59fc5966a1acf0489774"
LABEL_SPLIT_SALT = "struct0-labels-v1:"   # DESIGN section 3a: construction vs decision labels, fixed 14 Dec before rev 2
PERMUTE_SEED = "struct0-permuted-control-v1"
KIND_ORDER = {"length_field": 0, "const": 1, "enum": 2, "prefix": 3, "transform_valid": 4, "js": 4, "len_min": 5, "len_max": 5,
              "transport": 6}
# Transform-validator atoms (TRANSFORM_ATOMS_DESIGN.md, CF-accepted 14 Dec; menu frozen in transform_menu.json, sha below). Off unless
# OPTIONS["transforms"] is set (CLI --transforms). Every result that uses them is reported as "designer-knowledge menu, not discovered".
TRANSFORM_MENU_SHA256 = "a2fe8e2a3e7d1ab439b7b889f99496484d5f5cdcb23a2b1302d947a8432605cf"   # menu rev 2 (from dcb2a227...)
TRANSFORM_NOTE = "transform atoms: designer-knowledge menu, not discovered"
ZLIB_CAP = 65536
OPTIONS = {"transforms": False, "js": False}


class Refused(Exception):
    pass


def refuse_path(p):
    s = os.path.abspath(p)
    bad = [r for r in REFUSED if r in s]
    if bad:
        raise Refused("refused path %s (matches %s)" % (p, bad[0]))


def message(row):
    """The first client payload of a row: the first non-empty C record when records are given, else hex."""
    if row.get("records"):
        for d, h in row["records"]:
            if d == "C" and h:
                return bytes.fromhex(h)
        return b""
    return bytes.fromhex(row.get("hex") or "")


# PI 14 Dec 17:04Z (exposure rule in code): the ONLY traffic file a run may read is dev set 1. Tests add their temp files to
# _TEST_ALLOW; nothing else does.
ALLOWED_TRAFFIC = ("/mnt/project-files/edv0/dev_traffic/traffic_dev.jsonl",)
_TEST_ALLOW = set()


# FREEZE-ALLOW-1 (red-team RT-2 P2(d), PI + KH 15 Dec): a counted run pins the ONE traffic file it may read, F's dev file, by path
# and sha256 as the freeze record gives them. Once pinned, the pin is the whole allowlist: dev set 1 and _TEST_ALLOW are no longer
# consulted, the file's bytes must hash to the pinned sha, and the pin cannot be moved for the rest of the process. Unpinned runs
# behave exactly as before.
_PIN = {}


def pin_traffic(path, sha256):
    """Pin the only readable traffic file (path, sha256). Same values again: no-op. Any other values: Refused."""
    if not isinstance(sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", sha256):
        raise Refused("pinned traffic sha256 must be 64 lower-case hex characters")
    refuse_path(path)
    pin = {"path": os.path.realpath(path), "sha256": sha256}
    if _PIN and _PIN != pin:
        raise Refused("traffic is already pinned to another file or sha; the pin cannot be moved")
    _PIN.update(pin)


def pinned_traffic():
    """The pin as {"path", "sha256"}, or None when unpinned."""
    return dict(_PIN) if _PIN else None


def allowed_traffic(path):
    rp = os.path.realpath(path)
    if _PIN:
        if rp != _PIN["path"]:
            raise Refused("traffic file %s is not the pinned file (freeze record)" % path)
        return
    ok = {os.path.realpath(p) for p in ALLOWED_TRAFFIC} | {os.path.realpath(p) for p in _TEST_ALLOW}
    if rp not in ok:
        raise Refused("traffic file %s is not on the allowlist (dev set 1 only)" % path)


def load_rows(path):
    refuse_path(path)
    allowed_traffic(path)
    if _PIN:   # hash and parse the same bytes, so the file cannot change between the check and the read
        with open(path, "rb") as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest() != _PIN["sha256"]:
            raise Refused("traffic file %s does not match the pinned sha256" % path)
        lines = data.decode("utf-8").split("\n")   # same lines as the unpinned loop for \n and \r\n (JSONL has no lone \r)
    else:
        with open(path) as f:
            lines = list(f)
    rows = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        rows.append({k: r[k] for k in KEEP_KEYS if k in r})
    return rows


def messages_sha(rows):
    """sha256 of the sorted "transport:message hex" lines: what was seen, independent of ids and row order."""
    return hashlib.sha256("\n".join(sorted("%s:%s" % (r["transport"], message(r).hex()) for r in rows)).encode()).hexdigest()


def load_targets(path):
    """The declared burned target labels: a JSON list, or a JSON object with a "targets" list."""
    refuse_path(path)
    with open(path) as f:
        d = json.load(f)
    t = d.get("targets") if isinstance(d, dict) else d
    if not isinstance(t, list) or not all(isinstance(x, str) and x for x in t):
        raise ValueError("--targets must hold a list of label strings")
    return sorted(set(t))


# ---- inference -------------------------------------------------------------------------------------------------------------

def length_info(msgs):
    ls = sorted({len(m) for m in msgs})
    return {"min": ls[0], "max": ls[-1], "values": ls if len(ls) <= LEN_VALUES_MAX else None}


def positions(msgs):
    out = []
    for k in range(min(MAX_OFFSET, min(len(m) for m in msgs))):
        cnt = {}
        for m in msgs:
            cnt[m[k]] = cnt.get(m[k], 0) + 1
        vs = sorted(cnt)
        if len(vs) == 1:
            out.append({"offset": k, "kind": "const", "values": vs, "counts": [cnt[vs[0]]]})
        elif len(vs) <= ENUM_MAX and min(cnt.values()) >= ENUM_MIN_COUNT:
            out.append({"offset": k, "kind": "enum", "values": vs, "counts": [cnt[v] for v in vs]})
    return out


def read_field(m, k, w, order):
    """Integer value of the field, or None when the message is too short. order 'ber' reads a one-byte or 0x81/0x82 BER length."""
    if order == "ber":
        if len(m) <= k:
            return None
        b = m[k]
        if b < 0x80:
            return b, k + 1
        n = b - 0x80
        if n not in (1, 2) or len(m) < k + 1 + n:
            return None
        return int.from_bytes(m[k + 1:k + 1 + n], "big"), k + 1 + n
    if len(m) < k + w:
        return None
    return int.from_bytes(m[k:k + w], order), k + w


def field_matches(m, lf):
    r = read_field(m, lf["offset"], lf["width"], lf["order"])
    return r is not None and r[0] == len(m) - lf["adjust"]


def length_fields(msgs, consts):
    if len({len(m) for m in msgs}) < LF_MIN_LENGTHS:
        return []
    out = []
    lo, hi = LF_ADJ
    for k in range(LF_MAX_OFFSET):
        for w in LF_WIDTHS:
            for order in ("big", "little"):
                if w == 1 and order == "little":
                    continue
                adj = None
                for m in msgs:
                    r = read_field(m, k, w, order)
                    if r is None:
                        adj = None
                        break
                    c = len(m) - r[0]
                    if adj is None:
                        adj = c
                    elif c != adj:
                        adj = None
                        break
                if adj is not None and lo <= adj <= hi:
                    out.append({"offset": k, "width": w, "order": order, "adjust": adj})
        # BER: a length right after a const tag byte at k-1 (k >= 1).
        if k >= 1 and (k - 1) in consts:
            adj = None
            for m in msgs:
                r = read_field(m, k, 1, "ber")
                if r is None:
                    adj = None
                    break
                c = len(m) - r[0]
                if adj is None:
                    adj = c
                elif c != adj:
                    adj = None
                    break
            if adj is not None and lo <= adj <= hi and not any(
                    x["offset"] == k and x["width"] == 1 and x["adjust"] == adj for x in out):
                out.append({"offset": k, "width": 1, "order": "ber", "adjust": adj})
    return out


def _printable_share(m):
    return sum(1 for b in m if 32 <= b < 127 or b in (9, 10, 13)) / len(m) if m else 0.0


def ascii_info(msgs):
    if not all(m and _printable_share(m) >= ASCII_SHARE for m in msgs):
        return None
    pre = msgs[0]
    for m in msgs[1:]:
        i = 0
        while i < min(len(pre), len(m)) and pre[i] == m[i]:
            i += 1
        pre = pre[:i]
    toks = {}
    for m in msgs:
        t = m
        for d in (b" ", b"\r", b"\n"):
            t = t.split(d, 1)[0]
        toks[t] = toks.get(t, 0) + 1
    first = sorted(toks) if len(toks) <= ENUM_MAX else None
    return {"prefix_hex": pre.hex(), "first_token": [t.hex() for t in first] if first is not None else None}


def const_runs(msgs, pos_list):
    """Maximal runs of adjacent const positions: [{offset, hex, len}] (for one bytes.Equal per run in SYNTH)."""
    ks = [p["offset"] for p in pos_list if p["kind"] == "const"]
    runs, start = [], None
    for i, k in enumerate(ks):
        if start is None:
            start = k
        if i + 1 == len(ks) or ks[i + 1] != k + 1:
            runs.append({"offset": start, "hex": msgs[0][start:k + 1].hex(), "len": k + 1 - start})
            start = None
    return runs


def min_prefix(conj, msgs):
    """(the smallest byte count every predicate needs to be read, whether some predicate also needs the whole message).
    const/enum: offset+1; length field: offset+width (BER: the longest length form seen in the positives); prefix: its length;
    len_min: its value. len_max and length fields compare against the whole length, so they set needs_full_message."""
    need, full = 0, False
    for p in conj:
        k = p["pred"]
        if k in ("const", "enum"):
            need = max(need, p["offset"] + 1)
        elif k == "length_field":
            full = True
            if p["order"] == "ber":
                need = max(need, max(read_field(m, p["offset"], 1, "ber")[1] for m in msgs))
            else:
                need = max(need, p["offset"] + p["width"])
        elif k == "prefix":
            need = max(need, len(p["hex"]) // 2)
        elif k == "len_min":
            need = max(need, p["value"])
        elif k == "len_max":
            full = True
        elif k == "transform_valid":
            full = True
            need = max(need, p["start"])
    return need, full


def _t_identity(b, k):
    return b


def _t_xor1(b, k):
    return bytes(x ^ k for x in b)


def _t_autokey(b, k):
    out, key = bytearray(), k
    for x in b:
        out.append(x ^ key)
        key = x
    return bytes(out)


_B64 = re.compile(rb"\A[A-Za-z0-9+/]*(={0,2})\Z")


def _t_base64(b, k):
    """Standard base64 as the shared compiler decides it (menu rev 2, SYNTH-B 18:20Z): no whitespace; padding optional; a padded
    input has length % 4 == 0, an unpadded one length % 4 != 1."""
    import base64
    import binascii
    m = _B64.match(b)
    if not m or (len(b) % 4 if m.group(1) else len(b) % 4 == 1):
        return None
    try:
        return base64.b64decode(b + b"=" * (-len(b) % 4), validate=True)
    except (binascii.Error, ValueError):
        return None


def _inflate(b, wbits):
    """The whole input is ONE stream that ends exactly at its last byte (no trailing bytes), output <= ZLIB_CAP, else None."""
    import zlib
    try:
        d = zlib.decompressobj(wbits)
        out = d.decompress(b, ZLIB_CAP)
        if d.unconsumed_tail or d.unused_data or not d.eof:
            return None   # over the cap, trailing bytes, or truncated
        return out
    except zlib.error:
        return None


def _t_zlib(b, k):
    return _inflate(b, 15)


def _t_deflate(b, k):
    return _inflate(b, -15)


TRANSFORMS = (("identity", _t_identity, (None,)), ("xor1", _t_xor1, tuple(range(256))),
              ("autokey", _t_autokey, tuple(range(256))), ("base64", _t_base64, (None,)), ("zlib", _t_zlib, (None,)),
              ("deflate", _t_deflate, (None,)))
T_FUNCS = {n: f for n, f, _ in TRANSFORMS}
VALIDATORS = ("json", "printable_balanced", "const_run")
NO_CONST_RUN = ("xor1", "autokey")   # their const_run atom says no more than identity's (menu rev 2)


JSON_MAX_DEPTH = 64


def _json_depth_ok(t):
    """Container nesting <= JSON_MAX_DEPTH, counted outside strings (checked before parsing, so no recursion limit is reached)."""
    depth, in_str, esc = 0, False, False
    for c in t:
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c in "[{":
            depth += 1
            if depth > JSON_MAX_DEPTH:
                return False
        elif c in "]}":
            depth -= 1
    return True


def _no_constant(name):
    raise ValueError("non-RFC constant %s" % name)


def _v_json(d):
    """Strict RFC 8259 on valid UTF-8 (menu rev 2): no NaN/Infinity, nesting <= 64."""
    try:
        t = d.decode("utf-8")
        if not _json_depth_ok(t):
            return False
        json.loads(t, parse_constant=_no_constant)
        return True
    except (UnicodeDecodeError, ValueError, RecursionError):
        return False


def _v_printable_balanced(d):
    if not d or _printable_share(d) < ASCII_SHARE:
        return False
    depth = []
    pairs = {ord(")"): ord("("), ord("]"): ord("["), ord("}"): ord("{")}
    for c in d:
        if c in (ord("("), ord("["), ord("{")):
            depth.append(c)
        elif c in pairs:
            if not depth or depth.pop() != pairs[c]:
                return False
    return not depth and d.count(b'"') % 2 == 0


def decode(m, a):
    if a["start"] > len(m):
        return None
    return T_FUNCS[a["transform"]](m[a["start"]:], a["param"])


def transform_holds(a, m):
    d = decode(m, a)
    if d is None:
        return False
    v = a["validator"]
    if v == "json":
        return _v_json(d)
    if v == "printable_balanced":
        return _v_printable_balanced(d)
    return d.startswith(bytes.fromhex(a["run_hex"]))


def transform_atoms(msgs, length_fields_list):
    """Kept transform atoms: per (transform, start, validator), the first parameter (menu order) under which EVERY positive passes.
    Needs >= X_PRIVATE_UNITS NEAR groups among the positives. Each atom records settings_searched (the whole menu size)."""
    if len(set(near_groups(msgs).values())) < 3:
        return []
    starts = sorted({0} | {lf["offset"] + lf["width"] for lf in length_fields_list if lf["order"] != "ber"})
    searched = sum(len(ps) * len([v for v in VALIDATORS if not (v == "const_run" and n in NO_CONST_RUN)])
                   for n, _, ps in TRANSFORMS) * len(starts)
    out = []
    for name, f, params in TRANSFORMS:
        for st in starts:
            if any(len(m) < st for m in msgs):
                continue
            done = set()
            for k in params:
                if len(done) == len(VALIDATORS):
                    break
                ds = []
                for m in msgs:
                    d = f(m[st:], k)
                    if d is None:
                        break
                    ds.append(d)
                if len(ds) != len(msgs):
                    continue
                for v in VALIDATORS:
                    if v in done:
                        continue
                    if v == "const_run" and name in NO_CONST_RUN:
                        continue   # menu rev 2 (red team): XOR by a constant or autokey maps a const run to a const run: redundant
                    a = {"pred": "transform_valid", "transform": name, "param": k, "start": st, "validator": v,
                         "settings_searched": searched}
                    if v == "const_run":
                        runs = const_runs(ds, positions(ds)) if all(ds) else []
                        r0 = [r for r in runs if r["offset"] == 0]
                        if not r0:
                            continue
                        a["run_hex"] = r0[0]["hex"]
                        ok = True
                    elif v == "json":
                        ok = all(_v_json(d) for d in ds)
                    else:
                        ok = all(_v_printable_balanced(d) for d in ds)
                    if ok:
                        out.append(a)
                        done.add(v)
    return out


# JSON-structure predicate (opt-in OPTIONS["js"], needs "transforms"; profile/1 menu rev 3 `js`, SYNTH-B #505). For each kept
# transform_valid json atom: the js limits fitted on the decoded POSITIVES by the shared compiler's fit_js, evaluated by its js_holds,
# so STRUCT-0 and the compiled rule agree by construction. JSON-specific designer knowledge, SELECTED-ON one dev family; reported so.
JS_NOTE = "js atom: JSON-specific designer knowledge (menu rev 3), selected on one dev family"
JS_P_KEYS = ("pred", "transform", "param", "start", "removes", "neg_left")   # js predicate fields that are not atom limits
JS_T = {"identity": "id", "xor1": "xor", "autokey": "autokey", "base64": "base64", "zlib": "zlib", "deflate": "deflate"}


def _compiler():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.join(here, "profile1") not in sys.path:
        sys.path.insert(0, os.path.join(here, "profile1"))
    import compile as P   # noqa: E402  (the ONE profile/1 compiler)
    return P


def _js_atom(p):
    a = {"a": "js", "t": JS_T[p["transform"]], "k": int(p.get("param") or 0) if p["transform"] in ("xor1", "autokey") else 0,
         "s": int(p["start"])}
    a.update({k: v for k, v in p.items() if k not in JS_P_KEYS})   # every limit the compiler offered, whatever its name
    return a


def js_atoms(msgs, length_fields_list):
    """At most one js predicate, chosen by the shared menu rev 3 OFFER rule (compile.offer_js: a strict pass over the WHOLE transform
    menu, then a lenient pass, in menu order; PI ruling 15 Dec) at the starts transform_atoms uses, with fit_js limits on all
    positives. It does not depend on which strict json transform atoms were kept. Same NEAR-group floor as transform_atoms. A
    predicate the compiler offers but that fails on a positive is left out."""
    if len(set(near_groups(msgs).values())) < 3:
        return []
    P = _compiler()
    starts = sorted({0} | {lf["offset"] + lf["width"] for lf in length_fields_list if lf["order"] != "ber"})
    a = P.offer_js([bytes(m) for m in msgs], starts=starts, settings=P.menu_settings())
    if a is None:
        return []
    back = dict((v, k) for k, v in JS_T.items())
    if a["t"] not in back:
        return []
    p = {"pred": "js", "transform": back[a["t"]], "param": a["k"] if a["t"] in ("xor", "autokey") else None, "start": a["s"]}
    p.update({k: v for k, v in a.items() if k not in ("a", "t", "k", "s")})   # copy every field of the offered atom
    if not all(P.js_holds(_js_atom(p), m) for m in msgs):
        return []
    return [p]


def predicates(info):
    """Candidate predicates (DESIGN section 3 step 5), in a fixed order."""
    ps = [{"pred": "transport", "values": info["transport"]},
          {"pred": "len_min", "value": info["length"]["min"]},
          {"pred": "len_max", "value": info["length"]["max"]}]
    ps += [dict(lf, pred="length_field") for lf in info["length_fields"]]
    for p in info["positions"]:
        ps.append({"pred": p["kind"], "offset": p["offset"], "values": p["values"]})
    a = info["ascii"]
    if a and a["prefix_hex"]:
        ps.append({"pred": "prefix", "hex": a["prefix_hex"]})
    ps += info.get("transform_atoms") or []
    ps += info.get("js_atoms") or []
    return ps


def holds(p, transport, m):
    k = p["pred"]
    if k == "transport":
        return transport in p["values"]
    if k == "len_min":
        return len(m) >= p["value"]
    if k == "len_max":
        return len(m) <= p["value"]
    if k == "length_field":
        return field_matches(m, p)
    if k in ("const", "enum"):
        return len(m) > p["offset"] and m[p["offset"]] in p["values"]
    if k == "prefix":
        return m.startswith(bytes.fromhex(p["hex"]))
    if k == "transform_valid":
        return transform_holds(p, m)
    if k == "js":
        return _compiler().js_holds(_js_atom(p), m)
    raise ValueError("unknown predicate %r" % k)


def _sort_key(p):
    return (KIND_ORDER[p["pred"]], p.get("offset", -1), json.dumps(p, sort_keys=True))


def greedy(ps, pos, neg):
    """pos/neg: [(transport, msg)]. Starts from the transport predicate; adds the predicate removing most matching negatives."""
    ps = [p for p in ps if all(holds(p, t, m) for t, m in pos)]
    chosen = [dict(p) for p in ps if p["pred"] == "transport"][:1]
    left = [x for x in neg if all(holds(p, *x) for p in chosen)]
    for p in chosen:
        p["removes"], p["neg_left"] = len(neg) - len(left), len(left)
    rest = sorted([p for p in ps if p["pred"] != "transport"], key=_sort_key)
    while left:
        best, best_n = None, 0
        for p in rest:
            n = sum(1 for x in left if not holds(p, *x))
            if n > best_n:
                best, best_n = p, n
        if best is None:
            break
        rest.remove(best)
        left = [x for x in left if holds(best, *x)]
        chosen.append(dict(best, removes=best_n, neg_left=len(left)))
    return chosen, len(left)


def infer(pos_rows, neg_rows):
    """The structure/1 body (without target/cv) from positive and negative rows."""
    pos = [(r["transport"], message(r)) for r in pos_rows]
    neg = [(r["transport"], message(r)) for r in neg_rows]
    msgs = [m for _, m in pos]
    base = {"n_pos": len(pos), "n_neg": len(neg)}
    if len(pos) < MIN_POS:
        return dict(base, abstain="too_few")
    if not all(msgs):
        return dict(base, abstain="empty_message")
    info = {"transport": sorted({t for t, _ in pos}), "length": length_info(msgs), "positions": positions(msgs)}
    info["length_fields"] = length_fields(msgs, {p["offset"] for p in info["positions"] if p["kind"] == "const"})
    info["ascii"] = ascii_info(msgs)
    info["const_runs"] = const_runs(msgs, info["positions"])
    if OPTIONS["transforms"]:
        info["transform_atoms"] = transform_atoms(msgs, info["length_fields"])
        info["transform_note"] = TRANSFORM_NOTE
        info["transform_menu_sha256"] = TRANSFORM_MENU_SHA256
        if OPTIONS["js"]:
            info["js_atoms"] = js_atoms(msgs, info["length_fields"])
            info["js_note"] = JS_NOTE
    conj, fp = greedy(predicates(info), pos, neg)
    info.update(base, conjunction=conj, neg_fp=fp, separated=fp == 0, abstain=None)
    info["min_prefix"], info["needs_full_message"] = min_prefix(conj, msgs)
    if not info["positions"] and not info["length_fields"] and not info["ascii"]:
        info["abstain"] = "no_structure"
    return info


def match_conj(conj, row):
    m = message(row)
    return all(holds(p, row["transport"], m) for p in conj)


NEAR = 2   # CF 14 Dec: payload groups join messages within Levenshtein distance 2 (as in the signed Day 4 rule)


def within(a, b, k=NEAR):
    """True when the byte Levenshtein distance of a and b is at most k (banded DP, early exit)."""
    if abs(len(a) - len(b)) > k:
        return False
    if a == b:
        return True
    big = k + 1
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        lo, hi = max(1, i - k), min(len(b), i + k)
        cur = [big] * (len(b) + 1)
        cur[0] = i if i <= k else big
        for j in range(lo, hi + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
        if min(cur[lo - 1:hi + 1]) > k:
            return False
        prev = cur
    return prev[len(b)] <= k


def near_groups(msgs):
    """{message: group key}: union-find over the distinct messages, joined when within NEAR; key = the smallest hex in the group."""
    ms = sorted(set(msgs), key=lambda m: (len(m), m))
    parent = list(range(len(ms)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i in range(len(ms)):
        for j in range(i + 1, len(ms)):
            if len(ms[j]) - len(ms[i]) > NEAR:
                break
            if find(i) != find(j) and within(ms[i], ms[j]):
                parent[find(j)] = find(i)
    members = {}
    for i, m in enumerate(ms):
        members.setdefault(find(i), []).append(m.hex())
    key = {r: min(v) for r, v in members.items()}
    return {m: key[find(i)] for i, m in enumerate(ms)}


def fold_of(seed, row, groups):
    """Fold index by sha256(seed + group key): messages within NEAR of each other always share a fold."""
    return int(hashlib.sha256((seed + groups[message(row)]).encode()).hexdigest(), 16) % FOLDS


def cross_validate(pos_rows, neg_rows):
    """Dev-only diagnostic, NEAR-grouped (Levenshtein <= 2): positives AND negatives are split into FOLDS folds by fold_of (seed =
    messages_sha(positives)); infer on the other folds, count on the held-out fold. Also the exact-match MEMORISE baseline (a held-out
    positive whose bytes equal a training positive). Counts with n, never rates alone."""
    if len({message(r) for r in pos_rows}) < FOLDS:
        return None
    seed = messages_sha(pos_rows)
    groups = near_groups([message(r) for r in pos_rows + neg_rows])
    hit = tot = fp = nneg = mem = 0
    for f in range(FOLDS):
        test = [r for r in pos_rows if fold_of(seed, r, groups) == f]
        train = [r for r in pos_rows if fold_of(seed, r, groups) != f]
        ntest = [r for r in neg_rows if fold_of(seed, r, groups) == f]
        ntrain = [r for r in neg_rows if fold_of(seed, r, groups) != f]
        tot += len(test)
        nneg += len(ntest)
        seen = {message(r) for r in train}
        mem += sum(1 for r in test if message(r) in seen)
        b = infer(train, ntrain)
        if b.get("abstain"):
            continue
        hit += sum(1 for r in test if match_conj(b["conjunction"], r))
        fp += sum(1 for r in ntest if match_conj(b["conjunction"], r))
    return {"folds": FOLDS, "grouping": "near2", "recall": [hit, tot], "neg_fp": [fp, nneg], "memorise_recall": [mem, tot]}


def label_class(label):
    """'construction' or 'decision' (DESIGN section 3a): by the first hex digit of sha256(LABEL_SPLIT_SALT + label)."""
    return "construction" if hashlib.sha256((LABEL_SPLIT_SALT + label).encode()).hexdigest()[0] in "01234567" else "decision"


def permuted(rows):
    """The permuted-label control: the same rows with their labels shuffled by a fixed seed (a null that should find nothing)."""
    import random
    rows = sorted(rows, key=lambda r: (r["transport"], message(r).hex(), r["label"]))
    labs = [r["label"] for r in rows]
    random.Random(PERMUTE_SEED).shuffle(labs)
    return [dict(r, label=lab) for r, lab in zip(rows, labs)]


def structure(rows, target, cv=True):
    pos = [r for r in rows if r.get("label") == target]
    neg = [r for r in rows if r.get("label") != target]
    body = infer(pos, neg)
    out = {"schema": SCHEMA, "target": target, "messages_sha256": messages_sha(pos) if pos else None}
    out.update(body)
    out["cv"] = cross_validate(pos, neg) if cv and not body.get("abstain") else None
    out["provenance"] = "acquired"
    out["source"] = SOURCE
    return out


# ---- rev 2: sub-cluster records (DESIGN section 10) -------------------------------------------------------------------------

MAX_PARTS, MAX_DEPTH = 4, 2


def split_key(pos_rows):
    """The one split key, from the positives only: lowest-offset enum, else offset 0 with 2..4 values, else transport."""
    msgs = [message(r) for r in pos_rows]
    if not msgs or not all(msgs):
        return None
    for p in positions(msgs):
        if p["kind"] == "enum":
            return ("offset", p["offset"])
    if 2 <= len({m[0] for m in msgs}) <= MAX_PARTS:
        return ("offset", 0)
    if len({r["transport"] for r in pos_rows}) > 1:
        return ("transport", None)
    return None


def partition(pos_rows, key):
    """[(value, rows)]: parts in value order, small parts (< MIN_POS) pooled into 'other' (dropped if still small); at most
    MAX_PARTS (the MAX_PARTS-1 largest by count, ties by value, plus 'other')."""
    by, k = key
    groups = {}
    for r in pos_rows:
        v = r["transport"] if by == "transport" else message(r)[k]
        groups.setdefault(v, []).append(r)
    big = sorted(v for v, rs in groups.items() if len(rs) >= MIN_POS)
    if len(big) > MAX_PARTS - (0 if len(big) == len(groups) else 1):
        keep_n = MAX_PARTS - 1
        big = sorted(sorted(big, key=lambda v: (-len(groups[v]), v))[:keep_n])
    other = [r for v, rs in sorted(groups.items()) if v not in big for r in rs]
    parts = [(v, groups[v]) for v in big]
    if len(other) >= MIN_POS:
        parts.append(("other", other))
    # CF (a): a part needs >= MIN_POS unique payloads from >= 2 NEAR groups; otherwise its rows are pooled into 'other'.
    ok, pooled = [], []
    for v, rs in parts:
        if v != "other" and not part_ok(rs):
            pooled += rs
        else:
            ok.append((v, rs))
    if pooled:
        rest = [rs for v, rs in ok if v == "other"]
        ok = [(v, rs) for v, rs in ok if v != "other"]
        merged = (rest[0] if rest else []) + pooled
        if part_ok(merged):
            ok.append(("other", merged))
    elif ok and ok[-1][0] == "other" and not part_ok(ok[-1][1]):
        ok = ok[:-1]
    return ok


def part_ok(rows):
    ms = sorted({message(r) for r in rows})
    return len(ms) >= MIN_POS and len(set(near_groups(ms).values())) >= 2


def _tree(pos, neg, depth, parent):
    """[(cluster meta or None, positives, body)] in output order, and the leaf conjunctions (the disjunction's clauses)."""
    body = infer(pos, neg)
    out = [(parent, pos, body)]
    if body.get("abstain"):
        return out, []
    if body["neg_fp"] == 0 or depth >= MAX_DEPTH:
        return out, [body["conjunction"]]
    key = split_key(pos)
    parts = partition(pos, key) if key else []
    if len(parts) < 2:
        return out, [body["conjunction"]]
    leaves = []
    for v, rows in parts:
        meta = {"by": key[0], "offset": key[1], "value": v, "depth": depth + 1, "parent": messages_sha(pos)}
        sub, lv = _tree(rows, neg, depth + 1, meta)
        out += sub
        leaves += lv
    return out, leaves


def cv_disjunction(pos_rows, neg_rows):
    """NEAR-grouped CV of the disjunction of leaf conjunctions (built on the training folds)."""
    if len({message(r) for r in pos_rows}) < FOLDS:
        return None
    seed = messages_sha(pos_rows)
    groups = near_groups([message(r) for r in pos_rows + neg_rows])
    hit = tot = fp = nneg = 0
    for f in range(FOLDS):
        test = [r for r in pos_rows if fold_of(seed, r, groups) == f]
        train = [r for r in pos_rows if fold_of(seed, r, groups) != f]
        ntest = [r for r in neg_rows if fold_of(seed, r, groups) == f]
        ntrain = [r for r in neg_rows if fold_of(seed, r, groups) != f]
        tot += len(test)
        nneg += len(ntest)
        _, leaves = _tree(train, ntrain, 0, None)
        hit += sum(1 for r in test if any(match_conj(c, r) for c in leaves))
        fp += sum(1 for r in ntest if any(match_conj(c, r) for c in leaves))
    return {"folds": FOLDS, "grouping": "near2", "recall": [hit, tot], "neg_fp": [fp, nneg]}


def structure_clusters(rows, target, cv=True):
    """The rev 2 record list: the un-split record (cluster null, with cv_disjunction and the leaf count), then each part
    (each depth-1 part followed by its depth-2 parts)."""
    pos = [r for r in rows if r.get("label") == target]
    neg = [r for r in rows if r.get("label") != target]
    nodes, leaves = _tree(pos, neg, 0, None)
    out = []
    for meta, p, body in nodes:
        rec = {"schema": SCHEMA, "target": target, "messages_sha256": messages_sha(p) if p else None, "cluster": meta}
        rec.update(body)
        rec["cv"] = cross_validate(p, neg) if cv and not body.get("abstain") else None
        rec["provenance"] = "acquired"
        rec["source"] = SOURCE
        out.append(rec)
    if out:
        lneg = [r for r in neg if any(match_conj(c, r) for c in leaves)]
        out[0]["disjunction"] = {"clauses": len(leaves), "pos_covered": sum(1 for r in pos if any(match_conj(c, r) for c in leaves)),
                                 "neg_fp": len(lneg)}
        out[0]["cv_disjunction"] = cv_disjunction(pos, neg) if cv and not out[0].get("abstain") else None
    return out


# ---- rev 3 (STRUCT-1): exact bounded disjunction from negative constraints (DESIGN section 12) ------------------------------

X_W, X_B, X_K, X_MIN_SUPPORT, X_PRIVATE_UNITS, X_NODE_CAP = 64, 2, 6, 3, 3, 200000
X_KIND = {"transport": 0, "byte": 1, "length_field": 2, "len_min": 3, "len_max": 4}


def _field_at(m, anchor, k, w, order):
    i = k if anchor == "start" else len(m) - k - w
    if i < 0 or i + w > len(m):
        return None
    return int.from_bytes(m[i:i + w], order)


def x_holds(a, transport, m):
    k = a["pred"]
    if k == "transport":
        return transport == a["value"]
    if k == "byte":
        if a["offset"] >= len(m):
            return False
        return m[a["offset"] if a["anchor"] == "start" else len(m) - 1 - a["offset"]] == a["value"]
    if k == "length_field":
        v = _field_at(m, a["anchor"], a["offset"], a["width"], a["order"])
        return v is not None and v == len(m) - a["adjust"]
    if k == "len_min":
        return len(m) >= a["value"]
    if k == "len_max":
        return len(m) <= a["value"]
    raise ValueError(k)


def x_atoms(pos):
    """The fixed atom menu from the positives [(transport, msg)], each true on >= X_MIN_SUPPORT positives, in tie-key order."""
    cand = {}

    def add(a):
        cand[json.dumps(a, sort_keys=True)] = a
    for t, m in pos:
        add({"pred": "transport", "value": t})
        for k in range(min(X_W, len(m))):
            add({"pred": "byte", "anchor": "start", "offset": k, "value": m[k]})
            add({"pred": "byte", "anchor": "end", "offset": k, "value": m[len(m) - 1 - k]})
        add({"pred": "len_min", "value": len(m)})
        add({"pred": "len_max", "value": len(m)})
    votes = {}
    lo, hi = LF_ADJ
    for _, m in pos:
        for anchor in ("start", "end"):
            for k in range(X_W):
                for w in LF_WIDTHS:
                    for order in (("big",) if w == 1 else ("big", "little")):
                        v = _field_at(m, anchor, k, w, order)
                        if v is None:
                            continue
                        c = len(m) - v
                        if lo <= c <= hi:
                            votes.setdefault((anchor, k, w, order, c), set()).add(len(m))
    for (anchor, k, w, order, c), ls in votes.items():
        if len(ls) >= 2:
            add({"pred": "length_field", "anchor": anchor, "offset": k, "width": w, "order": order, "adjust": c})
    out = []
    for a in cand.values():
        n = sum(1 for t, m in pos if x_holds(a, t, m))
        if n >= X_MIN_SUPPORT:
            out.append(a)
    return out


def _mask(a, rows):
    v = 0
    for i, (t, m) in enumerate(rows):
        if x_holds(a, t, m):
            v |= 1 << i
    return v


def _cover(atoms, pmask_of, nmask_of, P, allneg, cap):
    """Min set (<= X_K) of atoms true on every positive in P whose AND rejects every negative. Returns (idx list or None,
    proved_min, nodes, obstruction mask)."""
    common = [j for j in range(len(atoms)) if pmask_of[j] & P == P]
    left = allneg
    for j in common:
        left &= nmask_of[j]
    if left:
        return None, True, 0, left
    # dedup by negative mask (keeps the first in tie order), order by rejected count desc then tie key
    seen, cs = set(), []
    for j in sorted(common, key=lambda j: (bin(allneg & nmask_of[j]).count("1"), j)):
        if nmask_of[j] & allneg not in seen:
            seen.add(nmask_of[j] & allneg)
            cs.append(j)
    # greedy upper bound
    g, rem = [], allneg
    while rem:
        j = min(cs, key=lambda j: (bin(rem & nmask_of[j]).count("1"), cs.index(j)))
        g.append(j)
        rem &= nmask_of[j]
    best = g if len(g) <= X_K else None
    nodes = [0]
    hit_cap = [False]

    def dfs(start, rem, chosen, limit):
        if not rem:
            return list(chosen)
        if len(chosen) == limit:
            return None
        for i in range(start, len(cs)):
            nodes[0] += 1
            if nodes[0] > cap:
                hit_cap[0] = True
                return None
            j = cs[i]
            nr = rem & nmask_of[j]
            if nr == rem:
                continue
            chosen.append(j)
            r = dfs(i + 1, nr, chosen, limit)
            chosen.pop()
            if r is not None or hit_cap[0]:
                return r
        return None
    top = min(len(g) - 1, X_K)
    for limit in range(1, top + 1):
        r = dfs(0, allneg, [], limit)
        if r is not None:
            return sorted(r), True, nodes[0], 0
        if hit_cap[0]:
            return (sorted(best) if best else None), False, nodes[0], 0
    # proved: best is minimal, or (best None) no cover within X_K exists
    return (sorted(best) if best else None), True, nodes[0], 0


def exact_fit(pos_rows, neg_rows):
    """DESIGN section 12. Returns the 'exact' object."""
    pos = [(r["transport"], message(r)) for r in pos_rows]
    neg = [(r["transport"], message(r)) for r in neg_rows]
    if len(pos) < MIN_POS:
        return {"status": "ABSTAIN", "reason": "too_few"}
    atoms = sorted(x_atoms(pos), key=lambda a: (X_KIND[a["pred"]], a.get("anchor", ""), a.get("offset", -1),
                                                 json.dumps(a, sort_keys=True)))
    pm = [_mask(a, pos) for a in atoms]
    nm = [_mask(a, neg) for a in atoms]
    ALLP, ALLN = (1 << len(pos)) - 1, (1 << len(neg)) - 1
    total_nodes = 0
    c1, proved, n1, obst = _cover(atoms, pm, nm, ALLP, ALLN, X_NODE_CAP)
    total_nodes += n1
    any_cap = not proved
    clauses, minimal = None, None
    if c1 is not None:
        clauses, minimal = [c1], proved
    else:
        groups = near_groups([m for _, m in pos])
        best = None
        for j in range(len(atoms)):
            P1 = pm[j] & ALLP
            if P1 == ALLP or bin(P1).count("1") < X_MIN_SUPPORT:
                continue
            P2 = ALLP & ~P1
            if bin(P2).count("1") < X_MIN_SUPPORT:
                continue
            a1, p1, na, _ = _cover(atoms, pm, nm, P1, ALLN, X_NODE_CAP // 50)
            total_nodes += na
            any_cap = any_cap or not p1
            if a1 is None:
                continue
            a2, p2, nb, _ = _cover(atoms, pm, nm, P2, ALLN, X_NODE_CAP // 50)
            total_nodes += nb
            any_cap = any_cap or not p2
            if a2 is None:
                continue
            m1 = [all(pm[x] >> i & 1 for x in a1) for i in range(len(pos))]
            m2 = [all(pm[x] >> i & 1 for x in a2) for i in range(len(pos))]
            u1 = {groups[pos[i][1]] for i in range(len(pos)) if m1[i] and not m2[i]}
            u2 = {groups[pos[i][1]] for i in range(len(pos)) if m2[i] and not m1[i]}
            if len(u1) < X_PRIVATE_UNITS or len(u2) < X_PRIVATE_UNITS:
                continue
            cost = len(a1) + len(a2)
            if best is None or cost < best[0]:
                best = (cost, [a1, a2], p1 and p2)
        if best is None and any_cap:
            return {"status": "UNKNOWN", "atoms_considered": len(atoms), "nodes": total_nodes}
        if best is None:
            ob = [neg_rows[i]["label"] for i in range(len(neg)) if obst >> i & 1]
            kinds = {}
            for lab in ob:
                kk = lab if lab.startswith("!") else "other_family"
                kinds[kk] = kinds.get(kk, 0) + 1
            return {"status": "NO_FIT_IN_MENU", "atoms_considered": len(atoms), "nodes": total_nodes,
                    "obstructions": {"count": len(ob), "by_label_kind": dict(sorted(kinds.items()))}}
        clauses, minimal = best[1], False
    cl = [[atoms[j] for j in c] for c in clauses]
    # independent replay on every row
    ok = all(any(all(x_holds(a, t, m) for a in c) for c in cl) for t, m in pos) and \
        not any(any(all(x_holds(a, t, m) for a in c) for c in cl) for t, m in neg)
    if not ok:
        return {"status": "ABSTAIN", "reason": "replay_disagreement", "atoms_considered": len(atoms), "nodes": total_nodes}
    return {"status": "fit", "clauses": cl, "minimal_proved": bool(minimal), "atoms_considered": len(atoms),
            "nodes": total_nodes, "obstructions": None}


def x_match(clauses, row):
    m = message(row)
    return any(all(x_holds(a, row["transport"], m) for a in c) for c in clauses)


def cv_exact(pos_rows, neg_rows):
    """CF condition 4: NEAR-grouped CV of exact_fit. A fold whose fit is not 'fit' (UNKNOWN, NO_FIT, ABSTAIN) counts as no result:
    zero hits, and it is counted in 'no_result_folds'. Held-out neg_fp is also given per clause position."""
    if len({message(r) for r in pos_rows}) < FOLDS:
        return None
    seed = messages_sha(pos_rows)
    groups = near_groups([message(r) for r in pos_rows + neg_rows])
    hit = tot = fp = nneg = 0
    per_clause = [0] * X_B
    nores = []
    for f in range(FOLDS):
        test = [r for r in pos_rows if fold_of(seed, r, groups) == f]
        train = [r for r in pos_rows if fold_of(seed, r, groups) != f]
        ntest = [r for r in neg_rows if fold_of(seed, r, groups) == f]
        ntrain = [r for r in neg_rows if fold_of(seed, r, groups) != f]
        tot += len(test)
        nneg += len(ntest)
        x = exact_fit(train, ntrain)
        if x["status"] != "fit":
            nores.append(x["status"])
            continue
        hit += sum(1 for r in test if x_match(x["clauses"], r))
        fp += sum(1 for r in ntest if x_match(x["clauses"], r))
        for i, c in enumerate(x["clauses"]):
            per_clause[i] += sum(1 for r in ntest if x_match([c], r))
    return {"folds": FOLDS, "grouping": "near2", "recall": [hit, tot], "neg_fp": [fp, nneg], "neg_fp_per_clause": per_clause,
            "no_result_folds": nores}


PERMUTE_SEEDS = ("struct1-perm-1", "struct1-perm-2", "struct1-perm-3")


def permuted_by_group(rows, seed):
    """CF condition 4: labels shuffled per NEAR group (all rows of a group get one label), fixed seed."""
    import random
    groups = near_groups([message(r) for r in rows])
    keys = sorted({groups[message(r)] for r in rows})
    first = {}
    for r in sorted(rows, key=lambda r: (r["transport"], message(r).hex(), r["label"])):
        first.setdefault(groups[message(r)], r["label"])
    labs = [first[k] for k in keys]
    random.Random(seed).shuffle(labs)
    new = dict(zip(keys, labs))
    return [dict(r, label=new[groups[message(r)]]) for r in rows]


def knowledge_record(s):
    """The adapter form (stage 2): no flat 'values' key, so it never enters the shared value list."""
    return {"kind": "structure", "payload": s, "provenance": "acquired", "source": SOURCE}


# ---- self-test -------------------------------------------------------------------------------------------------------------

def _row(i, label, payload, transport="tcp"):
    return {"input_id": "s%04d" % i, "transport": transport, "hex": payload.hex(), "label": label}


def synthetic_rows(seed=7):
    """Three made-up protocols (no real traffic): a binary one with a magic, a version enum and a 2-byte big-endian length field;
    a BER-like one; a text one. Negatives include truncated copies labelled !incomplete."""
    import random
    rnd = random.Random(seed)
    rows, i = [], 0
    for n in range(24):
        body = bytes(rnd.randrange(256) for _ in range(rnd.randrange(4, 40)))
        m = b"\xab\xcd" + bytes([rnd.choice((1, 2))]) + (len(body) + 5).to_bytes(2, "big") + body
        rows.append(_row(i, "PA", m)); i += 1
        if n % 3 == 0:
            rows.append(_row(i, "!incomplete", m[:len(m) // 2])); i += 1
    for n in range(12):
        inner = bytes(rnd.randrange(256) for _ in range(rnd.randrange(3, 60)))
        m = b"\x30" + bytes([len(inner)]) + inner
        rows.append(_row(i, "PB", m, "udp")); i += 1
    for n in range(10):
        verb = rnd.choice((b"HELO", b"PING"))
        m = verb + b" " + bytes(rnd.choice(b"abcdefgh") for _ in range(rnd.randrange(3, 20))) + b"\r\n"
        rows.append(_row(i, "PC", m)); i += 1
    for n in range(40):
        m = bytes(rnd.randrange(256) for _ in range(rnd.randrange(2, 50)))
        rows.append(_row(i, "!unknown", m, rnd.choice(("tcp", "udp")))); i += 1
    rows.append(_row(i, "PD", b"\x01\x02\x03")); i += 1
    return rows


def self_test():
    rows = synthetic_rows()
    a = structure(rows, "PA")
    assert a["abstain"] is None and a["separated"], a
    assert {"offset": 3, "width": 2, "order": "big", "adjust": 0} in a["length_fields"], a["length_fields"]
    kinds = {(p["offset"], p["kind"]) for p in a["positions"]}
    assert (0, "const") in kinds and (1, "const") in kinds and (2, "enum") in kinds, kinds
    assert a["cv"]["recall"][0] == a["cv"]["recall"][1] == 24, a["cv"]
    b = structure(rows, "PB")
    assert any(x["order"] in ("ber", "big") and x["offset"] == 1 for x in b["length_fields"]), b["length_fields"]
    assert b["separated"] and b["transport"] == ["udp"], b
    c = structure(rows, "PC")
    assert c["ascii"] and set(c["ascii"]["first_token"]) == {b"HELO".hex(), b"PING".hex()}, c["ascii"]
    assert c["separated"], c
    d = structure(rows, "PD")
    assert d["abstain"] == "too_few" and d["cv"] is None
    # Ignored keys and renamed ids never change the output, through the real loader.
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "dev.jsonl")
        with open(p, "w") as f:
            for i, r in enumerate(rows):
                f.write(json.dumps(dict(r, input_id="zz%d" % (997 * i % 1009), source="family-x case %d" % i,
                                        family_case=bool(i % 2), split="dev", provenance="supplied")) + "\n")
        _TEST_ALLOW.add(p)
        try:
            assert json.dumps(structure(load_rows(p), "PA"), sort_keys=True) == json.dumps(a, sort_keys=True)
        finally:
            _TEST_ALLOW.discard(p)
        try:
            load_rows(p)
            raise AssertionError("allowlist did not refuse " + p)
        except Refused:
            pass
    # Determinism under row order.
    assert json.dumps(structure(list(reversed(rows)), "PA"), sort_keys=True) == json.dumps(a, sort_keys=True)
    k = knowledge_record(a)
    assert "values" not in k["payload"] and k["provenance"] == "acquired"
    for p in ("/x/traffic_holdout.jsonl", "/mnt/project-files/task_source_sealed_7c3e/a.jsonl", "/y/e2e1_hidden_3/t.jsonl"):
        try:
            refuse_path(p)
            raise AssertionError("not refused: " + p)
        except Refused:
            pass
    print("struct0 self-test: ok")
    return 0


def argv_files(argv):
    """The --targets file and, with --transforms, the frozen menu: the other files a run reads."""
    out = []
    for i, x in enumerate(argv):
        if x == "--targets" and i + 1 < len(argv):
            out.append(argv[i + 1])
    if "--transforms" in argv:
        out.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "transform_menu.json"))
    if "--js" in argv:   # the shared compiler whose fit_js / js_holds the js predicate uses
        out.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "profile1", "compile.py"))
    return out


def dev_split_seed():
    """SYNTH's pinned dev split (run/synth_select.py, PR #492): one rule shared with the dev-A/dev-B comparison."""
    edv0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if edv0 not in sys.path:
        sys.path.insert(0, edv0)
    from run import synth_select as SS
    return SS


def dev_half_rows(rows, half):
    """The rows whose payload falls on `half` ("A" or "B") of SYNTH's pinned split (payload-grouped, hex only)."""
    SS = dev_split_seed()
    return [r for r in rows if SS.side(r["hex"], SS.DEV_SPLIT_SEED) == half]


def write_manifest(path, traffic, rows, targets, outputs, targets_sha, argv, dev_half=None):
    """The run manifest the KH builds exposure lists from: every dataset read (path, sha256, rows), the targets, and every other
    label read as a negative."""
    with open(traffic, "rb") as f:
        dsha = hashlib.sha256(f.read()).hexdigest()
    labs = sorted({r["label"] for r in rows})
    m = {"tool": "research/evo/edv0/structure/struct0.py", "argv": argv,
         "datasets": [{"path": os.path.abspath(traffic), "sha256": dsha, "rows": len(rows)}],
         "targets": sorted(targets), "negative_labels_read": [x for x in labs if x not in targets],
         "burned_targets_sha256": targets_sha, "outputs": sorted(outputs),
         "files_read": sorted([os.path.abspath(traffic)] + [os.path.abspath(x) for x in argv_files(argv)]),
         "transforms": bool(OPTIONS["transforms"])}
    # KH (14 Dec 20:42Z): the sha of the rows actually read (after --dev-half), messages_sha() over them, so a "held out" label is
    # verifiable: recompute it from the traffic file and synth_select.dev_split().
    m["datasets"][0]["rows_read_messages_sha256"] = messages_sha(rows)
    if _PIN:                                   # FREEZE-ALLOW-1: check_setup compares this with the freeze record
        m["pinned_traffic"] = pinned_traffic()
    if dev_half:                               # exact keys synth_devb.py checks (M1, 14 Dec 17:57Z); datasets rows = rows kept
        m["dev_half"], m["dev_split_seed"] = dev_half, dev_split_seed().DEV_SPLIT_SEED
    with open(path, "w") as f:
        json.dump(m, f, indent=1, sort_keys=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--traffic")
    ap.add_argument("--target")
    ap.add_argument("--targets", help="JSON list of declared burned labels; required (targets outside it are refused)")
    ap.add_argument("--targets-sha", default=BURNED_TARGETS_SHA256, help="expected sha256 of the --targets file (tests only)")
    ap.add_argument("--manifest", help="write the run manifest here (default: beside --out, or in --out-dir)")
    ap.add_argument("--all-labels", action="store_true", help="every non-! label with at least MIN_POS rows")
    ap.add_argument("--out")
    ap.add_argument("--out-dir")
    ap.add_argument("--no-cv", action="store_true")
    ap.add_argument("--clusters", action="store_true", help="--target: write the rev 2 record list (un-split + sub-clusters)")
    ap.add_argument("--transforms", action="store_true", help="add transform-validator atoms (frozen menu; designer knowledge)")
    ap.add_argument("--js", action="store_true", help="with --transforms: add JSON-structure predicates (profile/1 menu rev 3 js, "
                    "fitted on positives by the shared compiler; JSON-specific designer knowledge)")
    ap.add_argument("--exact", action="store_true", help="add the rev 3 'exact' key (bounded exact disjunction) to the un-split record")
    ap.add_argument("--only", choices=("construction", "decision", "all"), default="construction",
                    help="--all-labels: which label class to run (default construction; decision labels are judged once, Day 4)")
    ap.add_argument("--permuted-control", action="store_true", help="--all-labels: shuffle labels first (null control)")
    ap.add_argument("--dev-half", choices=("A", "B"), help="keep only the rows on this side of SYNTH's pinned dev split "
                    "(run/synth_select.py side(), DEV_SPLIT_SEED); targets and negatives alike (KH R-S1 on #492)")
    ap.add_argument("--pin-traffic", metavar="PATH", help="counted use: the ONLY traffic file this run may read (freeze record)")
    ap.add_argument("--pin-sha", metavar="SHA256", help="with --pin-traffic: its sha256 as pinned by the freeze record")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if bool(a.pin_traffic) != bool(a.pin_sha):
        ap.error("--pin-traffic and --pin-sha go together")
    if a.pin_traffic:
        try:
            pin_traffic(a.pin_traffic, a.pin_sha)
        except Refused as e:
            print("struct0: %s" % e, file=sys.stderr)
            return 2
    if not a.traffic or not a.targets or not (a.target or a.all_labels):
        ap.error("--traffic, --targets and --target (or --all-labels) are required")
    OPTIONS["transforms"] = bool(a.transforms)
    if a.js and not a.transforms:
        ap.error("--js needs --transforms")
    OPTIONS["js"] = bool(a.js)
    if a.transforms:
        mp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "transform_menu.json")
        with open(mp, "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != TRANSFORM_MENU_SHA256:
                print("struct0: transform_menu.json does not match the frozen menu digest", file=sys.stderr)
                return 2
    try:
        burned = load_targets(a.targets)
        with open(a.targets, "rb") as f:
            tsha = hashlib.sha256(f.read()).hexdigest()
        if tsha != a.targets_sha:
            raise Refused("--targets digest %s is not the pinned burned list" % tsha[:16])
        rows = load_rows(a.traffic)
        if a.dev_half:
            rows = dev_half_rows(rows, a.dev_half)
        for p in (a.out, a.out_dir):
            if p:
                refuse_path(p)
    except Refused as e:
        print("struct0: %s" % e, file=sys.stderr)
        return 2
    if a.target and a.target not in burned:
        print("struct0: refused target (not on the declared burned list)", file=sys.stderr)
        return 2
    if a.target:
        if a.clusters:
            s = structure_clusters(rows, a.target, cv=not a.no_cv)
            for x in s:
                x["label_class"] = label_class(a.target)
        else:
            s = structure(rows, a.target, cv=not a.no_cv)
            s["label_class"] = label_class(a.target)
        if a.transforms and a.clusters and not a.no_cv:
            ctl = []
            for sd in PERMUTE_SEEDS:
                pr = permuted_by_group(rows, sd)
                ps = structure_clusters(pr, a.target, cv=True)
                n_t = sum(1 for x in ps for c in (x.get("conjunction") or []) if c["pred"] == "transform_valid")
                ctl.append({"seed": sd, "n_pos": ps[0]["n_pos"], "transform_atoms_used": n_t, "cv_disjunction": ps[0].get("cv_disjunction")})
            s[0]["transform_permuted_control"] = ctl
        if a.exact:
            top = s[0] if isinstance(s, list) else s
            P = [r for r in rows if r["label"] == a.target]
            N = [r for r in rows if r["label"] != a.target]
            top["exact"] = exact_fit(P, N)
            if not a.no_cv:
                top["exact"]["cv"] = cv_exact(P, N)
                ctl = []
                for sd in PERMUTE_SEEDS:
                    pr = permuted_by_group(rows, sd)
                    pp = [r for r in pr if r["label"] == a.target]
                    pn = [r for r in pr if r["label"] != a.target]
                    xf = exact_fit(pp, pn)
                    ctl.append({"seed": sd, "n_pos": len(pp), "status": xf["status"], "cv": cv_exact(pp, pn)})
                top["exact"]["permuted_control"] = ctl
        text = json.dumps(s, sort_keys=True, indent=1)
        if a.out:
            with open(a.out, "w") as f:
                f.write(text + "\n")
        else:
            print(text)
        mp = a.manifest or (a.out + ".manifest.json" if a.out else None)
        if mp:
            write_manifest(mp, a.traffic, rows, [a.target], [a.out] if a.out else [], tsha, list(argv or sys.argv[1:]), a.dev_half)
        else:
            print("struct0: no --out/--manifest, so no manifest was written", file=sys.stderr)
        return 0
    if not a.out_dir:
        ap.error("--all-labels needs --out-dir")
    os.makedirs(a.out_dir, exist_ok=True)
    counts = {}
    for r in rows:
        counts[r["label"]] = counts.get(r["label"], 0) + 1
    labels = sorted(lab for lab, n in counts.items() if lab in burned and n >= MIN_POS)
    ids = {lab: "L%02d" % (i + 1) for i, lab in enumerate(labels)}
    src = permuted(rows) if a.permuted_control else rows
    summary = []
    for lab in labels:
        cls = label_class(lab)
        if a.only != "all" and cls != a.only:
            continue
        s = structure(src, lab, cv=not a.no_cv)
        s["label_class"] = cls
        with open(os.path.join(a.out_dir, ids[lab] + ".json"), "w") as f:
            json.dump(s, f, sort_keys=True, indent=1)
        summary.append({"id": ids[lab], "class": cls, "n_pos": s["n_pos"], "abstain": s["abstain"], "neg_fp": s.get("neg_fp"),
                        "separated": s.get("separated"), "conj_len": len(s.get("conjunction") or []), "cv": s["cv"]})
    with open(os.path.join(a.out_dir, "labels_map.json"), "w") as f:
        json.dump({ids[lab]: lab for lab in labels}, f, indent=1)
    with open(os.path.join(a.out_dir, "summary.json"), "w") as f:
        json.dump({"only": a.only, "permuted_control": a.permuted_control, "labels": summary}, f, indent=1)
    run_targets = [lab for lab in labels if a.only == "all" or label_class(lab) == a.only]
    write_manifest(a.manifest or os.path.join(a.out_dir, "MANIFEST.json"), a.traffic, rows, run_targets,
                   [os.path.join(a.out_dir, x["id"] + ".json") for x in summary], tsha, list(argv or sys.argv[1:]), a.dev_half)
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
