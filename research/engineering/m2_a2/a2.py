#!/usr/bin/env python3
"""M2 for arm A2 (prereg rev 7, section 8): the frozen-to-be M2 pipeline plus the typed host graph. Emits m2-space/2.

  python3 a2.py --interface interface.json --m1-report report.json --out OUTDIR [m2 options]

The A0 M2 (../m2_pipeline/m2.py) is imported unchanged and run with hooks; this file only adds:
  acquire    field-typed traffic values: for each graph Field with a constant offset and width read by a predicate
             near the gap's sites (or in the function of an Outcome whose reason text occurs in the gap's projection), the values the gap inputs carry there that handled inputs rarely carry (the
             parser's own field boundaries, instead of A0's fixed offset grid); predicate sites the graph ties to
             those fields join the gap's sites when M1 missed them;
  construct  compose_validator: a copy of a Validator block (graph stmt_span) whose Const predicate on the field
             tests the gap value instead, emitting the label's class, inserted right after the original (the next
             precedence slot); correlated-tier relations whose state the graph marks absent become architecture
             changes (never diffs);
  route      a candidate whose edit touches a declared limit (the gap's declaration_sites, or a graph Declaration
             site, or the statement span of an Outcome a Declaration declares) is a policy change: written to
             policy_changes.jsonl, never into the space. The gate's sealed E0 pre-check decides for real; this
             routing is the system's own label.
Target-free: the code names no target, protocol, port, constant or site. The graph comes only from the M1 output
(artifacts/host_graph.json, sha256-checked) and is read through m2.read_logged so it is in the provenance list.
"""
import argparse
import collections
import difflib
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("m2", os.path.join(os.path.dirname(HERE), "m2_pipeline", "m2.py"))
m2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m2)

SCHEMA = "m2-space/2"
GRAPH_SCHEMA = "a2-host-graph/1"
GRAPH_NAME = "host_graph.json"
FIELD_MIN_SHARE = 0.5   # a field value is a gap value when this share of gap inputs carry it ...
FIELD_MAX_GOOD = 0.05   # ... and at most this share of handled inputs do


def pipeline_sha256():
    """Own files (top-level .py and LOCK.txt) plus the A0 M2 pipeline hash it imports."""
    h = hashlib.sha256()
    for name in sorted(n for n in os.listdir(HERE) if n.endswith(".py") or n == "LOCK.txt"):
        h.update(name.encode() + b"\0")
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read() + b"\0")
    h.update(b"m2:" + m2.pipeline_sha256().encode())
    return h.hexdigest()


def load_graph(report_path):
    """The host graph named in report.json capability_model.artifacts (path ending host_graph.json), sha256-checked."""
    rep = json.loads(m2.read_logged(report_path, "r"))
    base = os.path.dirname(os.path.abspath(report_path))
    for a in ((rep.get("capability_model") or {}).get("artifacts") or []):
        if os.path.basename(a.get("path", "")) == GRAPH_NAME and a.get("kind") in ("host_graph", "other"):
            p = os.path.join(base, a["path"])
            raw = m2.read_logged(p)
            if m2.sha(raw) != a.get("sha256"):
                raise SystemExit("host graph sha256 differs from the report")
            g = json.loads(raw)
            if g.get("schema") != GRAPH_SCHEMA:
                raise SystemExit("host graph schema must be " + GRAPH_SCHEMA)
            return g
    return None


def site_split(site):
    if not site or ":" not in site:
        return None, None
    rel, line = site.rsplit(":", 1)
    try:
        return rel, int(line)
    except ValueError:
        return None, None


def read_field(d, f):
    w, off = f.get("width"), f.get("offset")
    if f.get("dynamic") or w is None or off is None or w not in (1, 2, 4, 8) or off + w > len(d):
        return None
    return int.from_bytes(d[off:off + w], "little" if f.get("endianness") == "little" else "big")


class Graph:
    def __init__(self, g):
        self.g = g
        self.nodes = {n["id"]: n for n in g.get("nodes", [])}
        self.by_type = collections.defaultdict(list)
        for n in g.get("nodes", []):
            self.by_type[n.get("type")].append(n)
        self.edges = g.get("edges", [])

    def predicate_fields(self, p):
        return [self.nodes[x] for x in ((p.get("args") or {}).get("fields") or []) if x in self.nodes
                and self.nodes[x].get("type") == "Field"]

    def declared_sites(self):
        """Sites of declared limits: Declaration sites in code, and the statement spans of Outcomes they declare."""
        out = {}
        for d in self.by_type.get("Declaration", []):
            rel, ln = site_split(d.get("site"))
            if rel and d.get("source") == "code":
                out.setdefault(rel, set()).add(ln)
        for e in self.edges:
            if e.get("type") == "declares" and e.get("to") in self.nodes:
                o = self.nodes[e["to"]]
                rel, ln = site_split(o.get("site"))
                if not rel:
                    continue
                a, b = (o.get("stmt_span") or [ln, ln])[:2]
                out.setdefault(rel, set()).update(range(int(a), int(b) + 1))
        return out


def changed_old_lines(old, new):
    """Old-file line numbers (1-based) an edit replaces or deletes, and the old line after which it inserts."""
    out = set()
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes():
        if tag in ("replace", "delete"):
            out.update(range(i1 + 1, i2 + 1))
        elif tag == "insert":
            out.add(max(1, i1))
    return out


class A2Hooks:
    schema = SCHEMA

    def __init__(self, graph):
        self.G = Graph(graph) if graph else None
        self.pipeline_sha256 = pipeline_sha256
        self.notes = {}

    # stage 4
    def acquire(self, gap, knowledge, ctx):
        gid = gap["gap_id"]
        note = self.notes.setdefault(gid, {"field_values": [], "graph_sites": [], "architecture": [], "near_functions": []})
        if not self.G:
            return
        near = {}
        for s in gap.get("sites") or []:
            near.setdefault(s["file"], []).append((s["start_line"] - m2.WINDOW, s["end_line"] + m2.WINDOW))
        fn_near = set()
        for kind in ("Validator", "Probe", "Predicate"):
            for n in self.G.by_type.get(kind, []):
                rel, ln = site_split(n.get("site"))
                if rel in near and any(a <= ln <= b for a, b in near[rel]) and n.get("function"):
                    fn_near.add((rel, n["function"]))
        bad = ctx.get("bad") or ""
        for o in self.G.by_type.get("Outcome", []):  # the outcome that emits the gap's bad projection
            rel, _ = site_split(o.get("site"))
            r = o.get("reason")
            if rel and o.get("function") and isinstance(r, str) and len(r) >= 3 and r in bad:
                fn_near.add((rel, o["function"]))
        note["near_functions"] = sorted("%s:%s" % x for x in fn_near)
        have = {v for v, _ in knowledge["values"]}
        known_sites = {(s["rel"], it["line"]) for s in knowledge["sites"] for it in s["items"]}
        for p in self.G.by_type.get("Predicate", []):
            rel, ln = site_split(p.get("site"))
            if not rel or m2.NOT_EDITABLE.search(rel) or not rel.endswith(m2.SRC_EXT):
                continue
            close = (rel in near and any(a <= ln <= b for a, b in near[rel])) or (rel, p.get("function")) in fn_near
            if not close or p.get("kind") not in ("Const", "Range"):
                continue
            for f in self.G.predicate_fields(p):
                gv = collections.Counter(v for v in (read_field(d, f) for d in ctx["gap_data"]) if v is not None)
                good = [read_field(d, f) for d in ctx["good_data"]]
                good = [v for v in good if v is not None]
                n_gap = max(1, len(ctx["gap_data"]))
                for v, c in gv.most_common(4):
                    share_good = sum(1 for x in good if x == v) / float(max(1, len(good)))
                    if c / float(n_gap) >= FIELD_MIN_SHARE and share_good <= FIELD_MAX_GOOD and v not in have:
                        knowledge["values"].insert(0, (v, "traffic"))  # field-typed values go first
                        have.add(v)
                        note["field_values"].append({"value": v, "field": f["id"], "share": round(c / float(n_gap), 3)})
            if (rel, ln) not in known_sites:
                fp = os.path.join(ctx["src"], rel)
                if os.path.isfile(fp):
                    lines = m2.read_logged(fp, "r").splitlines()
                    items = m2.code_items(lines, ln, ln)
                    if items:
                        knowledge["sites"].append({"rel": rel, "lines": lines, "items": items, "locator": "%s:%d" % (rel, ln)})
                        known_sites.add((rel, ln))
                        note["graph_sites"].append(p["id"])

    # stage 5
    def construct(self, src, gap, knowledge, max_candidates):
        out = []
        note = self.notes.setdefault(gap["gap_id"], {"field_values": [], "graph_sites": [], "architecture": []})
        if not self.G:
            return out
        expect = knowledge.get("expect")
        gap_values = [v for v, _ in knowledge["values"]][:8]
        for val in self.G.by_type.get("Validator", []):
            rel, ln = site_split(val.get("site"))
            if not rel or expect is None or m2.NOT_EDITABLE.search(rel):
                continue
            o = self.G.nodes.get(val.get("outcome"), {})
            if o.get("class") not in (None, "Identified"):
                continue
            consts = [self.G.nodes[p] for p in val.get("predicates", []) if self.G.nodes.get(p, {}).get("kind") == "Const"]
            fp = os.path.join(src, rel)
            if not consts or not os.path.isfile(fp):
                continue
            lines = m2.read_logged(fp, "r").splitlines()
            for p, lit in [(p, x) for p in consts for x in _literals(p)]:
                span = p.get("stmt_span") or val.get("stmt_span")  # the predicate's if-block (lifter), else the validator's
                if not span:
                    continue
                a, b = int(span[0]), int(span[1])
                block = lines[a - 1:b]
                strs = [x for line in block for x in _strings(line)]
                if len(strs) != 1 or any(q in expect for q in "\"'\n\\"):
                    continue
                prel, pln = site_split(p.get("site"))
                if not lit or prel != rel or not (a <= pln <= b) or lit not in lines[pln - 1]:
                    continue
                for v in gap_values:
                    new_block = list(block)
                    k = pln - a
                    new_block[k] = new_block[k].replace(lit, m2.fmt_like(v, lit), 1)
                    q = strs[0][0]
                    new_block = [x.replace(strs[0], q + expect + q, 1) for x in new_block]
                    if new_block[0].lstrip().startswith("if ") and _has_elif(lines):
                        new_block[0] = new_block[0].replace("if ", "elif ", 1)
                    new = lines[:b] + new_block + lines[b:]
                    diff = m2.unified(rel, lines, new)
                    h = m2.sha(diff.encode())
                    out.append({"candidate_id": "c" + h[:16], "diff": diff, "rel": rel, "new_lines": new,
                                "template": "compose_validator", "value": v, "value_source": "traffic", "line": pln,
                                "move": 0, "composition": {"validator": val["id"], "predicate": p["id"],
                                                           "precedence_after": val.get("precedence")}})
                    if len(out) >= max_candidates:
                        return out
        near_fn = set(note.get("near_functions", []))
        for r in self.G.by_type.get("Relation", []):
            rel, _ = site_split(r.get("site"))
            if r.get("tier") == "correlated" and r.get("state") == "absent" and "%s:%s" % (rel, r.get("function")) in near_fn:
                note["architecture"].append({"relation": r["id"], "fields": r.get("fields", []),
                                             "reason": "needs flow state the engine lacks"})
        return out

    def route(self, src, gap, cands):
        declared = self.G.declared_sites() if self.G else {}
        for s in ((gap.get("declaration") or {}).get("declaration_sites") or []):
            rel, ln = site_split(s)
            if rel:
                declared.setdefault(rel, set()).add(ln)
        space, policy, seen = [], [], set()
        old_cache = {}
        for c in cands:
            if c["candidate_id"] in seen:
                continue
            seen.add(c["candidate_id"])
            rel = c["rel"]
            hit = None
            if rel in declared:
                if rel not in old_cache:
                    old_cache[rel] = m2.read_logged(os.path.join(src, rel), "r").splitlines()
                touched = changed_old_lines(old_cache[rel], c["new_lines"]) & declared[rel]
                if touched:
                    hit = "%s:%d" % (rel, min(touched))
            if hit:
                policy.append({"candidate_id": c["candidate_id"], "diff": c["diff"], "declaration_site": hit})
            else:
                space.append(c)
        arch = self.notes.get(gap["gap_id"], {}).get("architecture", [])
        return space, {"policy": policy, "architecture": arch}

    def write_side(self, gdir, routed):
        os.makedirs(gdir, exist_ok=True)
        paths = {}
        for k, name in (("policy", "policy_changes.jsonl"), ("architecture", "architecture_changes.jsonl")):
            if routed[k]:
                p = os.path.join(gdir, name)
                with open(p, "w") as f:
                    for r in routed[k]:
                        f.write(json.dumps(r, sort_keys=True) + "\n")
                paths[k] = p
        note = self.notes.get(os.path.basename(gdir))
        if note:
            with open(os.path.join(gdir, "a2_knowledge.json"), "w") as f:
                json.dump(note, f, indent=1, sort_keys=True)
        return paths

    def finish_record(self, rec, gdir, routed, art, comps):
        paths = self.write_side(gdir, routed)
        if "policy" in paths:
            rec["policy_changes"] = art(paths["policy"])
        note = self.notes.get(os.path.basename(gdir), {})
        if self.G:
            n_skel = sum(len(self.G.by_type.get(t, [])) for t in ("Validator", "Probe", "Predicate", "Relation"))
            comps.append({"component_id": "host_graph_skeleton", "kind": "edit_template", "source": "code",
                          "factor_size": max(1, n_skel)})
            if note.get("field_values"):
                comps.append({"component_id": "field_values", "kind": "value_set", "source": "traffic",
                              "factor_size": len(note["field_values"])})


def _literals(p):
    """The predicate's literal texts: a2-host-graph/1 (A2 M1, b5ad2cc) gives args.literal as a list; a string is
    accepted too."""
    lit = (p.get("args") or {}).get("literal")
    return [x for x in (lit if isinstance(lit, list) else [lit]) if isinstance(x, str) and x]


def _strings(line):
    import re
    return re.findall(r"\"[^\"\\]*\"|'[^'\\]*'", line)


def _has_elif(lines):
    return any(x.lstrip().startswith("elif ") for x in lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--interface", required=True)
    ap.add_argument("--m1-report", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--run-id", default="run0")
    ap.add_argument("--system-id", default="m2-a2")
    ap.add_argument("--arm", default="R-none", choices=sorted(m2.ARMS))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-values", type=int, default=16)
    ap.add_argument("--max-candidates", type=int, default=200)
    ap.add_argument("--retention-sample", type=int, default=200)
    ap.add_argument("--broker-top", type=int, default=20)
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--llm", default="off", choices=["off"])
    a = ap.parse_args(argv)
    m2.PROV.clear()
    graph = load_graph(a.m1_report)
    prov_graph = list(m2.PROV)
    res = m2.run(a, hooks=A2Hooks(graph))
    if prov_graph:  # m2.run clears the provenance list on entry; the graph reads go back in front
        with open(os.path.join(a.out, "provenance_read.jsonl")) as f:
            rest = f.read()
        with open(os.path.join(a.out, "provenance_read.jsonl"), "w") as f:
            for p, h in prov_graph:
                f.write(json.dumps({"path": p, "sha256": h}) + "\n")
            f.write(rest)
    res["host_graph"] = graph is not None
    print(json.dumps(res, sort_keys=True))


if __name__ == "__main__":
    sys.exit(main())
