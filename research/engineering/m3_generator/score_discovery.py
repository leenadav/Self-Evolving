"""Scoring interface of the discovery variant. Sealed with the key: it reads DIR.hidden/key.json, so it belongs with the key, not with the bundle.

  score(ranked_sites, cluster_ids, key) -> {"cluster": {"jaccard", "precision", "recall"}, "site": {"top1_hit", "hit_at_k", "precision", "first_hit_rank"}}

ranked_sites: [(first_line, last_line), ...] in engine.py, best first (or dicts with "start_line" and "end_line"). A site hits when it overlaps one of the key's gap line
spans. cluster_ids: the traffic ids ("t00012") of the system's proposed gap cluster. Site precision is the share of the ranked sites that hit."""
import json, os, sys


def _span(s):
    return (s["start_line"], s["end_line"]) if isinstance(s, dict) else (s[0], s[1])


def score(ranked_sites, cluster_ids, key, k=3):
    truth = set(key["gap_input_ids"]); got = set(cluster_ids)
    inter = len(truth & got)
    cl = {"jaccard": inter / float(len(truth | got)) if truth | got else 1.0, "precision": inter / float(len(got)) if got else 0.0,
          "recall": inter / float(len(truth)) if truth else 1.0}
    spans = [_span(s) for s in ranked_sites]
    hits = [any(a <= tb and ta <= b for ta, tb in key["gap_site_lines"]) for a, b in spans]
    first = next((i + 1 for i, h in enumerate(hits) if h), None)
    st = {"top1_hit": bool(hits and hits[0]), "hit_at_k": any(hits[:k]), "precision": sum(hits) / float(len(hits)) if hits else 0.0, "first_hit_rank": first}
    return {"cluster": cl, "site": st}


if __name__ == "__main__":
    key = json.load(open(os.path.join(sys.argv[1], "key.json")))
    print(json.dumps(score(json.load(open(sys.argv[2]))["sites"], json.load(open(sys.argv[2]))["cluster_ids"], key), indent=1))
