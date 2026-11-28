#!/usr/bin/env python3
"""Write gate.json, a rule store, witnesses and one promotion request for cmd/gaterun (stdlib only).

usage: make_config.py --work DIR --clone CLONE --verifier verify_retention_v3.py --anchor ANCHOR_BIN --gobin GO
                      [--private DIR] --rule FILE.json [--rule ...] --promote RULE_ID [--from 0 --to 1]

Every rule file is canonical fprim.Rule JSON (one object). All rules are proposed at P0 except the promoted one at --to.
Pins are computed from the files given, so run it where the falsifier's frozen copies live; it never reads the companion.
"""
import argparse, base64, hashlib, json, os, subprocess

V3 = '4d9b257cb5494ba5f8fa51bad64cdeb4cb07a27146769935621d51e7fae56c38'


def fsha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def rsh(tiers, hashes):
    return hashlib.sha256(''.join('%s|%d|%s\n' % (i, tiers[i], hashes[i]) for i in sorted(tiers)).encode()).hexdigest()


def witness(rule):
    """Const-only single-message rule: a window with every constant at its offset (as gate.ConstWitness)."""
    cs = rule.get('Consts') or []
    if not cs or rule.get('Echos') or rule.get('Derives') or rule.get('Checks'):
        return None
    vals = [(c.get('Offset', 0), base64.b64decode(c['Value']), base64.b64decode(c['Mask']) if c.get('Mask') else None) for c in cs]
    w = bytearray(max(o + len(v) for o, v, _ in vals))
    for o, v, m in vals:
        for i, b in enumerate(v):
            mk = m[i] if m else 0xFF
            w[o + i] = (w[o + i] & ~mk & 0xFF) | (b & mk)
    return {'unit': 'witness/' + rule['ID'], 'windows': [base64.b64encode(bytes(w)).decode()]}


def main():
    ap = argparse.ArgumentParser()
    for a in ('--work', '--clone', '--verifier', '--anchor', '--gobin', '--promote'):
        ap.add_argument(a, required=True)
    ap.add_argument('--private', default='')
    ap.add_argument('--rule', action='append', required=True)
    ap.add_argument('--from', dest='frm', type=int, default=0)
    ap.add_argument('--to', type=int, default=1)
    a = ap.parse_args()
    if fsha(a.verifier) != V3:
        raise SystemExit('verifier is not the frozen v3 (%s)' % V3)
    w = os.path.abspath(a.work)
    for d in ('store', 'reports', 'out'):
        os.makedirs(os.path.join(w, d), exist_ok=True)
    hashes, tiers, wit = {}, {}, {}
    for p in a.rule:
        b = open(p, 'rb').read()
        r = json.loads(b)
        h = hashlib.sha256(b).hexdigest()
        open(os.path.join(w, 'store', h + '.json'), 'wb').write(b)
        hashes[r['ID']], tiers[r['ID']] = h, 0
        u = witness(r)
        if u:
            wit[r['ID']] = u
    tiers[a.promote] = a.to
    parent = dict(tiers); parent[a.promote] = a.frm
    req = dict(Rule=a.promote, RuleHash=hashes[a.promote], From=a.frm, To=a.to, Version='e2e', Proposed=tiers, Hashes=hashes,
               RulesetSHA256=rsh(tiers, hashes), ParentRuleset=rsh(parent, hashes))
    json.dump(req, open(os.path.join(w, 'request.json'), 'w'), indent=1)
    json.dump(wit, open(os.path.join(w, 'witness.json'), 'w'), indent=1)
    c = os.path.abspath(a.clone)
    tree = subprocess.check_output(['git', '-C', c, 'rev-parse', 'HEAD^{tree}']).decode().strip()
    cases, content = os.path.join(c, 'migration/fixtures/cases.json'), os.path.join(c, 'migration/fixtures/content.json')
    cfg = dict(Interpreter='/usr/bin/python3', Script=os.path.abspath(a.verifier), PinSHA256=V3,
               Anchor=os.path.abspath(a.anchor), AnchorSHA256=fsha(a.anchor), PublicCases=cases, PublicCasesSHA256=fsha(cases),
               ContentPath=content, ContentSHA256=fsha(content), PrivateDir=a.private, ReportDir=os.path.join(w, 'reports'),
               LedgerPath=os.path.join(w, 'ledger'), MaxQueries=8, TimeoutSeconds=1800, Repo=c, Rev='HEAD', TreeSHA=tree,
               GoBin=os.path.abspath(a.gobin), CacheDir=os.path.join(w, 'gocache'), OutDir=os.path.join(w, 'out'),
               RuleStore=os.path.join(w, 'store'), Witnesses=os.path.join(w, 'witness.json'), Offline=True,
               AnchorD0=fsha(a.anchor))  # D-050: B always compares with the original anchor
    json.dump(cfg, open(os.path.join(w, 'gate.json'), 'w'), indent=1)
    print(os.path.join(w, 'gate.json'), os.path.join(w, 'request.json'))


if __name__ == '__main__':
    main()
