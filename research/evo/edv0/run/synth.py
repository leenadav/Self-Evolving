"""SYNTH-1: profile synthesis for a family whose detection rules are absent (dev-only, opt-in, default off).

Design: /mnt/project-files/edv0/synth/SYNTH0_DESIGN.md (rev 0.3; CF review). Input is one or more `structure/1` records for a target
label T (research/evo/edv0/structure/struct0.py, schema frozen at rev 1.1); nothing else describing the family is read. Output is
up to CAP candidates; each candidate is ONE unified diff against the detector tree that
  (1) adds engine/synth_profile.go (the rule registry and the lookup) when the tree has none,
  (2) adds engine/synth_<h>.go: one matcher for T = a disjunction of clauses, each clause a conjunction of predicates taken from a
      record, registered in an init(),
  (3) inserts one generic hook per transport at the engine's "unknown" fall-through (TCP inspector branch where dispatch selected
      no family; the datagram unknown() path), when absent. The anchors are generic call shapes, never family identifiers.
Because the hook sits only on the unknown path it cannot change the answer for a flow another family identifies or rejects.
The rule language (SYNTH0_DESIGN section 3): <= MAX_CLAUSES clauses; <= MAX_PREDS predicates per clause; every constant from a
record. Generated code is plain Go (no shared runtime beyond the registry), so each diff reads alone.

Public-record rule: this module is generic; T and the constants appear only in generated diffs (dev data, project folder)."""
import difflib
import hashlib
import json
import os
import re

SCHEMA = "structure/1"
CAP = 6              # candidates per gap (each built candidate is charged as one check)
MAX_CLAUSES = 4
MAX_PREDS = 12
MIN_UNIQUE = 4       # unique positive payloads per clause (red-team S2a); STRUCT-0 abstains below 4 positives
CAPACITY_BYTES_PER_PAYLOAD = 4   # flag only (S2b): constant bytes per unique positive payload above this -> capacity_high

ENGINE = "go/internal/engine"
REGISTRY_FILE = ENGINE + "/synth_profile.go"
TCP_FILE = ENGINE + "/inspector.go"
UDP_FILE = ENGINE + "/datagram.go"
# Generic anchors (family-neutral call shapes of the unknown fall-through).
TCP_ANCHOR = re.compile(r"^(\s*)if candidate == Unknown \{\s*$")
UDP_ANCHOR = re.compile(r"^func \(d \*Datagram\) unknown\(data \[\]byte, base contracts\.Observation, reason, hint string\) contracts\.Observation \{\s*$")
TCP_HOOK_MARK = "synthIdentify(\"tcp\""
UDP_HOOK_MARK = "synthIdentify(\"udp\""


class Abstain(Exception):
    """SYNTH offers no candidate for this target (reason in args[0]); logged, nothing charged."""


# ------------------------------------------------------------------ records -> clauses
def load_records(paths, target):
    """The structure/1 records for target, in path order; abstained records are dropped. Raises Abstain when none is usable."""
    recs = []
    for p in paths:
        with open(p) as f:
            r = json.load(f)
        if r.get("schema") != SCHEMA:
            raise ValueError("%s: schema %r is not %s" % (p, r.get("schema"), SCHEMA))
        if r.get("target") != target:
            continue
        if r.get("abstain"):
            continue
        recs.append(r)
    if not recs:
        raise Abstain("no usable structure record for the target")
    return recs[:MAX_CLAUSES]


def unique_payloads(rec):
    """Unique positive payloads behind a record: its explicit count when given, else n_pos (an upper bound)."""
    return int(rec.get("n_unique_pos", rec.get("n_pos", 0)))


def _strip(p):
    return {k: v for k, v in p.items() if k not in ("removes", "neg_left")}


def clause_ranks(rec):
    """Ranked clauses for one record (SYNTH0_DESIGN section 4): [full conjunction, shortest separating greedy prefixes (shortest
    first, each strictly shorter than the full one), strict = full + every const/enum position not yet in it]. Deduplicated."""
    conj = [_strip(p) for p in rec.get("conjunction") or []]
    if not conj:
        return []
    full = conj[:MAX_PREDS]
    out = [("full", full)]
    raw = rec["conjunction"]
    for i in range(1, len(raw)):
        if raw[i - 1].get("neg_left") == 0 and i < len(full):
            out.append(("prefix%d" % i, full[:i]))
            break
    have = {(p["pred"], p.get("offset")) for p in full}
    extra = [{"pred": q["kind"], "offset": q["offset"], "values": q["values"]} for q in rec.get("positions") or []
             if (q["kind"], q["offset"]) not in have]
    if extra:
        out.append(("strict", (full + extra)[:MAX_PREDS]))
    seen, ranks = set(), []
    for name, c in out:
        key = json.dumps(c, sort_keys=True)
        if key not in seen:
            seen.add(key)
            ranks.append((name, c))
    # shortest separating prefix first, then full, then strict
    order = {"prefix": 0, "full": 1, "strict": 2}
    ranks.sort(key=lambda nc: order[re.sub(r"\d+$", "", nc[0])])
    return ranks


def constant_bytes(clause):
    n = 0
    for p in clause:
        if p["pred"] in ("const", "enum"):
            n += len(p["values"])
        elif p["pred"] == "prefix":
            n += len(p["hex"]) // 2
    return n


def candidates(recs, cap=CAP):
    """Up to cap candidates: rank r of the disjunction = rank r of each usable record's clause list (a record with fewer ranks
    repeats its last). Records under MIN_UNIQUE unique payloads are not offered (S2a). Each candidate:
    {"rank", "clauses": [[pred...]], "transports", "min_prefix", "constant_bytes", "unique_payloads", "capacity_high", "id"}."""
    usable = [r for r in recs if unique_payloads(r) >= MIN_UNIQUE]
    if not usable:
        raise Abstain("every record has fewer than %d unique positive payloads" % MIN_UNIQUE)
    per = [clause_ranks(r) for r in usable]
    per = [(r, rk) for r, rk in zip(usable, per) if rk]
    if not per:
        raise Abstain("no record has a conjunction")
    depth = max(len(rk) for _, rk in per)
    out, seen = [], set()
    for i in range(depth):
        clauses, names, trans = [], [], set()
        for r, rk in per:
            name, c = rk[min(i, len(rk) - 1)]
            clauses.append(c)
            names.append(name)
            trans.update(r.get("transport") or [])
        key = json.dumps(clauses, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        cb = sum(constant_bytes(c) for c in clauses)
        uniq = sum(unique_payloads(r) for r, _ in per)
        out.append({"rank": "+".join(names), "clauses": clauses, "transports": sorted(trans),
                    "min_prefix": max(min_prefix(c) for c in clauses), "constant_bytes": cb, "unique_payloads": uniq,
                    "capacity_high": cb > CAPACITY_BYTES_PER_PAYLOAD * uniq,
                    "id": hashlib.sha256(key.encode()).hexdigest()[:12]})
        if len(out) >= cap:
            break
    return out


def min_prefix(clause):
    need = 0
    for p in clause:
        k = p["pred"]
        if k in ("const", "enum"):
            need = max(need, p["offset"] + 1)
        elif k == "length_field":
            need = max(need, p["offset"] + (1 if p["order"] == "ber" else p["width"]))
        elif k == "prefix":
            need = max(need, len(p["hex"]) // 2)
        elif k == "len_min":
            need = max(need, p["value"])
    return need


# ------------------------------------------------------------------ Go emission
def _go_bytes(hexs):
    b = bytes.fromhex(hexs)
    return "[]byte{" + ", ".join("0x%02x" % x for x in b) + "}"


def go_expr(p, h):
    """One predicate as a Go boolean expression over p (the message bytes). Transport is handled by the rule, not here."""
    k = p["pred"]
    if k == "transport":
        return None
    if k == "len_min":
        return "len(p) >= %d" % int(p["value"])
    if k == "len_max":
        return "len(p) <= %d" % int(p["value"])
    if k in ("const", "enum"):
        off = int(p["offset"])
        vals = sorted({int(v) for v in p["values"]})
        if not vals or any(v < 0 or v > 255 for v in vals):
            raise ValueError("byte values out of range")
        return "(len(p) > %d && (%s))" % (off, " || ".join("p[%d] == 0x%02x" % (off, v) for v in vals))
    if k == "prefix":
        return "bytes.HasPrefix(p, %s)" % _go_bytes(p["hex"])
    if k == "length_field":
        off, adj = int(p["offset"]), int(p["adjust"])
        if p["order"] == "ber":
            return "synthBER%s(p, %d, %d)" % (h, off, adj)
        w = int(p["width"])
        if w == 1:
            val = "int(p[%d])" % off
        else:
            order = {"big": "BigEndian", "little": "LittleEndian"}[p["order"]]
            fn = {2: "Uint16", 4: "Uint32"}[w]
            val = "int(binary.%s.%s(p[%d:%d]))" % (order, fn, off, off + w)
        return "(len(p) >= %d && %s == len(p)-(%d))" % (off + w, val, adj)
    raise ValueError("predicate kind %r is not in the rule language" % k)


def rule_file(target, cand):
    """The Go source of engine/synth_<id>.go for one candidate."""
    h = cand["id"]
    clauses = []
    uses_ber = uses_bin = uses_bytes = False
    for c in cand["clauses"]:
        exprs = [e for e in (go_expr(p, h) for p in c) if e]
        uses_ber |= any("synthBER" in e for e in exprs)
        uses_bin |= any("binary." in e for e in exprs)
        uses_bytes |= any("bytes." in e for e in exprs)
        clauses.append(" &&\n\t\t".join(exprs) if exprs else "true")
    imports = [x for x, used in (('"bytes"', uses_bytes), ('"encoding/binary"', uses_bin)) if used]
    body = "\n\t".join("if %s {\n\t\treturn true\n\t}" % c for c in clauses)
    src = ["// Code generated by research/evo/edv0/run/synth.py (SYNTH-1, dev-only). DO NOT EDIT.", "", "package engine", ""]
    if imports:
        src += ["import (", *("\t" + i for i in imports), ")", ""]
    src += ["func synthMatch%s(p []byte) bool {" % h, "\t" + body, "\treturn false", "}", ""]
    if uses_ber:
        src += ["func synthBER%s(p []byte, k, adj int) bool {" % h,
                "\tif len(p) <= k {", "\t\treturn false", "\t}",
                "\tb := int(p[k])", "\tif b < 0x80 {", "\t\treturn b == len(p)-adj", "\t}",
                "\tn := b - 0x80", "\tif (n != 1 && n != 2) || len(p) < k+1+n {", "\t\treturn false", "\t}",
                "\tv := 0", "\tfor _, x := range p[k+1 : k+1+n] {", "\t\tv = v<<8 | int(x)", "\t}",
                "\treturn v == len(p)-adj", "}", ""]
    src += ["func init() {",
            "\tsynthRules = append(synthRules, synthRule{label: %s, transports: %s, minPrefix: %d, match: synthMatch%s})"
            % (json.dumps(target), "[]string{" + ", ".join(json.dumps(t) for t in cand["transports"]) + "}", cand["min_prefix"], h),
            "}", ""]
    return "\n".join(src)


REGISTRY_TMPL = """// Code generated by research/evo/edv0/run/synth.py (SYNTH-1, dev-only). DO NOT EDIT.

package engine

import "{contracts}"

// synthRule is one synthesized profile: a matcher over the first client message of a flow the dispatch left unknown.
type synthRule struct {
	label      string
	transports []string
	minPrefix  int
	match      func(p []byte) bool
}

var synthRules []synthRule

// synthIdentify answers identified for the first rule whose transport and matcher accept the message; ok is false otherwise.
func synthIdentify(transport string, p []byte) (contracts.Observation, bool) {
	for _, r := range synthRules {
		ok := false
		for _, t := range r.transports {
			ok = ok || t == transport
		}
		if !ok || len(p) < r.minPrefix || !r.match(p) {
			continue
		}
		label := r.label
		o := contracts.Initial(transport)
		o.Status, o.ApplicationProtocol = contracts.Identified, &label
		o.Reason = "Synthesized profile matched the initial message"
		o.Evidence = []contracts.Evidence{{Field: "protocol", Value: label, Source: "synth:profile", Strength: "structural"}}
		return o, true
	}
	return contracts.Observation{}, false
}
"""

TCP_HOOK = """{ind}\tif o, ok := synthIdentify("tcp", append(append([]byte{{}}, in.prefix...), chunk...)); ok {{
{ind}\t\tin.Metrics.BytesInspected += len(chunk)
{ind}\t\treturn in.finish(o, contracts.Updated)
{ind}\t}}
"""
UDP_HOOK = """\tif o, ok := synthIdentify("udp", data); ok {
\t\treturn o
\t}
"""


def insert_hooks(tcp_src, udp_src, transports):
    """(tcp_src', udp_src') with the hook inserted at each needed anchor (idempotent). Raises Abstain on a missing/ambiguous anchor."""
    out = []
    for src, need, anchor, mark, hook in ((tcp_src, "tcp" in transports, TCP_ANCHOR, TCP_HOOK_MARK, TCP_HOOK),
                                          (udp_src, "udp" in transports, UDP_ANCHOR, UDP_HOOK_MARK, UDP_HOOK)):
        if not need or mark in src:
            out.append(src)
            continue
        lines = src.splitlines(True)
        hits = [i for i, ln in enumerate(lines) if anchor.match(ln.rstrip("\n"))]
        if len(hits) != 1:
            raise Abstain("hook anchor found %d times (need exactly 1)" % len(hits))
        i = hits[0]
        ind = anchor.match(lines[i].rstrip("\n")).group(1) if anchor.groups else ""
        lines.insert(i + 1, hook.format(ind=ind) if "{ind}" in hook else hook)
        out.append("".join(lines))
    return out[0], out[1]


def _udiff(path, old, new):
    a = old.splitlines(True) if old is not None else []
    return "".join(difflib.unified_diff(a, new.splitlines(True), "/dev/null" if old is None else "a/" + path, "b/" + path))


def candidate_diff(tree, target, cand):
    """One unified diff (git-apply / patch -p1 form) against the detector tree at `tree` for this candidate."""
    def read(rel):
        p = os.path.join(tree, rel)
        if not os.path.exists(p):
            return None
        with open(p) as f:
            return f.read()
    tcp, udp = read(TCP_FILE), read(UDP_FILE)
    if tcp is None or udp is None:
        raise Abstain("engine files not found")
    tcp2, udp2 = insert_hooks(tcp, udp, cand["transports"])
    parts = []
    if read(REGISTRY_FILE) is None:
        m = re.search(r'"([^"]*/internal/contracts)"', tcp)
        if not m:
            raise Abstain("contracts import not found in the engine")
        parts.append(_udiff(REGISTRY_FILE, None, REGISTRY_TMPL.replace("{contracts}", m.group(1))))
    rf = ENGINE + "/synth_%s.go" % cand["id"]
    if read(rf) is not None:
        raise Abstain("rule file already present")
    parts.append(_udiff(rf, None, rule_file(target, cand)))
    if tcp2 != tcp:
        parts.append(_udiff(TCP_FILE, tcp, tcp2))
    if udp2 != udp:
        parts.append(_udiff(UDP_FILE, udp, udp2))
    return "".join(parts)


def synthesize(tree, target, record_paths, cap=CAP):
    """[(candidate, diff)] for target, or raises Abstain. Pure: reads the records and the two engine files only."""
    recs = load_records(record_paths, target)
    return [(c, candidate_diff(tree, target, c)) for c in candidates(recs, cap)]


def summary(cands):
    """The ledger form of a candidate list: counts and kinds only (no bytes, no target)."""
    return [{"rank": c["rank"], "id": c["id"], "clauses": len(c["clauses"]),
             "pred_kinds": sorted({p["pred"] for cl in c["clauses"] for p in cl}), "transports": c["transports"],
             "min_prefix": c["min_prefix"], "constant_bytes": c["constant_bytes"], "unique_payloads": c["unique_payloads"],
             "capacity_high": c["capacity_high"]} for c in cands]
