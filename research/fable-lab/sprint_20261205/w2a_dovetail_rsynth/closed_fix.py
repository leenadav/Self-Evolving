"""Closed-channel fix: stop querying after 3 refusals, then submit first survivor (claim behavioural_on_channel).
Reproduce: python3 closed_fix.py -> results_closed_fix.json"""
import json, rsynth as R
R.MAX_REFUSALS = 3
suite = R.build_suite(); later = [g for g in suite if g['seed'] in (2, 3)]
out = {'B2_later_closed_k3': R.run_method(later, 'B2', None, channel='closed'),
       'B2_later_open_k3': R.run_method(later, 'B2', None, channel='open')}
res = {'summary': {k: R.summarize(v) for k, v in out.items()}, 'rows': out}
for k, v in res['summary'].items(): print(k, v)
json.dump(res, open('results_closed_fix.json', 'w'), indent=1, default=str)
