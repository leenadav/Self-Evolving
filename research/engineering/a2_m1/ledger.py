"""[CORE] Intent ledger, M1 stage 1b (A2_SPEC section 4). For each cluster: its terminal outcome (class, reason, site) from the host graph, the declarations
that name that behaviour, and a tag: declared_limit, declared_scope or undeclared. Malformed, Budget and Ambiguous are never excused.
Language-free: it reads the graph, the cluster's projections and, if the arm allows, its labels. It names no family, port, constant or site."""
import collections, json, re

from a2_common import NEVER_EXCUSED
from go_lift import FORMAT_VERB, _reason_pattern


class Ledger:
    def __init__(self, graph, switches):
        self.g = graph
        self.sw = switches
        self.outcomes = [o for o in graph.of("Outcome") if o.get("reason")]
        self.pat = [(re.compile(_reason_pattern(o["reason"])), o) for o in self.outcomes if len(o["reason"]) >= 8]
        self.docs = collections.defaultdict(list)        # outcome id -> doc declaration nodes
        self.examples = collections.defaultdict(list)    # outcome id -> example nodes
        self.declared_code = {}                          # outcome id -> declaration node (the code's own typed refusal)
        by_id = graph.nodes
        for d in graph.of("Declaration"):
            if d.get("source") == "doc" and d.get("attached_to"):
                self.docs[d["attached_to"]].append(d)
            if d.get("source") == "code" and d.get("attached_to"):
                self.declared_code[d["attached_to"]] = d
        for e in graph.of("Example"):
            for ed in graph.edges:
                if ed["type"] == "exemplifies" and ed["from"] == e["id"]:
                    self.examples[ed["to"]].append(e)
        self.hint_families = sorted({d["family"].lower() for d in graph.of("Declaration") if d.get("source") == "catalog" and d.get("flag") is True and d.get("family")})
        self.preds = {p["id"]: p for p in graph.of("Predicate")}
        self.validators = {v["outcome"]: v for v in graph.of("Validator")}
        self.by_id = by_id

    # terminal outcome ---------------------------------------------
    @staticmethod
    def leaves(value):
        try:
            obj = json.loads(value)
        except (ValueError, TypeError):
            return [str(value).strip()]
        out = []

        def walk(o):
            if isinstance(o, str):
                out.append(o)
            elif isinstance(o, dict):
                for k in sorted(o):
                    walk(o[k])
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(obj)
        return out or [str(value).strip()]

    def match(self, projection):
        """Outcome nodes whose reason (literal or format pattern) appears in the projection's string leaves."""
        leaves = self.leaves(projection)
        hits = []
        for rx, o in self.pat:
            if any(rx.search(lf) for lf in leaves):
                hits.append(o)
        # a longer literal is a more specific statement than one it contains
        keep = [o for o in hits if not any(o is not p and len(p["reason"]) > len(o["reason"]) and o["reason"] in p["reason"] for p in hits)]
        return keep

    def narrow(self, cands, decisive_offsets):
        """Reduce candidate sites with the grammar (predicates over decisive byte offsets) and the precedence (first in the early-exit chain)."""
        if len(cands) <= 1:
            return cands
        if self.sw.get("grammar", True) and decisive_offsets:
            def score(o):
                v = self.validators.get(o["id"])
                if not v:
                    return 0
                s = 0
                for pid in v["predicates"]:
                    for fid in self.preds.get(pid, {}).get("args", {}).get("fields", []):
                        f = self.by_id.get(fid, {})
                        if f.get("offset") in decisive_offsets:
                            s += 1
                return s
            best = max(score(o) for o in cands)
            if best > 0:
                cands = [o for o in cands if score(o) == best]
        if self.sw.get("precedence", True) and len(cands) > 1:
            def prec(o):
                v = self.validators.get(o["id"])
                return v.get("precedence") if v and v.get("precedence") is not None else 10 ** 6
            first = min(prec(o) for o in cands)
            if first < 10 ** 6:
                cands = [o for o in cands if prec(o) == first]
        return cands

    # tag ------------------------------------------------------------
    def tag(self, projection, ids, decisive_offsets=(), labels=None):
        """Returns {"tag", "outcome_class", "declaration_sites", "reason", "terminal_sites"}."""
        res = {"tag": "undeclared", "outcome_class": None, "declaration_sites": [], "reason": None, "terminal_sites": []}
        cands = self.match(projection)
        cands = self.narrow(cands, set(decisive_offsets))
        if not cands:
            return res
        classes = {o["class"] for o in cands}
        res["terminal_sites"] = sorted(o["site"] for o in cands)[:8]
        res["reason"] = cands[0]["reason"]
        if len(classes) != 1:
            return res
        cls = next(iter(classes))
        res["outcome_class"] = cls
        if not self.sw.get("ledger", True) or cls in NEVER_EXCUSED:
            return res
        if cls == "Unsupported":
            if all(o["id"] in self.declared_code for o in cands):
                res["tag"] = "declared_limit"
                res["declaration_sites"] = sorted({self.declared_code[o["id"]]["site"] for o in cands})[:8]
            return res
        if cls == "NoDispatch":
            fam = self._hint_family(ids, labels)
            if fam:
                res["tag"] = "declared_limit"
                res["declaration_sites"] = sorted({d["site"] for d in self.g.of("Declaration") if d.get("source") == "catalog" and (d.get("family") or "").lower() == fam})[:8]
                return res
            sites = []
            for o in cands:
                sites += [d["site"] for d in self.docs.get(o["id"], [])]
                if self.sw.get("tests", True):
                    sites += [e["site"] for e in self.examples.get(o["id"], [])]
            if sites:
                res["tag"] = "declared_scope"
                res["declaration_sites"] = sorted(set(sites))[:8]
        return res

    def _hint_family(self, ids, labels):
        """A family flagged requires_hint that the reference labels name for at least 0.8 of the cluster's inputs (R-label arms only)."""
        if not labels or not self.hint_families:
            return None
        votes = collections.Counter()
        n = 0
        for i in ids:
            if i in labels:
                n += 1
                low = re.sub(r"[^a-z0-9]+", " ", str(labels[i]).lower())
                for f in self.hint_families:
                    if re.search(r"(^| )%s( |$)" % re.escape(f), low):
                        votes[f] += 1
        if n and votes:
            f, c = votes.most_common(1)[0]
            if c / float(n) >= 0.8:
                return f
        return None

    # findings -------------------------------------------------------
    def findings(self):
        """Declaration against behaviour. Over-declaration is invisible to any statistic of the data (M08 Prop 1), so only mismatches are reported."""
        out = []
        by_reason = collections.defaultdict(set)
        for o in self.g.of("Outcome"):
            if o.get("reason"):
                by_reason[o["reason"]].add((o["class"], o["site"]))
        for r, cs in sorted(by_reason.items()):
            classes = {c for c, _ in cs}
            if len(classes) > 1:
                out.append({"kind": "reason_with_two_classes", "reason": r, "sites": sorted(s for _, s in cs)[:8], "classes": sorted(classes)})
        for o in self.g.of("Outcome"):
            if o["class"] == "Unsupported" and o["id"] not in self.declared_code:
                out.append({"kind": "unsupported_site_without_declaration", "site": o["site"]})
        return out
