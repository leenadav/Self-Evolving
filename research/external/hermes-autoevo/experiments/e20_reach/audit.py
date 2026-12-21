"""Run with nice python3 -B audit.py SCRATCH_WORKTREE dev|eval on a clean detached copy."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
results = here.parents[1] / 'results'
sys.path.insert(0, str(here.parent / 'e19_revdiff'))
mutate = importlib.import_module('mutate')

w = Path(sys.argv[1]).resolve()
split = sys.argv[2]
assert split in ('dev', 'eval') and w.parent == Path.home() / '.hermes/cache/scratch'
assert (w / '.git').is_file() and not subprocess.check_output(['git', 'status', '--porcelain'], cwd=w)
assert (w / '.git').read_text().startswith('gitdir: /home/hermes/projects/protocol-detector/.git/worktrees/')
assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=w, text=True).strip() == 'e5c0f908c9e5d11252cc2683b68e2b2c4fe3031a'
assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=w, text=True).strip() == ''
cases = w / 'migration/fixtures/cases.json'
assert hashlib.sha256(cases.read_bytes()).hexdigest() == 'a8e34746940e8e2a575c9099247389760c0bfab91831cb727c7fad3a5440bdd7'
fr = w / 'go/internal/protocols/framed'
test = w / 'go/internal/engine/zz_e20_test.go'
probe = (here / 'replay_test.go').read_text()
go = Path.home() / '.local/go/bin/go'
os.environ.update(GOFLAGS='-mod=vendor', GOTOOLCHAIN='local', GOPROXY='off', E20_CASES=str(cases))
prior = json.loads((results / f'e19_{split}.json').read_text())
controls = {r['id'] for r in prior['rows'] if r['fam'] in r['flags']['F']}
unseen = set(prior['equivalent_or_unseen'])
edits = [m for m in mutate.listing(fr) if m['split'] == split and m['id'] not in prior['crashed']]
assert {m['id'] for m in edits} == {r['id'] for r in prior['rows']} - set(prior['crashed'])
os.environ['E20_HINTS'] = ',' + ','.join(sorted({m['fam'] for m in edits})) + ',' if split == 'dev' else ''
files = sorted({m['file'] for m in edits})
original = {f: (fr / f).read_bytes() for f in files}
subprocess.run([go, 'build', '-o', w / 'spans', here / 'spans.go'], cwd=fr, check=True)
spans = subprocess.check_output([w / 'spans', *files], cwd=fr, text=True).splitlines()
selected = {}
for m in edits:
    f = m['file']
    source = original[f].decode()
    pos = len(source[:m['offset']].encode())
    assert original[f][pos:].startswith(m['old'].encode())
    matches = [(int(a), int(b)) for name, a, b, op, rhs in map(str.split, spans)
               if name == f and int(rhs if m['op'] == 'CST' else op) == pos]
    assert len(matches) == 1, m
    a, b = matches[0]
    m['site'] = selected.setdefault((f, a, b), f'{f}:{a}-{b}')


def replay(code, arm):
    test.write_text(code)
    out = w / f'{arm}.jsonl'
    os.environ['E20_OUT'] = str(out)
    subprocess.run([go, 'test', '-count=1', '-run', '^TestE20Replay$', './internal/engine/'], cwd=w / 'go', check=True)
    return [json.loads(line) for line in out.read_text().splitlines()]


helper = fr / 'zz_e20.go'
try:
    plain = replay(probe, 'plain')
    helper.write_text('package framed\nvar E20 map[string]int\nfunc e20(s string, b bool) bool { E20[s]++; return b }\n')
    for f in files:
        data = original[f]
        last = len(data)
        for (name, a, b), site in sorted(selected.items(), reverse=True):
            if name == f:
                assert b <= last
                data = data[:a] + f'e20("{site}", '.encode() + data[a:b] + b')' + data[b:]
                last = a
        (fr / f).write_bytes(data)
    counted = replay(probe.replace('// COUNTER_IMPORT', '"github.com/leenadav/protocol-detector/go/internal/protocols/framed"')
                     .replace('// COUNTER_RESET', 'framed.E20 = hits'), 'counted')
finally:
    for f in files:
        (fr / f).write_bytes(original[f])
    for p in [helper, test, w / 'spans', w / 'plain.jsonl', w / 'counted.jsonl']:
        p.unlink(missing_ok=True)

assert plain and plain == [r[:-1] + [{}] for r in counted]
rows = []
for m in edits:
    key, site, fam = m['id'], m['site'], m['fam']
    counts = [(r[1], r[-1].get(site, 0)) for r in counted]
    own = [n for h, n in counts if h == fam]
    assert own and (key not in controls or sum(own)), key
    group = 'undetected' if key in unseen else 'F' if key in controls else 'other'
    rows.append([key, group, site, len(own), sum(own), sum(n for _, n in counts)])
    if key in unseen:
        print(rows[-1])
zero = [r for r in rows if r[1] == 'undetected' and not r[4]]
print(split, 'fixtures per pass', len(plain), 'calls', 2 * len(plain), 'controls', len(controls),
      'missed edits', len(zero), '/', len(unseen), 'families', len({r[0].split(':')[0] for r in zero}),
      'sites', len({r[2] for r in zero}), '/', len({r[2] for r in rows if r[1] == 'undetected'}),
      'cross-hint differences', sum(r[4] != r[5] for r in rows))
report = ['id,group,site,own_fixtures,own_hits,replay_hits'] + [','.join(map(str, r)) for r in rows]
(results / f'e20_{split}.csv').write_text('\n'.join(report) + '\n')
