"""taskgen/2 vocabulary loader. A V entry has exactly three PUBLIC fields (key holder, 30 Nov): pid (opaque), atom_kind (the kind this generator instantiates), field_widths.
Everything else about a primitive (offsets, constants, mask, rule, site) is drawn per task from a seeded grid and is not part of V, so tasks that share a pid share nothing else.
V itself is supplied by the key holder (>= 64 entries, hash-committed by them). dev_vocab.json is a DEV vocabulary for tests only and is never used for a pool."""
import hashlib, json
import errors as E

ATOM_KINDS = ("feq", "lenrel", "sum8", "mask_eq", "lt_field")
ENTRY_KEYS = ("pid", "atom_kind", "field_widths")
MIN_V = 64


def load(path, min_size=MIN_V):
    raw = open(path, "rb").read()
    v = json.loads(raw)
    check(v, min_size)
    return v, hashlib.sha256(raw).hexdigest()


def check(v, min_size=MIN_V):
    E.require(isinstance(v, list) and len(v) >= min_size, "V needs at least %d primitives" % min_size, E.VocabularyRefusal)
    seen = set()
    for e in v:
        E.require(tuple(sorted(e)) == tuple(sorted(ENTRY_KEYS)), "a V entry has exactly the public fields %s: %s" % (ENTRY_KEYS, sorted(e)), E.VocabularyRefusal)
        E.require(e["atom_kind"] in ATOM_KINDS, "unknown atom kind %r" % e["atom_kind"], E.VocabularyRefusal)
        E.require(e["pid"] not in seen, "duplicate pid", E.VocabularyRefusal)
        seen.add(e["pid"])
        E.require(isinstance(e["field_widths"], list) and all(w in (1, 2) for w in e["field_widths"]) and len(e["field_widths"]) == WIDTHS[e["atom_kind"]], "bad field_widths for %s" % e["atom_kind"], E.VocabularyRefusal)
    return True


# number of fields each atom kind reads, and the allowed widths (bytes): feq reads target and source of the same width; lenrel a 2-byte target; sum8 a 1-byte target (the range is drawn per task);
# mask_eq and lt_field read two 1-byte fields.
WIDTHS = {"feq": 2, "lenrel": 1, "sum8": 1, "mask_eq": 2, "lt_field": 2}


def make_dev(n=64):
    """The DEV vocabulary: opaque pids, atom kinds cycling, widths fixed by kind (feq alternates 1/2)."""
    out = []
    for i in range(n):
        k = ATOM_KINDS[i % len(ATOM_KINDS)]
        if k == "feq":
            w = 1 + (i // len(ATOM_KINDS)) % 2
            fw = [w, w]
        elif k == "lenrel":
            fw = [2]
        elif k == "sum8":
            fw = [1]
        else:
            fw = [1, 1]
        out.append({"pid": "d" + hashlib.sha256(("dev-vocab:%d" % i).encode()).hexdigest()[:8], "atom_kind": k, "field_widths": fw})
    return out
