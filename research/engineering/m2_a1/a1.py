#!/usr/bin/env python3
"""M2 for arm A1 (prereg rev 7, section 8.1): the frozen A0 M2 plus the fixed repair-template spaces (option E). Emits m2-space/1.

  python3 a1.py --interface interface.json --m1-report report.json --out OUTDIR [m2 options]

The A0 M2 (../m2_pipeline/m2.py) is imported unchanged and run with hooks. A0 already builds disjunct, case_add, set_add,
bound, clone_arm and clone_dispatch candidates. A1 adds the recipe kinds of the M3 generator (theory/M3_TASK_GENERATOR_SPEC.md
section 4.2) that A0 lacks, as fixed syntactic templates applied to the same decision sites with the same acquired values:
  mask_clear  clear one bit of a `& MASK` literal on a decision line, for a bit that some gap value carries  (clear-mask-bit)
  rule_swap   swap an if/elif or case arm with the next arm of the same block                                   (reorder-rules)
  version_branch  copy an arm guarded by an ordered test (<, <=, >, >=) as a new arm with the threshold set to a gap value  (add-version-branch)
add-literal, add-arm, widen-bound, add-table-entry and add-version-branch are A0's disjunct, clone_arm, bound, set_add/case_add and
clone_arm. raise-limit is A0's bound; a limit the host declares is not identified here (that is what A2 adds).
A1 has no host graph, no declaration routing and no field typing: it reads exactly what A0 reads and nothing else, so H-A2-2 compares
A2's typed knowledge against a fixed template space. Target-free: the code names no target, protocol, port, constant or site.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("m2", os.path.join(os.path.dirname(HERE), "m2_pipeline", "m2.py"))
m2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m2)

SCHEMA = "m2-space/1"
MASK_RX = re.compile(r"(?<![&])&(?![&=])\s*(0[xX][0-9a-fA-F]+|\d+)")
ARM_RX = re.compile(r"^\s*(if\b|elif\b|else\s+if\b|\}\s*else\s+if\b|case\b)")
MAX_BITS = 16


def pipeline_sha256():
    """Own files (top-level .py and LOCK.txt) plus the A0 M2 pipeline hash it imports."""
    h = hashlib.sha256()
    for name in sorted(n for n in os.listdir(HERE) if n.endswith(".py") or n == "LOCK.txt"):
        h.update(name.encode() + b"\0")
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read() + b"\0")
    h.update(b"m2:" + m2.pipeline_sha256().encode())
    return h.hexdigest()


def _indent(s):
    return len(s) - len(s.lstrip())


def mask_clear(lines, n, values):
    """[(new_lines, bit, value)] for the `& MASK` literals of line n: clear one set bit that a gap value carries."""
    line = lines[n - 1]
    if m2.BUILD_LINE.match(line):
        return []
    code = re.split(r"//|#", line, maxsplit=1)[0]
    out = []
    for m in MASK_RX.finditer(code):
        mask = m2.parse_int(m.group(1))
        if mask is None or mask <= 0:
            continue
        used = 0
        for v, _ in values:
            if v is not None and v >= 0:
                used |= v & mask
        bits = [b for b in range(mask.bit_length()) if (mask >> b) & 1 and (used >> b) & 1][:MAX_BITS]
        for b in bits:
            nm = m2.fmt_like(mask & ~(1 << b), m.group(1))
            a, e = m.span(1)
            out.append((lines[:n - 1] + [line[:a] + nm + line[e:]] + lines[n:], b, mask & ~(1 << b)))
    return out


def arm_span(lines, n):
    """Lines n..k (1-based, inclusive) of the arm whose head is on line n: the head and the deeper-indented body."""
    ind = _indent(lines[n - 1])
    k = n
    while k < len(lines):
        s = lines[k]
        if s.strip() and _indent(s) <= ind:
            break
        k += 1
    return n, k


def rule_swap(lines, n):
    """[new_lines] swapping the arm headed on line n with the next arm of the same block (if/elif or case)."""
    if not ARM_RX.match(lines[n - 1]) or m2.BUILD_LINE.match(lines[n - 1]):
        return []
    a1, b1 = arm_span(lines, n)
    if b1 >= len(lines) or not ARM_RX.match(lines[b1]) or _indent(lines[b1]) != _indent(lines[n - 1]):
        return []
    a2, b2 = arm_span(lines, b1 + 1)
    first, second = lines[a1 - 1:b1], lines[a2 - 1:b2]
    h1, h2 = first[0], second[0]
    if re.match(r"^\s*if\b", h1) and re.match(r"^\s*elif\b", h2):  # keep the chain well formed
        h1, h2 = h1.replace("if", "elif", 1), h2.replace("elif", "if", 1)
        first, second = [h1] + first[1:], [h2] + second[1:]
    new = lines[:a1 - 1] + second + first + lines[b2:]
    return [new] if new != lines else []


def version_branch(rel, lines, it, v):
    """[new_lines]: a copy of the arm headed on it["line"] (ordered comparison) as the next arm, tested against v."""
    n = it["line"]
    head = lines[n - 1]
    if it["kind"] != "cmp" or it["op"] not in ("<", "<=", ">", ">=") or not ARM_RX.match(head) or v is None or v == it["value"]:
        return []
    if m2.BUILD_LINE.match(head) or v < 0:
        return []
    a, b = it["span"]
    cond = "%s %s %s" % (it["x"], it["op"], m2.fmt_like(v, it["lit"]))
    ind = head[:len(head) - len(head.lstrip())]
    if head.rstrip().endswith("{"):  # brace languages: the copy goes before the closing brace of the arm
        k = n
        while k < len(lines) and not (lines[k].strip().startswith("}") and _indent(lines[k]) == len(ind)):
            k += 1
        if k >= len(lines) or lines[k].strip() != "}" or k - n > 12:
            return []
        new_head = ind + "} else if " + cond + " {"
        return [lines[:k] + [new_head] + lines[n:k] + lines[k:]]
    if rel.endswith(m2.WORD_BOOL):
        a0, k = arm_span(lines, n)
        if k - n > 12:
            return []
        new_head = head[:a] + cond + head[b:]
        new_head = re.sub(r"^(\s*)if\b", r"\1elif", new_head, count=1)
        return [lines[:k] + [new_head] + lines[n:k] + lines[k:]]
    return []


class A1Hooks:
    schema = SCHEMA

    def __init__(self):
        self.pipeline_sha256 = pipeline_sha256
        self.notes = {}

    def acquire(self, gap, knowledge, ctx):
        pass

    def construct(self, src, gap, knowledge, max_candidates):
        cands, seen = [], set()
        note = self.notes.setdefault(gap["gap_id"], {"mask_clear": 0, "rule_swap": 0, "version_branch": 0})
        for site in knowledge["sites"]:
            rel, lines = site["rel"], site["lines"]
            for line_no in sorted({it["line"] for it in site["items"]}):
                variants = [("mask_clear", new, b, v) for new, b, v in mask_clear(lines, line_no, knowledge["values"])]
                variants += [("rule_swap", new, 0, 0) for new in rule_swap(lines, line_no)]
                for it in site["items"]:
                    if it["line"] == line_no:
                        for v, _ in knowledge["values"][:8]:
                            variants += [("version_branch", new, 0, v) for new in version_branch(rel, lines, it, v)]
                for tmpl, new, bit, v in variants:
                    diff = m2.unified(rel, lines, new)
                    h = m2.sha(diff.encode())
                    if h in seen:
                        continue
                    seen.add(h)
                    note[tmpl] += 1
                    cands.append({"candidate_id": "c" + h[:16], "diff": diff, "rel": rel, "new_lines": new, "template": tmpl,
                                  "value": v, "value_source": "code", "line": line_no, "move": 0})
                    if len(cands) >= max_candidates:
                        return cands
        return cands

    def route(self, src, gap, cands):
        return cands, {"policy": [], "architecture": []}

    def write_side(self, gdir, routed):
        pass

    def finish_record(self, rec, gdir, routed, art, comps):
        rec["a1"] = {"templates": ["mask_clear", "rule_swap", "version_branch"], "host_graph": False}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--interface", required=True)
    ap.add_argument("--m1-report", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--run-id", default="run0")
    ap.add_argument("--system-id", default="m2-a1")
    ap.add_argument("--arm", default="R-none", choices=sorted(m2.ARMS))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-values", type=int, default=16)
    ap.add_argument("--max-candidates", type=int, default=200)
    ap.add_argument("--retention-sample", type=int, default=200)
    ap.add_argument("--broker-top", type=int, default=20)
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--llm", default="off", choices=["off"])
    a = ap.parse_args(argv)
    res = m2.run(a, hooks=A1Hooks())
    print(json.dumps(res, sort_keys=True))


if __name__ == "__main__":
    sys.exit(main())
