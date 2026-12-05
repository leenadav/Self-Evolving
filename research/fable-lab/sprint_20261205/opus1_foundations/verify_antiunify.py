"""Least general generalization (Plotkin 1970 / Reynolds 1970 first-order anti-unification)
of repair terms from several gaps -> a schema (candidate new repair operator) with holes.
Repair terms below are ABSTRACT encodings written for this script (not read from EDv0 code).
LGG of one term is the term itself (no generalization from one gap). A schema whose root is
a bare variable is a certificate that the repairs share no structure (no operator to form)."""
import json
def lgg(s, t, tab):
    if s == t: return s
    if isinstance(s, tuple) and isinstance(t, tuple) and len(s) == len(t) and s[0] == t[0]:
        return (s[0],) + tuple(lgg(a, b, tab) for a, b in zip(s[1:], t[1:]))
    if (s, t) not in tab: tab[(s, t)] = '?v%d' % len(tab)
    return tab[(s, t)]
def lgg_all(ts):
    # n-ary LGG via pairing (exact for first-order terms: generalize tuples of subterms)
    def go(xs, tab):
        if all(x == xs[0] for x in xs): return xs[0]
        if all(isinstance(x, tuple) for x in xs) and len({(x[0], len(x)) for x in xs}) == 1:
            return (xs[0][0],) + tuple(go([x[i] for x in xs], tab) for i in range(1, len(xs[0])))
        key = tuple(xs)
        if key not in tab: tab[key] = '?v%d' % len(tab)
        return tab[key]
    tab = {}; return go(list(ts), tab), len(tab)
def size(t): return 1 + sum(size(a) for a in t[1:]) if isinstance(t, tuple) else 1
R = {
 'bound_payload': ('replace', ('lt', ('len', 'payload'), ('const', 37)), ('lt', ('len', 'payload'), ('const', 256))),
 'bound_hdr':     ('replace', ('lt', ('len', 'hdr'), ('const', 12)), ('lt', ('len', 'hdr'), ('const', 20))),
 'valueset_proto':('replace', ('ne', ('field', 'proto'), ('const', 17)), ('ne', ('field', 'proto'), ('const', 6))),
 'registration':  ('insert', ('registry', 'dispatch'), ('entry', '[redacted]')),
 'route':         ('replace', ('route', 'port', ('const', 1883)), ('route', 'port', ('const', 8883))),
}
out = {}
for name, group in {'one_gap': ['bound_payload'], 'two_bounds': ['bound_payload', 'bound_hdr'],
                    'bounds+valueset': ['bound_payload', 'bound_hdr', 'valueset_proto'],
                    'bounds+valueset+route': ['bound_payload', 'bound_hdr', 'valueset_proto', 'route'],
                    'all_incl_registration': list(R)}.items():
    g, nv = lgg_all([R[k] for k in group])
    out[name] = dict(schema=repr(g), schema_size=size(g), holes=nv, inputs_total_size=sum(size(R[k]) for k in group),
                     trivial=isinstance(g, str))
json.dump(out, open('verify_antiunify.json', 'w'), indent=1)
for k, v in out.items(): print(k, v)
