"""Summaries for W3 (reads results_w3.json, results_edv0_baselines.json) -> summary_w3.txt"""
import json, math
from collections import Counter, defaultdict
d = json.load(open('results_w3.json')); b = json.load(open('results_edv0_baselines.json'))
L = []
def p(*a): L.append(' '.join(str(x) for x in a))
for meth in ('W3_query', 'W3_noquery'):
    rows = d[meth]; ch = [r['charged'] for r in rows]
    good = ('exact', 'behavioural')
    p(meth, 'n', len(rows), dict(Counter(r['verdict'] for r in rows)),
      'solved<=64(exact/behav)', sum(r['verdict'] in good and r['charged'] <= 64 for r in rows),
      'class_correct<=64', sum(r['verdict'] == 'class_correct' and r['charged'] <= 64 for r in rows),
      'charged mean', round(sum(ch) / len(ch), 2), 'max', max(ch), 'queries total', sum(r['queries'] for r in rows),
      'probes total', sum(r['probes'] for r in rows))
    per = defaultdict(Counter)
    for r in rows: per[r['cls']][r['verdict']] += 1
    for k in sorted(per): p('   ', k, dict(per[k]), 'charged max', max(r['charged'] for r in rows if r['cls'] == k))
for meth in ('B2', 'B1'):
    x = b[meth]; p(meth, 'EDv0', {k: v for k, v in x.items() if k != 'per_class'})
p('--- bits ledger (W3_query rows; N0 = generic single-edit space incl. pool wraps/inserts; Ncons = edits consistent with all readings)')
rows = d['W3_query']; per = defaultdict(list)
for r in rows: per[r['cls']].append(r)
tot = []
for k in sorted(per):
    rs = per[k]
    n0 = [math.log2(r['ledger']['N0']) for r in rs]
    nc = [r['ledger']['N_consistent'] for r in rs]
    bits = [math.log2(r['ledger']['N0']) - math.log2(r['ledger']['N_consistent']) for r in rs if r['ledger']['N_consistent'] > 0]
    tot += bits
    p('   ', k, 'n', len(rs), 'log2N0 mean %.2f' % (sum(n0) / len(n0)), 'Ncons', nc,
      'Nmin', [r['decoded_min'] for r in rs], 'bits mean %.2f' % (sum(bits) / len(bits)) if bits else 'bits n/a (Ncons=0 all)',
      'Ncons=0 gaps', sum(c == 0 for c in nc))
p('   all gaps with Ncons>0: n', len(tot), 'bits mean %.2f min %.2f max %.2f' % (sum(tot) / len(tot), min(tot), max(tot)))
lg = [r['ledger'] for r in rows]
p('--- probe real compute per gap (first probe): sites mean %.1f, bool sites mean %.1f, forced re-executions mean %.0f max %d, values recorded mean %.0f, decoder: edits examined from readings mean %.0f, pruned by localisation mean %.0f' % (
    sum(l['sites'] for l in lg) / len(lg), sum(l['bool_sites'] for l in lg) / len(lg), sum(l['forced_reexec'] for l in lg) / len(lg),
    max(l['forced_reexec'] for l in lg), sum(l['values_recorded'] for l in lg) / len(lg), sum(l['checked_from_readings'] for l in lg) / len(lg),
    sum(l['pruned_by_localisation'] for l in lg) / len(lg)))
p('    fresh node evaluations by decoder (mean per gap): %.0f' % (sum(r['fresh'] for r in rows) / len(rows)))
v = d['validation']
p('--- decoder exactness (uncharged offline): decoded candidates failing dev when built:', sum(x['decoded_failing_dev'] for x in v),
  'of', sum(x['decoded'] for x in v), '; sampled non-decoded passing dev:', sum(x['nondecoded_passing_dev'] for x in v), 'of', sum(x['sampled_nondecoded'] for x in v))
p('--- non-solved rows (W3_query):')
for r in rows:
    if r['verdict'] not in ('exact', 'behavioural'):
        p('   ', r['id'], r['verdict'], r['tier'], 'chg', r['charged'], 'Ncons', r['ledger']['N_consistent'], 'Nmin', r['decoded_min'], r.get('two_edit_trace'), r.get('class_desc'))
p('--- class claims (W3_noquery):')
for r in d['W3_noquery']:
    if r.get('claim') == 'CLASS': p('   ', r['id'], r['verdict'], r['class_desc'], 'Nmin', r['decoded_min'], 'behaviours', r['ledger'].get('pool_behaviours'))
open('summary_w3.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
