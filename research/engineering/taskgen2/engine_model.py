"""Engine and oracle sources in the public style (helpers _u8/_u16le raising IndexError, one try-block per label rule, a conjunction of FORMs), and a witness builder.
A FORM is a dict; `src(form)` renders it. Forms: eq (u8/u16le == K, optional mask), in (u8 in set), lt (u8 < K), lenfield (u16le@o == len(m)), rel (target op relation of the message).
Standard library only; Python 3.9."""

HELPERS = '''def _u8(m, o):
    if o < 0 or o >= len(m):
        raise IndexError(o)
    return m[o]


def _u16le(m, o):
    if o < 0 or o + 2 > len(m):
        raise IndexError(o)
    return m[o] | (m[o + 1] << 8)
'''


def rd(w, o):
    return "_u8(m, %s)" % hex(o) if w == 1 else "_u16le(m, %s)" % hex(o)


def src(f):
    t = f["t"]
    if t == "eq":
        x = rd(f["w"], f["o"])
        if f.get("mask") is not None:
            x = "(%s & %s)" % (x, hex(f["mask"]))
        return "%s == %s" % (x, hex(f["k"]))
    if t == "in":
        return "%s in (%s)" % (rd(f["w"], f["o"]), ", ".join(hex(k) for k in f["ks"]))
    if t == "lt":
        return "%s < %s" % (rd(1, f["o"]), hex(f["k"]))
    if t == "lenfield":
        return "%s == len(m)" % rd(2, f["o"])
    if t == "rel":
        return rel_src(f)
    raise ValueError(t)


def rel_src(f):
    """The oracle-side relation form of a primitive instance (the fix side)."""
    k, T = f["atom"], rd(f["w"], f["o"])
    if k == "parity":   # tier S: bit 0 of the XOR of 1 to 3 single-byte fields (the target o and the sources in f["srcs"]) equals c
        return "((%s) & 1) == %d" % (" ^ ".join([T] + [rd(1, x) for x in f["srcs"]]), f["c"])
    if k == "feq":
        return "%s == %s" % (T, rd(f["w"], f["ob"]))
    if k == "lenrel":
        return "%s == len(m) - %d" % (T, f["c"])
    if k == "sum8":
        return "%s == (sum(m[%s:%s]) & 0xff)" % (T, hex(f["ob"]), hex(f["oe"]))
    if k == "mask_eq":
        return "(%s & %s) == (%s & %s)" % (T, hex(f["mask"]), rd(1, f["ob"]), hex(f["mask"]))
    if k == "lt_field":
        return "%s < %s" % (T, rd(1, f["ob"]))
    raise ValueError(k)


def render(label_rules, labels, doc="Message classifier. classify(msg: bytes) -> str."):
    """label_rules: list of (label, [forms]). Rules are tried in order; 'unknown' is the default."""
    out = ['"""%s"""' % doc, "", "LABELS = (%s)" % ", ".join(repr(x) for x in list(labels) + ["unknown"]), "", ""]
    out.append(HELPERS + "\n\ndef classify(m):\n    m = bytes(m)")
    for lab, forms in label_rules:
        out.append("    try:\n        if (\n            %s\n        ):\n            return %r\n    except IndexError:\n        pass" % ("\n            and ".join(src(f) for f in forms), lab))
    out.append("    return 'unknown'\n")
    return "\n".join(out)


def compile_src(text):
    ns = {}
    exec(compile(text, "<engine>", "exec"), ns)
    return ns["classify"]


def build_witness(forms, L, rng, free_parity=False):
    """A message of length L on which every form holds (rel forms on the oracle side). eq/in/lenfield/lt are set directly; rel targets are computed last from the source bytes.
    Offsets of different forms must not overlap (the planner allocates them)."""
    m = bytearray(rng.randrange(256) for _ in range(L))
    rels = []
    for f in forms:
        t = f["t"]
        if t == "eq":
            v = f["k"]
            if f.get("mask") is not None:
                v = (m[f["o"]] & ~f["mask"] & 0xff) | v
            for j in range(f["w"]):
                m[f["o"] + j] = (v >> (8 * j)) & 0xff
        elif t == "in":
            m[f["o"]] = rng.choice(f["ks"])
        elif t == "lenfield":
            m[f["o"]], m[f["o"] + 1] = L & 0xff, L >> 8
        elif t == "lt":
            m[f["o"]] = rng.randrange(f["k"])
        elif t == "rel":
            rels.append(f)
    for f in rels:
        k, o, w = f["atom"], f["o"], f["w"]
        if k == "parity":
            # free_parity (tier S): the parity bits stay the coin flips already in m, so the witness satisfies the rule only half the time (its label comes from the oracle);
            # otherwise the target bit is set so that the XOR equals c
            if not free_parity:
                x = f["c"]
                for p in f["srcs"]:
                    x ^= m[p] & 1
                m[o] = (m[o] & ~1 & 0xff) | x
            continue
        if k == "feq":
            for j in range(w):
                m[o + j] = m[f["ob"] + j]
        elif k == "lenrel":
            v = (L - f["c"]) & 0xffff
            m[o], m[o + 1] = v & 0xff, v >> 8
        elif k == "sum8":
            m[o] = sum(m[f["ob"]:f["oe"]]) & 0xff
        elif k == "mask_eq":
            m[o] = (m[o] & ~f["mask"] & 0xff) | (m[f["ob"]] & f["mask"])
        elif k == "lt_field":
            m[f["ob"]] = rng.randrange(1, 256)
            m[o] = rng.randrange(m[f["ob"]])
    return bytes(m)


# ---- direct evaluation of rule objects (no source text): the conformance test compares this with the executed sources ----
def _rd(m, w, o):
    if o < 0 or o + w > len(m):
        raise IndexError(o)
    return m[o] if w == 1 else m[o] | (m[o + 1] << 8)


def form_holds(f, m):
    """Does form f hold on bytes m? A read out of range makes the whole rule fail (IndexError caught by the caller), as in the rendered source."""
    t = f["t"]
    if t == "eq":
        x = _rd(m, f["w"], f["o"])
        if f.get("mask") is not None:
            x &= f["mask"]
        return x == f["k"]
    if t == "in":
        return _rd(m, f["w"], f["o"]) in f["ks"]
    if t == "lt":
        return _rd(m, 1, f["o"]) < f["k"]
    if t == "lenfield":
        return _rd(m, 2, f["o"]) == len(m)
    k, T = f["atom"], _rd(m, f["w"], f["o"])
    if k == "parity":
        x = T
        for p in f["srcs"]:
            x ^= _rd(m, 1, p)
        return (x & 1) == f["c"]
    if k == "feq":
        return T == _rd(m, f["w"], f["ob"])
    if k == "lenrel":
        return T == len(m) - f["c"]
    if k == "sum8":
        _rd(m, 1, f["ob"]); _rd(m, 1, f["oe"] - 1)    # the slice itself never raises, but keep the range-in-message requirement explicit (source: sum(m[a:b]) on a short message just sums fewer bytes)
        return T == (sum(m[f["ob"]:f["oe"]]) & 0xff)
    if k == "mask_eq":
        return (T & f["mask"]) == (_rd(m, 1, f["ob"]) & f["mask"])
    if k == "lt_field":
        return T < _rd(m, 1, f["ob"])
    raise ValueError(k)


def classify_rules(label_rules, m):
    m = bytes(m)
    for lab, forms in label_rules:
        try:
            if all(form_holds(f, m) for f in forms):
                return lab
        except IndexError:
            pass
    return "unknown"
