"""Core v2 item 5: the cross-field kind library (ITEM5_DESIGN.md rev 1, sha b5377f0c). Off unless a library is given to the kinds learner.

A KIND is a kinds.py program with its integer leaves opened as holes and its S3 sets opened (refitted on the target's seeds).
build() takes the ADMITTED programs of ONE ledgered field-A run (named by its run sha; never a union over looks) and keeps their kinds:
pins (S3, or S5 over S3) are out by default (RT56 L3); sizes up to SIZE_MAX + 1 (item 3's repair limit) are allowed, and a kind larger
than SIZE_MAX is marked 'extension'. The library is then frozen by sha and KH-ledgered before the target's first question; that is done
outside this module, which only builds, saves, loads and instantiates.

instances(kind, cfg, seeds) fills the holes with every value 0..KMAX, in order: (KMAX + 1) ** holes instances per kind, counted before the
run by planned(). The kinds learner evaluates library instances FIRST and then the ordinary enumeration, skipping any text already
evaluated, so every distinct text counts once toward N_max (RT56 L2). An empty library leaves the learner byte-identical to no library."""
import hashlib
import itertools
import json

from core import kinds as K
from core import repair as R


def open_holes(t):
    """The kind tree: ('k', None) for every integer leaf, ('in', p, None) for every S3 set."""
    op = t[0]
    if op == "k":
        return ("k", None)
    if op in ("len", "pos"):
        return t
    if op == "u":
        _, tp, w, e = t
        return ("u", open_holes(tp), w, e)
    if op == "in":
        return ("in", open_holes(t[1]), None)
    return (op,) + tuple(open_holes(c) for c in t[1:])


def holes(t):
    op = t[0]
    if op == "k":
        return 1 if t[1] is None else 0
    if op in ("len", "pos"):
        return 0
    if op == "u":
        return holes(t[1])
    if op == "in":
        return holes(t[1])
    return sum(holes(c) for c in t[1:])


def _fill(t, vals):
    op = t[0]
    if op == "k":
        return ("k", next(vals)) if t[1] is None else t
    if op in ("len", "pos"):
        return t
    if op == "u":
        _, tp, w, e = t
        return ("u", _fill(tp, vals), w, e)
    if op == "in":
        return ("in", _fill(t[1], vals), t[-1])
    return (op,) + tuple(_fill(c, vals) for c in t[1:])


def _refit(prog, cfg, seeds):
    """Refit the S3 set of an instance on the target's seeds (inside an S5 over its walk positions), as item 1 does."""
    if prog[0] == "in":
        return K.fit_in(cfg, prog[1], seeds)
    if prog[0] == "all" and prog[-1][0] == "in":
        return ("all", prog[1], prog[1 + 1], K.fit_in(cfg, prog[-1][1], seeds, (prog[1], prog[1 + 1])))
    return prog


def instances(kind, cfg, seeds):
    for combo in itertools.product(range(cfg.KMAX + 1), repeat=holes(kind)):
        yield _refit(_fill(kind, iter(combo)), cfg, seeds)


def planned(lib, cfg):
    """Instances the library will evaluate at most, counted before the run (CF): sum of (KMAX + 1) ** holes."""
    return sum((cfg.KMAX + 1) ** holes(e["tree"]) for e in lib["kinds"])


def _to_json(t):
    return [_to_json(c) if isinstance(c, tuple) else c for c in t]


def _from_json(t):
    return tuple(_from_json(c) if isinstance(c, list) else c for c in t)


def build(admitted, run_sha, source, cfg, pins=False):
    """The library of one field-A run: the kinds of its admitted kinds-programs, in admission order, one entry per kind."""
    out, seen = [], set()
    for c in admitted:
        prog = getattr(c.rule, "prog", None)
        if prog is None or (R.is_pin(prog) and not pins):
            continue
        tree = open_holes(prog)
        name = K.kind_of(prog)
        if name in seen or R.size(prog) > cfg.SIZE_MAX + 1:
            continue
        seen.add(name)
        out.append(dict(kind=name, tree=tree, size=R.size(prog), holes=holes(tree), extension=R.size(prog) > cfg.SIZE_MAX,
                        walk=name.startswith(("walk(", "all(")), pin=R.is_pin(prog), source=source))
    return dict(run_sha=run_sha, source=source, pins_in=pins, kinds=out)


def dumps(lib):
    d = dict(lib, kinds=[dict(e, tree=_to_json(e["tree"])) for e in lib["kinds"]])
    return json.dumps(d, sort_keys=True, indent=1)


def loads(text):
    d = json.loads(text)
    d["kinds"] = [dict(e, tree=_from_json(e["tree"])) for e in d["kinds"]]
    return d


def sha(lib):
    return hashlib.sha256(dumps(lib).encode()).hexdigest()


def merge(libs, target):
    """Leave-one-format-out (COMPARE section 4): the library for target T is built from the OTHER formats' runs. Raises if T is among the
    sources. Kinds keep their first source and are listed once; the target and the sources go into the library (and so into its sha)."""
    sources = [lib["source"] for lib in libs]
    if target in sources:
        raise ValueError("leave-one-out: the target %r is among the library's sources" % (target,))
    out, seen = [], set()
    for lib in libs:
        for e in lib["kinds"]:
            if e["kind"] not in seen:
                seen.add(e["kind"]); out.append(e)
    return dict(run_sha=[lib["run_sha"] for lib in libs], source=sources, target=target,
                pins_in=any(lib["pins_in"] for lib in libs), kinds=out)


def report(on, off, admitted_on, admitted_off):
    """The F5 lines for one fold, from the two arms' kinds stats (same share, same seeds) and their ADMITTED candidates (after
    confirmation): both arms' capped/evaluated side by side (CF 3), library-admitted programs, those the library-off arm admitted too
    (reached by ordinary enumeration as well, CF 4), extension-admitted programs apart and an order-only count without them (RT56)."""
    lib = on.get("library") or {}
    off_texts = {c.text for c in admitted_off}
    from_lib = [c for c in admitted_on if getattr(c, "from_library", False)]
    ext = [c for c in from_lib if getattr(c, "from_extension", False)]
    return dict(on=dict(capped=on["capped"], evaluated=on["evaluated"]), off=dict(capped=off["capped"], evaluated=off["evaluated"]),
                library_sha=lib.get("sha"), planned=lib.get("planned"), capped_before_start=lib.get("capped_before_start"),
                admitted_on=len(admitted_on), admitted_off=len(admitted_off),
                admitted_from_library=len(from_lib), from_library_also_reached_off=sum(c.text in off_texts for c in from_lib),
                admitted_from_extension=len(ext), admitted_order_only=len(admitted_on) - len(ext),
                kinds_not_reached=lib.get("kinds_not_reached"), outcome=lib.get("outcome"))
