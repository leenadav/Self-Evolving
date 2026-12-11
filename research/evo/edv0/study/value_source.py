"""Value-source meter (rule: build_sprint1/VALUE_SOURCE_RULE.md, with its amendments). Report-only, dev, opt-in; imported by no
loop, harness or adapter code. For each guard literal it counts how the library source of run/operators.one_atom_replace
(cap max_values) relates to the values the guard term took on dev inputs. Counts only; no label, no knowledge list, no E.

  LIB_COMPAT   distinct library values (not the current one, formattable in the literal's style) the operator may pick from
  LIB_EMIT     of those, how many one_atom_replace emits at this literal (<= max_values by construction)
  OBS          distinct int values the term printed (a LOWER BOUND: only inputs that reached the guard)
  OBS_CURRENT  0 or 1: the guard's current constant is among OBS (removed from the partition)
  OBS_OTHER    OBS values that cannot be compared (the literal is a string/char literal)
  cells        (a) in LIB_EMIT, (b) in LIB_COMPAT beyond the cap, (c) in neither; c1 = part of (c) at distance 1 from the constant
"""
import re

from run import operators as OP


def term_span(code, term):
    """Absolute (start, end) of the compared literal of `term` inside `code`, or None."""
    i = code.find(term)
    if i < 0:
        return None
    m = OP.CMP_RE.search(term)
    if not m:
        return None
    return (i + m.start(2), i + m.end(2))


def lib_values(lib, lit):
    """Distinct compatible library values for the literal `lit` (ints or quoted strings), library order, current value excluded,
    unformattable ones dropped. Same compatibility filter as one_atom_replace."""
    cur = OP.parse_lit(lit)
    out, seen = [], set()
    for t, _ in lib.most_common():
        if not (t[:1] == lit[:1] or (t[0].isdigit() and lit[0].isdigit())):
            continue
        v = OP.parse_lit(t)
        if v == cur or v in seen or OP.fmt_like(v, lit) is None:
            continue
        seen.add(v)
        out.append(v)
    return out


def emitted_values(path, lines, line_no, span, lit, lib, max_values=8):
    """Library values one_atom_replace emits for the literal at `span` of line `line_no` (values, in emission order)."""
    old = lines[line_no - 1]
    out = []
    for e in OP.one_atom_replace(path, lines, [line_no], [], lib, max_values):
        if e.get("value_source") != "library":
            continue
        new = e["new"]
        s, t = span
        if new[:s] == old[:s] and new[len(new) - (len(old) - t):] == old[t:]:
            v = OP.parse_lit(new[s:len(new) - (len(old) - t)])
            if v not in out:
                out.append(v)
    return out


def meter_literal(path, lines, g, lib, obs, max_values=8):
    """Counts for one guard g (run/threshold.guards entry). obs: list of int values the term printed (may be empty)."""
    code = lines[g["line"] - 1].split("//", 1)[0]
    span = term_span(code, g["terms"][g["term"]])
    assert span is not None, "literal not found"
    lit = g["lit"]
    cur = OP.parse_lit(lit)
    compat = lib_values(lib, lit)
    emit = emitted_values(path, lines, g["line"], span, lit, lib, max_values)
    distinct = sorted(set(obs))
    is_str = lit.startswith(("\"", "'"))
    other = len(distinct) if is_str else 0
    nums = [] if is_str else distinct
    cur_in = 1 if (not is_str and cur in nums) else 0
    rest = [v for v in nums if v != cur]
    cs = set(compat)
    es = set(emit)
    a = [v for v in rest if v in es]
    b = [v for v in rest if v in cs and v not in es]
    c = [v for v in rest if v not in cs and v not in es]
    c1 = [v for v in c if abs(v - cur) == 1]
    row = {"lib_compat": len(compat), "lib_emit": len(emit), "obs": len(distinct), "obs_current": cur_in, "obs_other": other,
           "a": len(a), "b": len(b), "c": len(c), "c1": len(c1)}
    row["checks"] = {"emit_le_cap": len(emit) <= max_values, "emit_subset_compat": es <= cs,
                     "cells_sum": row["a"] + row["b"] + row["c"] == row["obs"] - row["obs_current"] - row["obs_other"]}
    return row
