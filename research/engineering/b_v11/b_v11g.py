"""B-V11g: the second named baseline of the V11 rule (RULE_V11.md amendment 1). Defined now, not tuned, never changed.

It is B-V11's ascending order (b_v11.py, unchanged, sha256 in FREEZE_V11.json) restricted to the g-sites by a stable filter on ".g" in the site id.
Ties and order among g-sites are exactly B-V11's (B-V11 ties by sha256(SALT + site id)), so the filter only deletes non-g sites from the list.
The gap site is always a g-site; if it is not, the task is a miss at every k (rank None).
Chance for B-V11g is that of a uniformly random order of the G g-sites: 1/G for top-1 and min(10, G)/G for top-10.
It reads the same two inputs as B-V11 and nothing else.
  python3 b_v11g.py --traffic traffic.jsonl --sites sites.json
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b_v11 as B  # noqa: E402


def is_g_site(site_id):
    return ".g" in site_id


def rank_g(traffic, spec):
    r = B.rank(traffic, spec, "asc")
    g = [i for i in r["ranked"] if is_g_site(i)]
    return {"ranked": g, "n_g_sites": len(g), "tied_share": r["tied_share"], "unknown_tag_messages": r["unknown_tag_messages"], "messages": r["messages"]}


def g_rank_of(ranked_g, gap_site_id):
    """1-based rank of the gap site among the g-sites, or None when the gap site is not a g-site."""
    return ranked_g.index(gap_site_id) + 1 if gap_site_id in ranked_g else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--sites", required=True)
    a = ap.parse_args()
    traffic = [json.loads(x) for x in open(a.traffic) if x.strip()]
    print(json.dumps(rank_g(traffic, json.load(open(a.sites))), sort_keys=True))


if __name__ == "__main__":
    main()
