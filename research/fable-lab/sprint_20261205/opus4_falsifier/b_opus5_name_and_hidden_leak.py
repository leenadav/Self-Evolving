#!/usr/bin/env python3
"""Opus 4 vs opus5_lab: (1) run_lab.py:39 builds Task(vis['id'], ...), so task.name = case id = 'D1-C1-0', which encodes
the fault class; (2) the hidden truth file is at <lab>/hidden/<task.name>.json on the same filesystem, readable by any
in-process learner. This script only READS (no import of their runner, no writes) and shows what a learner could get."""
import json, os, sys
lab = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "opus5_lab")
out = {}
for fn in sorted(os.listdir(os.path.join(lab, "cases"))):
    vis = json.load(open(os.path.join(lab, "cases", fn)))
    name = vis["id"]                                   # what the learner sees as task.name
    cls_from_name = name.split("-")[1]
    hid = json.load(open(os.path.join(lab, "hidden", name + ".json")))
    out[name] = {"cls_from_name": cls_from_name, "hidden_cls": hid.get("cls"), "hidden_keys": sorted(hid)}
agree = sum(v["cls_from_name"].startswith(v["hidden_cls"][:2]) for v in out.values())
print(json.dumps({"n_cases": len(out), "name_reveals_class": agree, "example": next(iter(out.items()))}, indent=1))
