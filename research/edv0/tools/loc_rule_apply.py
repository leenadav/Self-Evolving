"""Apply LOC_SELECTION_RULE (c2586edf) mechanically. Report only: this tool NEVER picks a rule.

Spec: build_sprint1/loc_rule_apply/SPEC.md (486b14e9) with the CF's answers and edits (11 Dec). Input is one or more
JSON files {"rule_sha": "c2586edf", "units": [...]}; each unit:
  gap      a label
  site     the overlap key (a site id or path:span); one site = one unit (clarification 4)
  set      "dev" or "burned"
  source   "dev" (lane-measured) or "kh" (key holder counts: attested, not verified)
  baseline {"status": "le63"|"gt63"|"ND", "pos": int|null, "source": "loop"|"model"}
  rules    {rule: {"covered": bool, "status", "pos", "source", "added_low": int|null, "added_high": int|null}} for every rule
"model" positions are K0-subset LOWER BOUNDS (clarifications 3 and 5): a real position can only be later.

Per rule it prints n, recovered, pushed, NOT DETERMINED, net, dev recovered/pushed, the median added HIGH (n, nulls)
and the verdict on the three pass conditions: net >= 2, dev pushed <= dev recovered, median HIGH <= 300. A pass is
NOT DECISIVE (clause 7) when a figure behind it could still move: a model-sourced le63 (baseline or rule), or null
HIGH figures whose median bounds straddle 300. The pick clause is not applied: the tool prints its inputs and flags
TIE ON NET, TIE ON NET AND MEDIAN HIGH, or NO LOC LEVER. All results: dev, R, SELECTED-ON, counts with n.

  python3 loc_rule_apply.py TABLE.json [TABLE2.json ...] [--json]
  python3 loc_rule_apply.py --self-test
"""
import argparse
import json
import statistics
import sys

RULE_SHA = "c2586edf"
RULES = ("W1", "W2-10", "W2-30", "W2-60", "W3")
STATUSES = ("le63", "gt63", "ND")
SOURCES = ("loop", "model")
NET_MIN, HIGH_MAX, BUDGET = 2, 300, 63


class Refused(ValueError):
    pass


def _check_pos(where, p):
    if p.get("status") not in STATUSES:
        raise Refused("%s: status %r not in %s" % (where, p.get("status"), STATUSES))
    if p.get("source") not in SOURCES:
        raise Refused("%s: source %r not in %s" % (where, p.get("source"), SOURCES))
    pos = p.get("pos")
    if pos is not None:
        if p["status"] == "le63" and pos > BUDGET:
            raise Refused("%s: status le63 but pos %s > %d" % (where, pos, BUDGET))
        if p["status"] == "gt63" and pos <= BUDGET:
            raise Refused("%s: status gt63 but pos %s <= %d" % (where, pos, BUDGET))


def load(tables):
    """tables: list of parsed JSON objects. Returns the concatenated, validated units."""
    units, seen = [], set()
    for t in tables:
        if t.get("rule_sha") != RULE_SHA:
            raise Refused("rule_sha %r is not %s" % (t.get("rule_sha"), RULE_SHA))
        for u in t.get("units") or []:
            g = u.get("gap")
            if not u.get("site"):
                raise Refused("unit %r: empty site" % (g,))
            if u.get("set") not in ("dev", "burned"):
                raise Refused("unit %r: set %r" % (g, u.get("set")))
            if u.get("source") not in ("dev", "kh"):
                raise Refused("unit %r: source %r (dev or kh)" % (g, u.get("source")))
            if (g, u["set"]) in seen:
                raise Refused("duplicate (gap, set) %r" % ((g, u["set"]),))
            seen.add((g, u["set"]))
            _check_pos("unit %r baseline" % (g,), u.get("baseline") or {})
            rules = u.get("rules") or {}
            extra = sorted(set(rules) - set(RULES))
            if extra:
                raise Refused("unit %r: rules outside the fixed list %s" % (g, extra))
            for r in RULES:
                if r not in rules:
                    raise Refused("unit %r: rule %s missing" % (g, r))
                rr = rules[r]
                _check_pos("unit %r %s" % (g, r), rr)
                if rr.get("covered") is False and rr["status"] == "le63":
                    raise Refused("unit %r %s: not covered but le63" % (g, r))
            units.append(u)
    return units


def overlap(units):
    """Clarification 4: a site present in both sets counts once, as its burned row. Returns (kept, dropped dev rows)."""
    burned = {u["site"] for u in units if u["set"] == "burned"}
    kept = [u for u in units if not (u["set"] == "dev" and u["site"] in burned)]
    dropped = [u for u in units if u["set"] == "dev" and u["site"] in burned]
    return kept, dropped


def classify(u, r):
    b, x = u["baseline"]["status"], u["rules"][r]["status"]
    if b == "ND" or x == "ND":
        return "ND"
    if b == "gt63" and x == "le63":
        return "recovered"
    if b == "le63" and x == "gt63":
        return "pushed"
    return "same"


def counts(units, r):
    c = {"n": len(units), "recovered": 0, "pushed": 0, "ND": 0, "same": 0}
    for u in units:
        c[classify(u, r)] += 1
    c["net"] = c["recovered"] - c["pushed"]
    return c


def apply(units):
    kept, dropped = overlap(units)
    dev_kept = [u for u in kept if u["set"] == "dev"]
    dev_all = [u for u in units if u["set"] == "dev"]
    out = {"rule_sha": RULE_SHA, "labels": "dev, R, SELECTED-ON; kh rows attested, not verified; counts with n",
           "n_units": len(kept), "n_kh": sum(1 for u in kept if u["source"] == "kh"),
           "n_dev_source": sum(1 for u in kept if u["source"] == "dev"),
           "dropped_dev_rows": len(dropped), "rules": {}}
    for r in RULES:
        c = counts(kept, r)
        d = counts(dev_kept, r)
        d_pre = counts(dev_all, r)
        highs = [u["rules"][r]["added_high"] for u in kept if u["rules"][r].get("added_high") is not None]
        nulls = len(kept) - len(highs)
        med = statistics.median(highs) if highs else None
        lo = statistics.median(highs + [0] * nulls) if kept else None
        hi = statistics.median(highs + [float("inf")] * nulls) if kept else None
        a_net = c["net"] >= NET_MIN
        a_dev = d["pushed"] <= d["recovered"]
        a_high = med is not None and med <= HIGH_MAX
        passes = a_net and a_dev and a_high
        lb = sum(1 for u in kept if (u["baseline"]["status"] == "le63" and u["baseline"]["source"] == "model")
                 or (u["rules"][r]["status"] == "le63" and u["rules"][r]["source"] == "model")
                 or (classify(u, r) in ("recovered", "pushed")
                     and "model" in (u["baseline"]["source"], u["rules"][r]["source"])))
        straddle = nulls > 0 and lo is not None and lo <= HIGH_MAX < hi
        loop_units = [u for u in kept if u["baseline"]["source"] == "loop" and u["rules"][r]["source"] == "loop"]
        if not passes:
            verdict = "FAIL"
        elif lb or straddle:
            verdict = "PASS, NOT DECISIVE: needs loop-replay confirmation (clause 7)"
        else:
            verdict = "PASS (decisive on the figures given)"
        out["rules"][r] = {
            "n": c["n"], "recovered": c["recovered"], "pushed": c["pushed"], "not_determined": c["ND"], "net": c["net"],
            "net_loop_only": counts(loop_units, r)["net"], "n_loop_only": len(loop_units),
            "dev_recovered": d["recovered"], "dev_pushed": d["pushed"],
            "dev_before_overlap_info": {"recovered": d_pre["recovered"], "pushed": d_pre["pushed"],
                                        "note": "not the rule's count"},
            "median_high": med, "n_high": len(highs), "null_high": nulls,
            "median_high_bounds": [lo, "inf" if hi == float("inf") else hi] if nulls else None, "sum_high_info": sum(highs),
            "cond_net": a_net, "cond_dev": a_dev, "cond_high": a_high,
            "lower_bound_units": lb, "high_bounds_straddle": straddle, "verdict": verdict}
    passing = [r for r in RULES if out["rules"][r]["verdict"] != "FAIL"]
    pick = {"passing": passing}
    if not passing:
        pick["note"] = "NO RULE PASSES -> NO LOC LEVER (per the rule)"
    else:
        best = max(out["rules"][r]["net"] for r in passing)
        top = [r for r in passing if out["rules"][r]["net"] == best]
        if len(top) > 1:
            meds = {out["rules"][r]["median_high"] for r in top}
            pick["note"] = ("TIE ON NET AND MEDIAN HIGH: no pick" if len(meds) == 1
                            else "TIE ON NET: tie-break is the lower median HIGH (shown); no pick made here")
        else:
            pick["note"] = "largest net among passing rules shown; no pick made here"
        pick["top_net"] = {r: {"net": out["rules"][r]["net"], "median_high": out["rules"][r]["median_high"],
                               "sum_high_info": out["rules"][r]["sum_high_info"]} for r in top}
    out["pick_inputs"] = pick
    return out


def render(res):
    lines = ["LOC_SELECTION_RULE %s applied (%s). This tool picks no rule." % (res["rule_sha"], res["labels"]),
             "units after overlap: %d (kh %d, dev-sourced %d); dev rows dropped by overlap: %d"
             % (res["n_units"], res["n_kh"], res["n_dev_source"], res["dropped_dev_rows"]),
             "%-6s %4s %4s %4s %4s %4s %8s %8s %10s %s" % ("rule", "n", "rec", "push", "ND", "net", "dev r/p",
                                                         "medHIGH", "lb_units", "verdict")]
    for r in RULES:
        x = res["rules"][r]
        lines.append("%-6s %4d %4d %4d %4d %4d %8s %8s %10d %s" % (
            r, x["n"], x["recovered"], x["pushed"], x["not_determined"], x["net"],
            "%d/%d" % (x["dev_recovered"], x["dev_pushed"]), x["median_high"], x["lower_bound_units"], x["verdict"]))
        lines.append("       loop-only net %d (n %d); HIGH n %d, null %d%s; sum HIGH %s (info); dev before overlap %d/%d"
                     " (not the rule's count)" % (
                         x["net_loop_only"], x["n_loop_only"], x["n_high"], x["null_high"],
                         ", median bounds %s" % (x["median_high_bounds"],) if x["median_high_bounds"] else "",
                         x["sum_high_info"], x["dev_before_overlap_info"]["recovered"],
                         x["dev_before_overlap_info"]["pushed"]))
    lines.append("pick inputs: %s" % json.dumps(res["pick_inputs"], sort_keys=True))
    return "\n".join(lines)


# ------------------------------------------------------------------ self-test (synthetic only)
def _u(gap, site, st, base, rule_status, source="dev", high=10, bsrc="loop", rsrc="loop", only=None):
    """A synthetic unit: every rule gets rule_status unless `only` names one rule (others = base status)."""
    rules = {}
    for r in RULES:
        s = rule_status if (only is None or r == only) else base
        rules[r] = {"covered": True, "status": s, "pos": None, "source": rsrc,
                    "added_low": 0, "added_high": high}
    return {"gap": gap, "site": site, "set": st, "source": source,
            "baseline": {"status": base, "pos": None, "source": bsrc}, "rules": rules}


def self_test():
    t = {"rule_sha": RULE_SHA, "units": [_u("a", "s1", "burned", "gt63", "le63", "kh"),
                                         _u("b", "s2", "burned", "gt63", "le63", "kh")]}
    res = apply(load([t]))
    assert res["rules"]["W1"]["net"] == 2 and res["rules"]["W1"]["verdict"].startswith("PASS (decisive")
    assert res["pick_inputs"]["note"].startswith("TIE ON NET AND MEDIAN HIGH")
    print("loc_rule_apply self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tables", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if not a.tables:
        ap.error("give at least one table")
    try:
        res = apply(load([json.load(open(p)) for p in a.tables]))
    except Refused as e:
        print("REFUSED: %s" % e, file=sys.stderr)
        return 2
    print(json.dumps(res, indent=1, sort_keys=True) if a.json else render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
