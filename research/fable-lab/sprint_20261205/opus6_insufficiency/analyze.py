import json
from collections import Counter, defaultdict
import sys; R = json.load(open(sys.argv[1] if len(sys.argv)>1 else 'results.json'))
cm = Counter((r['truth'], r['verdict']) for r in R)
print('N tasks', len(R), 'inL', sum(r['truth']!='EXPRESSIVE' for r in R))
print('CONFUSION (truth -> verdict):'); [print(' ', k, v) for k, v in sorted(cm.items())]
out = [r for r in R if r['truth']=='EXPRESSIVE']
for kind in sorted(set(r['kind'] for r in out)):
    S=[r for r in out if r['kind']==kind]
    print(kind, 'n=%d'%len(S), 'retained=%d'%sum(r['retained']!='None' for r in S), 'exact=%d'%sum(bool(r['feature_exact_canonical']) for r in S),
          'equal_on_test=%d'%sum(bool(r['feature_equal_on_test']) for r in S), 'acc_mean=%.3f'%(sum(r['rule_acc_test'] for r in S)/len(S)),
          'B1=%d'%sum(bool(r['B1_correct']) for r in S), 'B2=%.3f'%(sum(r['B2_lookup_acc'] for r in S)/len(S)), 'B3=%.3f'%(sum(r['B3_dtreeL_acc'] for r in S)/len(S)),
          'q_mean=%.1f'%(sum(r['queries'] for r in S)/len(S)), 'q_max=%d'%max(r['queries'] for r in S))
for r in R:
    if r['truth']=='EXPRESSIVE' and not r['feature_exact_canonical']:
        print('MISS', r['ti'], r['dom'], r['kind'], r['hidden_feature'], 'ret', r['retained'], 'diag', r['diag'], 'tried', [(t['f'],t['confirmed_pairs'],t['refuted']) for t in r['tried']], 'rank_blind', r['hidden_rank_in_blind'])
for r in R:
    if r['truth']!='EXPRESSIVE':
        print('INL', r['ti'], r['dom'], r['kind'], r['verdict'], r['certificate'], 'ret', r['retained'], 'acc', r['rule_acc_test'], 'B3', r['B3_dtreeL_acc'], 'q', r['queries'], 'nonid', r.get('nonid_rules'), r.get('nonid_queries'), r.get('nonid_resolved'), 'diag', r['diag'], 'tried', [(t['f'],t['confirmed_pairs'],t['refuted']) for t in r['tried']])
ret = [r for r in R if r['retained']!='None']
print('retained total', len(ret), 'of which correct-exact', sum(bool(r['feature_exact_canonical']) for r in ret), 'spurious', [ (r['ti'],r['kind'],r['retained']) for r in ret if not r['feature_exact_canonical']])
print('candidates tried (verification) mean', sum(len(r['tried']) for r in R)/len(R), 'diag fitchecked total', sum(r['diag_fitchecked'] for r in R))
print('blind slice sizes', set(r['blind_slice'] for r in R), 'hidden rank in blind (out tasks)', [r['hidden_rank_in_blind'] for r in out])
print('B1 unlimited picks correct', sum(1 for r in out if r['B1_unlimited_pick'] not in ('None',) and r['B1_unlimited_pick']==r['hidden_feature']), 'of', len(out))
print('total queries', sum(r['queries'] for r in R), 'max', max(r['queries'] for r in R), 'rule_candidates total', sum(r['rule_candidates'] for r in R), 'feature_evals total', sum(r['feature_evals'] for r in R))
