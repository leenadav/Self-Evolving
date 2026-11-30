"""M3 generator: constants, seeded randomness, vocabulary split, development tables.
Implements research/theory/M3_TASK_GENERATOR_SPEC.md (Theorist). Python 3.9, standard library only.
Synthetic throughout: no name, number or format here is taken from any real engine. The real tables P_k, the HMAC secret and the sealed seeds are
held by the protocol falsifier; the tables built here are DEVELOPMENT tables of the same form and must never be used for a sealed run."""
import hashlib, random

SPEC_VERSION = "m3-gen/0.1-dev"
KINDS = ("add-literal", "add-arm", "widen-bound", "raise-limit", "clear-mask-bit", "reorder-rules", "add-version-branch", "add-table-entry")
VRULES = ("v-spec", "v-next", "v-sibling", "v-mode", "v-extreme", "v-doc")
SET_KEYS = (1, 2, 4, 6, 9, 10, 11)        # the gap is a removed element of a set, arm or table
THRESH_KEYS = (3, 5, 7, 8, 12)      # the gap is a narrowed bound, limit, mask or version guard
SOURCE_KEYS = (1, 2, 3, 4, 5, 6, 7, 8)
NEW_KEYS = (9, 10, 11, 12)
PI = (0.25, 0.20, 0.15, 0.12, 0.10, 0.08, 0.06, 0.04)  # key frequencies over keys 1 to 8 (spec 4.3)
R_DEF = ("add-literal", "v-next")

# Admissibility table (the Engineer's definition, spec 4.2 leaves it open; to be reviewed by the Theorist and hash-frozen).
# Set-like keys (1, 2, 4, 6, 9, 10, 11) admit the four value rules that can differ from the truth (v-mode and v-extreme would always equal the removed value, since
# the gap cluster holds a single value) and 6 kinds: 24 recipes. Threshold-like keys (3, 5, 7, 8, 12) admit all six value rules and 3 or 4 kinds: 18 or 24 recipes.
_ALL_SET_VR = ("v-spec", "v-next", "v-sibling", "v-doc")
KIND_SETS = {
    1: tuple(k for k in KINDS if k not in ("widen-bound", "raise-limit")),
    2: tuple(k for k in KINDS if k not in ("clear-mask-bit", "raise-limit")),
    6: tuple(k for k in KINDS if k not in ("widen-bound", "clear-mask-bit")),
    9: tuple(k for k in KINDS if k not in ("raise-limit", "reorder-rules")),
    10: tuple(k for k in KINDS if k not in ("clear-mask-bit", "widen-bound")),
    11: tuple(k for k in KINDS if k not in ("raise-limit", "clear-mask-bit")),
    3: ("widen-bound", "add-literal", "raise-limit", "add-arm"),
    4: tuple(k for k in KINDS if k not in ("raise-limit", "add-version-branch")),
    5: ("raise-limit", "widen-bound", "add-literal", "add-table-entry"),
    7: ("add-version-branch", "reorder-rules", "raise-limit", "widen-bound"),
    8: ("raise-limit", "widen-bound", "add-arm"),
    12: ("widen-bound", "add-literal", "raise-limit", "clear-mask-bit"),
}


# Tier S (rev 6.1): two parity keys. 13 = parity of bit 0 over k = 2 parsed fields, 14 = over k = 3; the key denotes only k. One edit kind, outside KINDS on purpose
# (adding it to KINDS would add it to the kind sets of every legacy key); it is available to every arm equally through the candidate space.
PARITY_KEYS = (13, 14, 15)       # 15 = the placebo P0: one field, no interaction (same flat marginals)
PARITY_ARITY = {13: 2, 14: 3, 15: 1}
PARITY_KIND = "add-parity-clause"
PARITY_FIELDS = ("v", "f", "n", "b")


def parity_combos(key):
    """The declared field combinations of a parity key, in a fixed order: 6 pairs (key 13) or 4 triples (key 14) of the parsed fields."""
    import itertools
    return [list(c) for c in itertools.combinations(PARITY_FIELDS, PARITY_ARITY[key])]


def parity_modulus(key):
    """A candidate value encodes (combination index, c): value = 2 * index + c, so 12 values (key 13), 8 (key 14) or 8 (key 15)."""
    return 2 * len(parity_combos(key))


KIND_SETS[13] = (PARITY_KIND,)
KIND_SETS[14] = (PARITY_KIND,)
KIND_SETS[15] = (PARITY_KIND,)


def admissible(key):
    vr = _ALL_SET_VR if key in SET_KEYS else VRULES
    return [(k, v) for k in KIND_SETS[key] for v in vr]


def sha256_hex(b):
    return hashlib.sha256(b).hexdigest()


def rng_for(*parts):
    """A deterministic RNG from any tuple of parts (stable across runs and platforms)."""
    h = hashlib.sha256("\x1f".join(str(p) for p in parts).encode()).digest()
    return random.Random(int.from_bytes(h[:8], "big"))


# ---- vocabulary and family split ----
_SYL = ["ba", "ke", "ri", "do", "su", "ma", "ti", "no", "la", "ve", "po", "ze", "ha", "mi", "co", "du", "fe", "gi", "ro", "wu", "ny", "ta", "se", "bo", "li", "ku", "pa", "re", "vi", "zo"]


def vocabulary():
    r = random.Random(20261129)
    words = set()
    while len(words) < 900:
        words.add("".join(r.choice(_SYL) for _ in range(r.choice((2, 3)))))
    return sorted(words)


def vocab_part(word):
    """Every word belongs to exactly one part: 'S' (source engines), 'H' (held-out) or 'D' (development)."""
    h = int(hashlib.sha256(("vocab|" + word).encode()).hexdigest(), 16) % 192
    return "S" if h < 96 else ("H" if h < 160 else "D")


# ---- sealed salt of the held-out part (custody) ----
# The public constants below fix S and D completely. The held-out part H as the public constants define it (the 64 combinations left over, the words whose public hash
# falls in 96..159) is "burned: public": anyone with the repository can list it, so it is refused unless a development tool opts in, and it is never decisive.
# A sealed salt, held by the protocol falsifier and never in the repository, replaces what makes an H task unpredictable: its words (generated from the salt, disjoint from
# every public word) and its seeds. S and D are the same with or without a salt.
_SALT = None
_BURNED_OK = False


def set_family_salt(salt):
    """Install (or clear, with None or "") the sealed salt of the held-out part."""
    global _SALT
    _SALT = salt or None


def family_salt_digest():
    """sha256 of the salt in use, for audit records (never the salt itself), or None."""
    return hashlib.sha256(_SALT.encode()).hexdigest() if _SALT else None


def allow_burned_public_h(flag=True):
    """Development self-tests only: allow part H without a salt. Everything built that way is marked h_status 'burned: public'."""
    global _BURNED_OK
    _BURNED_OK = bool(flag)


def h_status():
    """'salted' with a salt installed, else 'burned: public'."""
    return "salted" if _SALT else "burned: public"


def require_h_allowed():
    if _SALT is None and not _BURNED_OK:
        raise PermissionError("part H without a sealed salt is burned: public (derivable from this repository); pass the falsifier's salt")


def part_words(part):
    """The word pool of a part. H with a salt: 400 words generated from the salt, none of them a public word; otherwise the public vocabulary split."""
    if part == "H" and _SALT is not None:
        public = set(vocabulary())
        r = random.Random("%s|vocab-h" % _SALT)
        words = set()
        while len(words) < 400:
            w = "".join(r.choice(_SYL) for _ in range(r.choice((2, 3))))
            if w not in public:
                words.add(w)
        return sorted(words)
    return [w for w in vocabulary() if vocab_part(w) == part]


LAYOUTS, DISPATCH, NAMING, SIZES = ("L1", "L2", "L3", "L4"), ("D1", "D2", "D3", "D4"), ("N1", "N2", "N3"), (6, 12, 20, 30)


def all_families():
    return [(l, d, n, s) for l in LAYOUTS for d in DISPATCH for n in NAMING for s in SIZES]


_FAM_PART = None


def family_part(fam):
    """Exact 96 / 64 / 32 split of the 192 combinations by a seeded shuffle (spec section 2)."""
    global _FAM_PART
    if _FAM_PART is None:
        fs = all_families()
        random.Random(20261129).shuffle(fs)
        _FAM_PART = {}
        for i, f in enumerate(fs):
            _FAM_PART[f] = "S" if i < 96 else ("H" if i < 160 else "D")
    return _FAM_PART[tuple(fam)]


def family_compatible(fam, key):
    """Dispatch constructs bind keys 1, 2 and 6 to dispatch styles; every other key works in every family."""
    d = fam[1]
    if key == 1:
        return d == "D1"          # D1 with set arms (multi-type kinds)
    if key == 2:
        return d in ("D1", "D4")  # equality arms
    if key == 6:
        return d in ("D2", "D3")  # dict entry or rule-table row
    return True


def plantable(key):
    return [x for x in admissible(key) if (key, x) not in NON_PLANTABLE]


def r_def(key):
    """The default recipe at a key: the plantable recipe with the highest cold weight under p_0 (add-literal x4, v-next x2; ties in admissible order).
    R_DEF itself where it is plantable (Theorist ruling: r_def(k) replaces the global default at the threshold keys)."""
    def w0(x):
        return (4.0 if x[0] == "add-literal" else 1.0) * (2.0 if x[1] == "v-next" else 1.0)
    pl = plantable(key)
    return max(pl, key=lambda x: (w0(x), -pl.index(x)))


# ---- development tables P_k (same form as the spec, 4.3) ----
def dev_tables(seed=1, d0=0.25, zipf=1.0):
    r = rng_for("dev-tables", seed)
    keys = SOURCE_KEYS + NEW_KEYS
    qs = [0.9, 0.8, 0.7, 0.6]
    r.shuffle(qs)
    P, modes = {}, {}
    for idx, k in enumerate(keys):
        adm = plantable(k)
        rd = r_def(k)
        cands = [x for x in adm if x != rd and x[1] != "v-sibling"]
        mode = r.choice(cands)
        modes[k] = mode
        others = [x for x in adm if x not in (mode, rd)]
        r.shuffle(others)
        # v-sibling recipes are pushed to the tail of the Zipf order so their total stays under 10 % (spec decision 4)
        others.sort(key=lambda x: x[1] == "v-sibling")
        q = qs[idx % 4]
        w = [1.0 / (i + 1) ** zipf for i in range(len(others))]
        sw = sum(w)
        p = {rd: d0}
        p[mode] = p.get(mode, 0) + (1 - d0) * q
        for x, wi in zip(others, w):
            p[x] = p.get(x, 0) + (1 - d0) * (1 - q) * wi / sw
        P[k] = p
    return P


# ---- non-plantable (key, recipe) pairs (Theorist ruling 5) ----
# At the threshold keys the symptom cluster sits on the single gap value, so the rules v-mode and v-extreme propose the truth whichever rule is planted, and v-next
# (delta 1) proposes it too: no draw can make the value rules disagree on the truth. A scan of all admissible recipes (12 families and seeds each) found 0 buildable tasks for
# exactly these pairs at keys 3, 5, 7, 8 and 12, and no other pair with fewer than 3 of 12. They stay in the candidate space but are dropped from the tables, which are renormalised.
NON_PLANTABLE = frozenset((k, r) for k in THRESH_KEYS for r in admissible(k) if r[1] in ("v-next", "v-mode"))
