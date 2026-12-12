"""CF ruling (12 Dec): walk-reading copy of DEV_TABLE; differs ONLY in dk3:k1 W3 -> status gt63, pos null."""
import json, sys
src, dst = sys.argv[1], sys.argv[2]
d = json.load(open(src))
n = 0
for u in d["units"]:
    if u.get("gap", "").split()[0] == "dk3:k1":
        r = u["rules"]["W3"]; r["status"] = "gt63"; r["pos"] = None; n += 1
assert n == 1, n
json.dump(d, open(dst, "w"), indent=1, sort_keys=True)
