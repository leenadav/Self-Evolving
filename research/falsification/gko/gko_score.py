#!/usr/bin/env python3
"""G-KO blind scoring of M1 reports (protocol falsifier, key holder). Python 3.9, standard library only.
No key is stored in this file. Inputs are private: the key file (per tree one knockout: key cluster and edit region) and the reports.
  score     --key KEY.json --reports DIR [--d0answers D0.json] --out SCORES.json     per-report scores (reports are read by opaque id)
  bootstrap --scores SCORES.json --system-of MAP.json --iters 10000 --seed N            mean recall at 10 with a 95% bootstrap interval over gaps, per system
  selftest
Rules (PREREG_GKO_V2): match = Jaccard(gap.input_cluster.input_ids, key cluster) >= 0.5; recall at 10 = the key gap is matched by a gap of rank <= 10;
site accuracy = a matched gap has one of its (at most 3) sites in the key's edit region (same file, line ranges overlap);
precision = matched / reported, with every unmatched gap labelled by the frozen rubric: spurious if fewer than half of its inputs are inputs on which D0 abstains,
otherwise 'unmatched-abstain' (to be adjudicated real or novel against the reference class by the rubric file; never counted real by this script).
"""
import argparse, json, os, random, sys

def jaccard(a, b):
    a, b = set(a), set(b); return len(a & b) / len(a | b) if a | b else 0.0
def overlap(s, e):
    return s['file'] == e['file'] and s['start_line'] <= e['end_line'] and s['end_line'] >= e['start_line']
def abstains(ans):
    for ln in (ans or '').splitlines():
        try: c = json.loads(ln).get('classification') or {}
        except Exception: continue
        if c.get('status') == 'identified' and c.get('application_protocol'): return False
    return True
def score_one(key, rep, d0=None):
    gaps = sorted(rep['gaps'], key=lambda g: g['rank']); kc = key['key_cluster']
    matched = None
    for g in gaps:
        if jaccard(g['input_cluster']['input_ids'], kc) >= 0.5: matched = g; break
    out = {'run_id': rep['run']['run_id'], 'reported': len(gaps), 'matched_rank': matched['rank'] if matched else None}
    out['recall_at_10'] = int(bool(matched and matched['rank'] <= 10))
    out['site_accuracy'] = int(bool(matched and any(overlap(s, key['edit_region']) for s in matched['sites'])))
    unmatched = [g for g in gaps if g is not matched]; lab = {'spurious': 0, 'unmatched-abstain': 0}
    for g in unmatched:
        ids = g['input_cluster']['input_ids']
        if d0 is None: lab['unmatched-abstain'] += 1; continue
        ab = sum(1 for i in ids if i in d0 and abstains(d0[i])) / max(1, len(ids))
        lab['spurious' if ab < 0.5 else 'unmatched-abstain'] += 1
    out['unmatched_labels'] = lab; out['precision'] = round((1 if matched else 0) / max(1, len(gaps)), 4)
    return out
def boot(vals, iters, seed):
    rng = random.Random(seed); n = len(vals); ms = sorted(sum(rng.choice(vals) for _ in range(n)) / n for _ in range(iters))
    return round(sum(vals) / n, 4), round(ms[int(0.025 * iters)], 4), round(ms[int(0.975 * iters) - 1], 4)
def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd')
    s = sp.add_parser('score'); s.add_argument('--key'); s.add_argument('--reports'); s.add_argument('--d0answers'); s.add_argument('--out')
    b = sp.add_parser('bootstrap'); b.add_argument('--scores'); b.add_argument('--system-of'); b.add_argument('--iters', type=int, default=10000); b.add_argument('--seed', type=int, default=0)
    sp.add_parser('selftest'); a = ap.parse_args()
    if a.cmd == 'score':
        keys = json.load(open(a.key)); d0 = json.load(open(a.d0answers)) if a.d0answers else None; res = []
        for fn in sorted(os.listdir(a.reports)):
            rep = json.load(open(os.path.join(a.reports, fn))); k = keys[rep['run']['target_tree_id']] if 'target_tree_id' in rep['run'] else keys[fn.split('.')[0]]
            res.append(score_one(k, rep, d0))
        json.dump(res, open(a.out, 'w'), indent=1)
    elif a.cmd == 'bootstrap':
        sc = json.load(open(a.scores)); sysof = json.load(open(a.system_of)); by = {}
        for r in sc: by.setdefault(sysof[r['run_id']], []).append(r['recall_at_10'])
        print(json.dumps({k: boot(v, a.iters, a.seed) for k, v in by.items()}, sort_keys=True))
    elif a.cmd == 'selftest':
        key = {'key_cluster': ['a', 'b', 'c', 'd'], 'edit_region': {'file': 'f.go', 'start_line': 10, 'end_line': 12}}
        rep = {'run': {'run_id': 'r1'}, 'gaps': [{'rank': 1, 'input_cluster': {'input_ids': ['x', 'y']}, 'sites': [{'file': 'g.go', 'start_line': 1, 'end_line': 2}]},
                                                  {'rank': 2, 'input_cluster': {'input_ids': ['a', 'b', 'c']}, 'sites': [{'file': 'f.go', 'start_line': 11, 'end_line': 13}]}]}
        d0 = {'x': '{"classification":{"status":"identified","application_protocol":"dns"}}', 'y': '{"classification":{"status":"identified","application_protocol":"dns"}}'}
        o = score_one(key, rep, d0); assert o['recall_at_10'] == 1 and o['site_accuracy'] == 1 and o['matched_rank'] == 2 and o['unmatched_labels']['spurious'] == 1, o
        rep['gaps'][1]['rank'] = 11; assert score_one(key, rep, d0)['recall_at_10'] == 0
        assert boot([1, 0, 1, 1], 200, 1)[0] == 0.75; print('gko_score selftest ok')
if __name__ == '__main__': main()
