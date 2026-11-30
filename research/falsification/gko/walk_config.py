#!/usr/bin/env python3
"""Writes a WALK_CONFIG file for gko_walk.py (see its docstring); its sha256 goes in the freeze list. Usage: walk_config.py OUT TREE SALT_FILE PIPELINE_HASH SITES_FILE... """
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gko_walk as W
TARGETS = [['accept-arm', 8], ['range-relax', 10], ['enum-add', 12], ['k4-arm', 5], ['k5-swap', 8], ['k6-bound-tighten', 6], ['k7-disjunct-drop', 6], ['k8-dispatch-drop', 2], ['k9-refinement-skip', 4], ['k10-reject-arm-drop', 3], ['k11-table-drop', 6]]
def main(a):
    out, tree, salt, pipeline, sites = a[1], a[2], a[3], a[4], a[5:]
    cfg = {'targets': json.loads(os.environ['WALK_TARGETS']) if os.environ.get('WALK_TARGETS') else TARGETS, 'fam_cap': 6,
           'kind_visit_cap': int(os.environ.get('WALK_KIND_CAP', 30)), 'phase2_visit_cap': int(os.environ.get('WALK_P2_CAP', 150)),
           'replay_timeout': W.G.HANG_REPLAY_TIMEOUT, 'analyze_timeout': W.G.ANALYZE_TIMEOUT, 'jobs': 4, 'rejected_sites': json.load(open(os.environ['WALK_REJECTED'])) if os.environ.get('WALK_REJECTED') else [], 'sites': [[os.path.abspath(p), W.sha_file(p)] for p in sites], 'pipeline': pipeline,
           'salt_sha256': hashlib.sha256(bytes.fromhex(open(salt).read().strip())).hexdigest(), 'python': '%d.%d' % sys.version_info[:2],
           'gko_tools_sha256': W.sha_file(os.path.join(W.HERE, 'gko_tools.py')), 'gko_walk_sha256': W.sha_file(os.path.join(W.HERE, 'gko_walk.py')), 'tree_sha': W.tree_sha(tree),
           'argv_note': 'gko_walk.py --config CONFIG --tree TREE --cases CASES --inputs INPUTS --cov COV --d0answers D0ANS --cache CACHE --salt SALT --out OUT'}
    print('salt_sha256 ' + cfg['salt_sha256'] + ' (committed in PREREG_GKO_V2: 719ae5f2d2db92046132965442d24a8c094907cb34336a38704dd3ecacebd2bf)')
    assert cfg['salt_sha256'] == '719ae5f2d2db92046132965442d24a8c094907cb34336a38704dd3ecacebd2bf' or os.environ.get('WALK_TEST'), 'salt does not reproduce the committed hash'
    json.dump(cfg, open(out, 'w'), indent=1, sort_keys=True)
    print(W.sha_file(out))
if __name__ == '__main__': main(sys.argv)
