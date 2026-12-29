import random, sys
from common import *; from devfmt import *
for f in MAKE:
    r = random.Random(1); o = Oracle(f); fs = [MAKE[f](r) for _ in range(100)]
    ok = o.many(fs); xs, y, g = test_set(fs, o, r); z = [SECOND[f](x) for x in xs]
    print(f, 'orig ok', sum(ok), 'second ok', sum(map(SECOND[f], fs)), 'len', min(map(len, fs)), max(map(len, fs)), 'mutants+ accepted %.2f' % (sum(y) / len(y)), 'second as predictor', '%.3f %.2f %.2f' % bal(y, z))
