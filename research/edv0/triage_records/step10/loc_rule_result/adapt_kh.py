"""CF-allowed mechanical adapter (12 Dec): KH table -> loc_rule_apply input.
Only: unit source := "kh"; entry source "kh" -> "loop". Nothing else changes."""
import json, sys
src, dst = sys.argv[1], sys.argv[2]
d = json.load(open(src))
for u in d["units"]:
    u["source"] = "kh"
    entries = [u["baseline"]] + list(u["rules"].values())
    for e in entries:
        if e.get("source") == "kh":
            e["source"] = "loop"
json.dump(d, open(dst, "w"), indent=1, sort_keys=True)
