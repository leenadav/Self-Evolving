#!/usr/bin/env python3
"""HANG-1 report (rules rev 2): classes computed after the run, from each cell's saved dumps and measured values, with the
merged hang_census (#454). usage: hang_report.py TOOLS OUT
Writes OUT/HANG_1_RESULTS.json (counts, classes, shapes, opaque file ids) and OUT/FILE_MAP_INTERNAL.json. A missing or refused
cell, or a cell with an incomplete saved dump, is VOID (not classified)."""
import json, os, sys
tools, outd = sys.argv[1], sys.argv[2]
sys.path.insert(0, tools)
import hang_census as H   # noqa: E402
NOTE = ("rev 2 H1 states, fixed after c01; c01's H5 under the unfixed parser is a tool defect, not a finding. Classes were "
        "computed after the run with the merged tool (#454) and rules rev 2, from the saved dumps and each cell's measured values; "
        "nothing was rerun.")
rows, void = [], {}
for k in range(1, 14):
    cell = "c%02d" % k
    p = os.path.join(outd, cell + ".json")
    if not os.path.exists(p) or "refused" in json.load(open(p)):
        void[cell] = "missing or refused"
        continue
    r = json.load(open(p))
    r.pop("free_gb_start", None)
    if not r.get("build_ok"):
        rows.append(r)
        continue
    internal = json.load(open(os.path.join(outd, cell + "_INTERNAL.json")))
    ef = internal["path"][3:] if internal["path"].startswith("go/") else internal["path"]
    lo, hi = internal["func"]
    classes, bad = [], None
    for e in r["evidence"]:
        if "control" in e:   # dropped by the baseline control
            continue
        terminated = e["term"].startswith("terminated")
        dump = []
        if e.get("exited_before_24s") is None:
            tag = "p%dr" % e["pick"] if e.get("rerun_after_load") else "p%d" % e["pick"]
            dp = os.path.join(outd, "dumps", "%s_%s.txt" % (cell, tag))
            txt = open(dp, errors="replace").read() if os.path.exists(dp) else ""
            dump = H.parse_dump(txt, ef, lo, hi)
            if not dump:
                bad = "incomplete dump (pick %d)" % e["pick"]
                break
        c = H.classify_input(True, terminated, e["cpu_share_6_24s"], dump, load_affected=e.get("load_affected", False))
        where = []
        for g in dump:
            if not g["in_detector"]:
                continue
            f0 = next(((fp, n) for fp, n in g["frames"] if "/go/internal/" in fp), None)
            if f0:
                where.append({"state": g["state"], "file": os.path.basename(f0[0]), "edited_fn": g["in_edited"],
                              "offset": (f0[1] - lo) if g["in_edited"] else None})
        e.update({"class": c, "n_goroutines": len(dump), "detector": where})
        classes.append(c)
    if bad:
        void[cell] = bad
        continue
    cls, votes = H.classify_candidate(True, classes)
    r.update({"class": cls, "votes": votes, "n_valid_inputs": len(classes)})
    rows.append(r)
new, fmap = H.opaque_files(rows)
rep = H.report(new)
rep["note"] = NOTE
rep["void_cells"] = void
rep["rows"] = new
json.dump(rep, open(os.path.join(outd, "HANG_1_RESULTS.json"), "w"), indent=1, sort_keys=True)
json.dump(fmap, open(os.path.join(outd, "FILE_MAP_INTERNAL.json"), "w"), indent=1, sort_keys=True)
print(json.dumps({k: v for k, v in rep.items() if k != "rows"}, sort_keys=True))
