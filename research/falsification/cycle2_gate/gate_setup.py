#!/usr/bin/env python3
"""Operator setup for falsifier_gate: builds $FGATE_HOME (pins, D0 source snapshot, D0 binary, frozen corpora).
Private inputs (never committed): the lab corpus (open S_learn sessions) and the frozen public cases.  Counts are printed; payloads stay in $FGATE_HOME."""
import hashlib, json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import falsifier_gate as G

LAB = '/mnt/project-files/e1_corpus/traffic_lab/'
CLEAN = sys.argv[1]            # clean worktree of protocol-detector at 352b00c (its go/ directory is the D0 snapshot)
D0BIN = sys.argv[2]            # the frozen D0 binary
SPACE = sys.argv[3]            # space.json
PUBLIC = sys.argv[4]           # public cases.json (content.json sibling must exist)
H = G.HOME
for d in ('data', 'build', 'tmp', 'attest', 'd0'): os.makedirs(os.path.join(H, d), exist_ok=True)
if not os.path.isdir(os.path.join(H, 'd0src')): shutil.copytree(os.path.join(CLEAN, 'go'), os.path.join(H, 'd0src'))
shutil.copy(SPACE, os.path.join(H, 'space.json')); shutil.copy(D0BIN, os.path.join(H, 'd0', 'protodetect'))
# baseline build of the unmodified snapshot must behave as the frozen D0 binary (asserted below)
r = subprocess.run(['go', 'build', '-o', os.path.join(H, 'd0', 'protodetect_rebuilt'), './cmd/protodetect'], cwd=os.path.join(H, 'd0src'), env=G.go_env(), capture_output=True, text=True)
assert r.returncode == 0, r.stderr[:300]
def case(cid, payload, anchor=False): return {'config': {}, 'expected': {}, 'hint': 'ikev2', 'id': cid, 'kind': 'datagram', 'label': 'ikev2', 'payload': payload.hex()}
# ---- S_learn: the 121 open strongSwan<->strongSwan sessions of batch 2 (IKE rows only)
rows = [json.loads(l) for l in open(LAB + 'manifest_batch2_IKE_OpenVPN_RTMP_WireGuard.jsonl')]
rows = [r for r in rows if r['family'] == 'IKE' and not r['sealed'] and r['server_lineage'] == 'strongSwan' and r['client_lineage'] == 'strongSwan']
with open(os.path.join(H, 'manifest_c2_s_learn.jsonl'), 'w') as f:
    for r in rows: f.write(json.dumps(r, sort_keys=True) + '\n')
learn = {'schema': 1, 'canonicalization': {}, 'reference': {}, 'cases': []}; meta = {}
for r in rows:
    p = LAB + r['dir'] + '/' + r['file']
    out = subprocess.run(['tshark', '-r', p, '-Y', 'udp', '-T', 'fields', '-e', 'udp.dstport', '-e', 'udp.srcport', '-e', 'udp.payload'], capture_output=True, text=True).stdout.splitlines()
    for i, ln in enumerate(out):
        f = ln.split('\t')
        if len(f) < 3 or not f[2]: continue
        if '500' not in (f[0], f[1]) or '4500' in (f[0], f[1]): continue
        cid = 'learn/%s/%s/%d' % (r['dir'].split('__')[-1], r['file'], i); b = bytes.fromhex(f[2])
        learn['cases'].append(case(cid, b)); meta[cid] = {'payload': b.hex(), 'anchor': False}
# ---- public IKE cases (anchor) and bases
pub = json.load(open(PUBLIC)); anchor_cases = [c for c in pub['cases'] if c.get('label') == 'ikev2']
shutil.copy(os.path.join(os.path.dirname(PUBLIC), 'content.json'), os.path.join(H, 'data', 'content.json'))
mono = {'schema': 1, 'canonicalization': {}, 'reference': {}, 'cases': []}; mmeta = {}
for c in anchor_cases:
    cc = dict(c); mono['cases'].append(cc); mmeta[c['id']] = {'payload': c['payload'], 'anchor': True}
# identify bases with D0
D0 = os.path.join(H, 'd0', 'protodetect')
tmp = os.path.join(H, 'tmp', 'setup'); os.makedirs(tmp, exist_ok=True)
json.dump(pub if False else {**{k: v for k, v in pub.items() if k != 'cases'}, 'cases': anchor_cases}, open(os.path.join(tmp, 'pubike.json'), 'w'))
shutil.copy(os.path.join(H, 'data', 'content.json'), os.path.join(tmp, 'content.json'))
res = G.replay(D0, os.path.join(tmp, 'pubike.json'), os.path.join(tmp, 'pubike_r.json'))
bases = [{'id': c['id'], 'payload': c['payload'], 'response': bool(bytes.fromhex(c['payload'])[19] & 0x20)} for c in anchor_cases if G.cls(res[c['id']])[0] == 'identified' and bytes.fromhex(c['payload'])[16:17] != b'\x00' and G.notifies(bytes.fromhex(c['payload'])) is not None]
types = sorted(set(range(16384, 16451)) | {16, 24, 65535, 40000})
for b in bases:
    for t in types:
        for dl in (0, 1, 4, 20):
            p = G.add_notify(bytes.fromhex(b['payload']), t, dl); cid = 'syn/%s/%d/%d' % (b['id'], t, dl)
            mono['cases'].append(case(cid, p)); mmeta[cid] = {'payload': p.hex(), 'anchor': False}
# ---- D0 results, g2, files
for name, doc, mt in (('learn', learn, meta), ('mono', mono, mmeta)):
    cp = os.path.join(H, 'data', name + '_cases.json'); json.dump(doc, open(cp, 'w'))
    shutil.copy(os.path.join(H, 'data', 'content.json'), os.path.join(tmp, 'content.json'))
    r0 = G.replay(D0, cp, os.path.join(H, 'data', name + '_d0_results.json'))
    rb = G.replay(os.path.join(H, 'd0', 'protodetect_rebuilt'), cp, os.path.join(tmp, name + '_rb.json'))
    assert all(G.cls(r0[k]) == G.cls(rb[k]) for k in r0), 'rebuilt D0 differs from the frozen binary on ' + name
    json.dump(mt, open(os.path.join(H, 'data', name + '_meta.json'), 'w'))
    if name == 'learn':
        g2 = [mt[k]['payload'] for k in r0 if G.cls(r0[k])[2] == G.R280]; json.dump(g2, open(os.path.join(H, 'data', 'g2_learn.json'), 'w'))
        print('learn datagrams', len(r0), 'r280 first-failure datagrams', len(g2))
    else: print('mono cases', len(r0), 'of which anchor', sum(1 for m in mt.values() if m['anchor']))
json.dump({'bases': bases}, open(os.path.join(H, 'data', 'conv_cases.json'), 'w')); print('converse bases', len(bases))
# the d0 results files hold a results map only
# ---- pins
files = {'space': 'space.json', 'd0': 'd0/protodetect', 'ikefile': 'd0src/' + G.IKEFILE, 'learn_cases': 'data/learn_cases.json', 'mono_cases': 'data/mono_cases.json',
         'learn_d0': 'data/learn_d0_results.json', 'mono_d0': 'data/mono_d0_results.json', 'g2': 'data/g2_learn.json', 'conv': 'data/conv_cases.json', 's_learn_manifest': 'manifest_c2_s_learn.jsonl'}
pins = {'files': files, 'sha256': {k: G.sha_file(os.path.join(H, v)) for k, v in files.items()}}
json.dump(pins, open(os.path.join(H, 'pins.json'), 'w'), indent=1); print(json.dumps(pins['sha256'], indent=1))
