"""[CORE] The typed host graph (A2_SPEC section 3): nodes, edges, JSON form, and the two placebo transforms (A2-P, A2-L).
Language-free: a language adapter (go_lift.py) fills it. Nothing here names a family, port, constant or site."""
import collections, json, random
from a2_common import GRAPH_SCHEMA, PREDICATE_KINDS

EDGE_TYPES = ("checks", "shadows", "emits", "declares", "exemplifies")


class Graph:
    def __init__(self, root=""):
        self.root = root
        self.files = []          # [{"path", "sha256"}]
        self.nodes = collections.OrderedDict()
        self.edges = []
        self.switches = {}
        self.placebo = None
        self._n = 0

    def add(self, ntype, **attrs):
        self._n += 1
        nid = "n%d" % self._n
        d = {"id": nid, "type": ntype}
        d.update(attrs)
        self.nodes[nid] = d
        return nid

    def edge(self, etype, a, b):
        assert etype in EDGE_TYPES
        self.edges.append({"type": etype, "from": a, "to": b})

    def of(self, ntype):
        return [n for n in self.nodes.values() if n["type"] == ntype]

    def to_json(self):
        return {"schema": GRAPH_SCHEMA, "root": self.root, "files": self.files, "nodes": list(self.nodes.values()), "edges": self.edges,
                "switches": self.switches, "placebo": self.placebo}

    def dump(self, path):
        with open(path, "w") as f:
            json.dump(self.to_json(), f, indent=1, sort_keys=True)


def _group(path):
    return path.rsplit("/", 1)[0] if "/" in path else ""


def placebo_p(g, seed):
    """A2-P: permute Field names and Predicate kinds within each family (the containing directory), same size, meaning destroyed."""
    rng = random.Random(seed)
    for ntype, attr in (("Field", "name"), ("Predicate", "kind")):
        groups = collections.defaultdict(list)
        for n in g.of(ntype):
            groups[_group(n.get("site", "").rsplit(":", 1)[0])].append(n)
        for key in sorted(groups):
            ns = groups[key]
            vals = [n[attr] for n in ns]
            rng.shuffle(vals)
            for n, v in zip(ns, vals):
                n[attr] = v
    g.placebo = "P"


def placebo_l(g, seed):
    """A2-L: reattach each declaration to a different outcome site (never to its own when another exists), and permute the flag values among the catalog families."""
    rng = random.Random(seed)
    outs = sorted(n["id"] for n in g.of("Outcome") if n["class"] != "Identified")
    decls = [n for n in g.of("Declaration") if n.get("source") == "code" and n.get("attached_to")]
    pool = list(outs)
    rng.shuffle(pool)
    used = set()
    for d in sorted(decls, key=lambda n: n["id"]):
        choice = [o for o in pool if o != d["attached_to"] and o not in used] or [o for o in pool if o != d["attached_to"]] or pool
        new = choice[0]
        used.add(new)
        d["attached_to"] = new
    cats = sorted((n for n in g.of("Declaration") if n.get("source") == "catalog"), key=lambda n: n["id"])
    flags = [n.get("flag") for n in cats]
    rng.shuffle(flags)
    for n, f in zip(cats, flags):
        n["flag"] = f
    g.placebo = "L"
