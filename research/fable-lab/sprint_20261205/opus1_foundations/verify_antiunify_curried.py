"""Same repairs, operator-as-argument ('cmp', op, lhs, rhs) encoding: shows the LGG schema
depends on the supplied term representation (representation = supplied knowledge)."""
import json
from verify_antiunify import lgg_all, size
C = {
 'bound_payload': ('replace', ('cmp', 'lt', ('len', 'payload'), ('const', 37)), ('cmp', 'lt', ('len', 'payload'), ('const', 256))),
 'bound_hdr':     ('replace', ('cmp', 'lt', ('len', 'hdr'), ('const', 12)), ('cmp', 'lt', ('len', 'hdr'), ('const', 20))),
 'valueset_proto':('replace', ('cmp', 'ne', ('field', 'proto'), ('const', 17)), ('cmp', 'ne', ('field', 'proto'), ('const', 6))),
}
g, nv = lgg_all(list(C.values()))
out = {'bounds+valueset_curried': dict(schema=repr(g), schema_size=size(g), holes=nv)}
json.dump(out, open('verify_antiunify_curried.json', 'w'), indent=1); print(out)
