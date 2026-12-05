import json
from collections import Counter
res = json.load(open('results.json'))
want = {'a': 'a', 'b': 'b', 'c': 'c', 'd': 'd'}
for key in ('E1', 'W_half', 'W_half_probe', 'W_half_probeclass', 'W_unif', 'W_unif_probe', 'W_unif_probeclass'):
    tot = Counter()
    for r in res:
        e = r[key]
        tot['correct'] += bool(e['correct']); tot['adm'] += bool(e['admitted'])
        tot['false'] += bool(e['admitted'] and not e['correct']); tot['checks'] += e['checks']
        if key != 'E1':
            tot['queries'] += e['queries']; tot['unch'] += e['unch']
            tot['viol'] += bool(e['viol'])
            if r['kind'] != 'd' and e['verdict'] == 'SUSPECT_LABEL': tot['false_suspect'] += 1
            if e['correct'] and e['attr'] == want[r['kind']]: tot['attr_match_on_correct'] += 1
            if e['correct'] and e['attr'] != want[r['kind']]: tot['attr_mismatch_on_correct'] += 1
            if r['kind'] == 'd' and e['verdict'] == 'SUSPECT_LABEL' and e['suspect_ok']: tot['d_flip_found'] += 1
    print(key, dict(tot))
print('false admissions detail:')
for r in res:
    for key in ('E1', 'W_half', 'W_half_probe', 'W_half_probeclass', 'W_unif', 'W_unif_probe', 'W_unif_probeclass'):
        e = r[key]
        if e['admitted'] and not e['correct']:
            print(' ', r['kind'], r['seed'], key, e.get('attr'), e.get('tag'), 'queries', e.get('queries'))
