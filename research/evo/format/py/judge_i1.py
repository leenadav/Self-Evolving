"""I1 verdict from run_i1.py's files: python judge_i1.py OUT EXCLUSION.jsonl EXCLUSION_SHA256.
EXCLUSION (KH-ledgered, I1_RULE rev 2.17) lists judged inputs seen in development; the judge drops every listed
input's whole test-file group (the file and all its changed copies) from every row, and reads the exclusion from that
file only. judge2.py unchanged in its counting, plus:
every non-engine row of 'scores' is a rival (so the idea-off arm and both trace rivals bind); the fenced asks are printed
as counts and shares per arm (charged, never run); the 'seen in development' labels and the contaminated-format gate
lines (I1_RULE rev 2.24) and the full, unexcluded scores of the excluded formats are printed; and the descriptive arms (structure layer off, engine 2 without the guard) are printed beside."""
import glob, json, random, re, sys
import numpy as np
D = {}
for p in sorted(glob.glob(sys.argv[1] + '/*_?.json')): x = json.load(open(p)); D.setdefault(x['format'], []).append(x)
import hashlib
EX, EXSHA = sys.argv[2], sys.argv[3]
assert hashlib.sha256(open(EX, 'rb').read()).hexdigest() == EXSHA, 'exclusion file differs from the ledgered sha'
drop = {}
for line in open(EX): e = json.loads(line); drop.setdefault(e['format'], set()).add(e['group'])
import copy
FULL = {f: copy.deepcopy(X) for f, X in D.items() if f in drop}  # the unexcluded copy, for the full scores (CF, rev 2.24)
for f, X in D.items():
    for x in X:
        keep = [i for i, gi in enumerate(x['g']) if gi not in drop.get(f, ())]
        for k in ('y', 'g', 'z'): x[k] = [x[k][i] for i in keep]
        for part in ('scores', 'descriptive'):
            for n in x.get(part, {}): x[part][n] = [x[part][n][i] for i in keep]
    print('EXCLUDED %-7s groups %s, %d judged inputs left' % (f, sorted(drop.get(f, ())), len(X[0]['y'])))
want = 20 if 'midi' in D and 'png' in D else 8
assert len(D) == want and all(sorted(x['build'] for x in X) == [0, 1, 2] for X in D.values()), 'INCOMPLETE: %s' % {f: len(X) for f, X in D.items()}
def ba(y, p, w):
    y = y.astype(float); return ((w * y * p).sum() / max((w * y).sum(), 1e-9) + (w * (1 - y) * (1 - p)).sum() / max((w * (1 - y)).sum(), 1e-9)) / 2
def answers(x, n, y):
    s = np.array(x['scores'][n])
    if n == 'engine': return s >= .5
    return s >= max(sorted(set(s)), key=lambda t: ba(y, s >= t, np.ones(len(y))))  # best level, seen on the test: favours the rival
def ahead(o):  # clearly better: 5 points, or at most half the error; and the interval above 0
    e, r = np.mean(o['engine']), np.mean(o['rival']); return bool((e - r >= .05 or 1 - e <= .5 * (1 - r)) and o['low'] > 0)
learned, carried, measurable, rows, gap = [], [], [], [], {}
for f, X in D.items():
    R = np.random.RandomState(0)
    y, z, g = (np.array(X[0][k]) for k in 'yzg'); one = np.ones(len(y)); names = list(X[0]['scores']); out = {}
    second = ba(y, z, one)
    for lab, L in (('first', y), ('second', z)):
        A = {n: [answers(x, n, L) for x in X] for n in names}; S = {n: [ba(L, a, one) for a in A[n]] for n in names}
        best = max((n for n in names if n != 'engine'), key=lambda n: np.mean(S[n])); d = []
        for _ in range(1000):
            w = np.bincount(R.randint(0, g.max() + 1, g.max() + 1), minlength=g.max() + 1)[g]
            d.append(np.mean([ba(L, a, w) for a in A['engine']]) - np.mean([ba(L, a, w) for a in A[best]]))
        out[lab] = dict(engine=S['engine'], best=best, rival=S[best], low=np.percentile(d, 5), high=np.percentile(d, 95), all={n: round(float(np.mean(S[n])), 3) for n in names})
    a, b = out['first'], out['second']
    ok = np.mean(a['engine']) >= .90 and min(a['engine']) >= .85 and ahead(a)
    gap[f] = np.mean(a['engine']) - np.mean(a['rival'])
    if ok:
        learned.append(f)
        if second >= .85:
            measurable.append(f)
            if ahead(b): carried.append(f)
    print('%-7s %s engine %.3f (%s) best rival %.3f [%s] lead %.3f..%.3f | second parser: agrees %.3f, engine %.3f, best rival %.3f [%s] lead %.3f..%.3f | accepted %.2f, questions %s, rules %s' % (f, 'LEARNED' if ok else '   -   ',
        np.mean(a['engine']), ' '.join('%.3f' % v for v in a['engine']), np.mean(a['rival']), a['best'], a['low'], a['high'], second, np.mean(b['engine']), np.mean(b['rival']), b['best'], b['low'], b['high'], y.mean(), [x['questions'] for x in X], [len(x['rules']) for x in X]))
    print('        ', a['all']); rows.append((np.mean(a['engine']), np.mean(a['rival'])))
    for x in X:
        for s in x['said'] + x['rules'][:1]:
            if 'CRASH' in s or 'exit' in s: print('        ', s)
# which menu entries do a learned format's rules rest on? * = no development format needed the entry (RULE2.md, the table)
MENU = [('* text number, base 8', r'acc \* 8 '), ('* text number, base 10', r'acc \* 10 '), ('* varying-width number (high bit)', r'acc \* 128 '), ('* sum of the record head', r'sum of the record head'),
        ('* until only zeros are left', r'only zeros'), ('* rounding a record to 32 or more', r'rounded up to (32|64|128|256|512)\b'), ('* rounding a record to 2, 4, 8 or 16', r'rounded up to (2|4|8|16)\b'), ('* a fixed head of 64 or more', r'number \+ (64|128|256|512)\b'),
        ('* number of records', r'= number of records'), ('* rules inside records', r'^inside records'), ('* a number of 1, 3 or 8 bytes as jump', r'repeat: read fold\[acc \* 256 \+ byte, \w+ byte highest, [138] bytes'), ('number of 2 or 4 bytes as jump', r'repeat: read fold\[acc \* 256 \+ byte, \w+ byte highest, [24] bytes'),
        ('third factor in the size formula, bits per item (origin bmp)', r'^size at least.*round\(\(.*?\) \* \('), ('size formula by experiment', r'^size at least'), ('smallest size', r'^at least'), ('common checksum', r'crc|adler'), ('fixed bytes', r'^byte'), ('presence and order of records', r'^(a record of type|only |order of)')]
for f in learned:
    if f in ('png', 'bmp', 'wav', 'pcap'): continue
    use = [n for n, p in MENU if sum(any(re.search(p, t) for t in x['rules']) for x in D[f]) >= 2]
    print('ENTRIES %s rests on (in at least 2 of 3 builds): %s' % (f, '; '.join(use))); print('   -> %s' % ('RESTS ON ENTRIES WITHOUT A DEVELOPMENT ORIGIN' if any(n[0] == '*' for n in use) else 'only entries with a development origin'))
star = [f for f in learned if any(n[0] == '*' and sum(any(re.search(p, t) for t in x['rules']) for x in D[f]) >= 2 for n, p in MENU) and f not in ('png', 'bmp', 'wav', 'pcap')]
PASSED = ['png', 'bmp', 'wav', 'pcap']; n = len(D); learned_all = learned; learned = [f for f in learned if f not in PASSED]; carried = [f for f in carried if f not in PASSED]; measurable = [f for f in measurable if f not in PASSED]
print('learned among the four that FORMAT-1 had learned:', [f for f in learned_all if f in PASSED]); need = 3; m = np.mean(rows, 0)
print('mean over formats: engine %.3f, best rival of each format %.3f' % tuple(m))
print('LEARNED %d of %d (needed %d): %s; carried over to the second parser: %d of %d measurable (more than half needed): %s' % (len(learned), n, need, learned, len(carried), len(measurable), carried))
strict = [f for f in learned if gap[f] >= .05]
print('development formats among them: %s; formats of FORMAT-1\'s test: %s; under the first bar (0.05 above the best rival only): %d' % ([f for f in learned if f in ('gif', 'gzip', 'jpeg', 'lz4', 'bplist')], [f for f in learned if f not in ('gif', 'gzip', 'jpeg', 'lz4', 'bplist')], len(strict)))
print('learned by the half-error clause alone: %s; learned with entries that no development format needed: %s; 16 formats were tried, so 3 is a weak signal' % ([f for f in learned if f not in strict], star))
fence = sum(a.get('fenced', 0) for X in D.values() for x in X for a in x.get('arms', {}).values())
print('fence: judged files that an engine or rival asked about (charged, answered refused, never run): %d' % fence)
for f, X in sorted(D.items()):  # CF (I1_RULE rev 2.9): fence share, guard and plain re-check per format, build and arm
    for x in sorted(X, key=lambda x: x['build']):
        for n, a in x.get('arms', {}).items():
            sh = a.get('fenced', 0) / max(1, a.get('share_base', a.get('questions', 0)))
            print('ARM %-7s b%d %-40s fenced %4d share %.4f%s | guard unasked %s | plain re-check (asked, disagree) %s' % (
                f, x['build'], n[:40], a.get('fenced', 0), sh, ' FLAG>0.5%' if sh > .005 else '', a.get('guard_unasked'), a.get('plain_recheck')))
    flagged = sorted({n for x in X for n, a in x.get('arms', {}).items() if a.get('fenced', 0) / max(1, a.get('share_base', a.get('questions', 0))) > .005})
    dis = sum((a.get('plain_recheck') or [0, 0])[1] for x in X for a in x.get('arms', {}).values())
    print('FORMAT %-7s fenced-share flags: %s | plain re-check disagreements: %d' % (f, flagged or 'none', dis))
need_rows = ('engine 2, same budget, guarded', 'trace-only rules', 'trace forest')
assert all(n in x['scores'] for X in D.values() for x in X for n in need_rows), 'a binding I1 rival is missing'
# RT-47: every judged row was run fenced in this run (no stored unfenced score); only the question-free row has no oracle
assert all(n in x['arms'] and 'fenced' in x['arms'][n] for X in D.values() for x in X for n in x['scores'] if n != 'engine 2, no questions'), 'a judged row was not run fenced here'
for f, X in D.items():
    y = np.array(X[0]['y']); one = np.ones(len(y))
    desc = {n: round(float(np.mean([ba(y, np.array(x['descriptive'][n]) >= .5, one) for x in X])), 3) for n in X[0].get('descriptive', {})}
    eng = round(float(np.mean([ba(y, np.array(x['scores']['engine']) >= .5, one) for x in X])), 3)
    idea_off = round(float(np.mean([ba(y, np.array(x['scores']['engine 2, same budget, guarded']) >= .5, one) for x in X])), 3)
    print('DESCRIPTIVE %-7s I1 %.3f | idea-off (engine 2 guarded) %.3f | %s' % (f, eng, idea_off, desc))
# I1_RULE rev 2.24: development exposure, printed by the judge itself
SEEN = {'tar': 'M1 (I1 dev)', 'zip': 'M1 (I1 dev)', 'midi': 'M1 (I1 dev)', 'tzif': 'M1 (I1 dev; contaminated: dev scored on 3 judged files)', 'wasm': 'M1 (I1 dev)', 'gif': 'Baselines (rival smoke)'}
UNTOUCHED = ('qoi', 'npy', 'flac', 'xz', 'webp', 'tiff', 'bplist', 'gzip', 'jpeg', 'lz4')
CONTAM = ('zip', 'midi', 'tzif', 'wasm', 'gif')
for f in sorted(D): print('EXPOSURE %-7s %s' % (f, ('judged answers likely reached development: ' if f in CONTAM else 'seen in development: ') + SEEN[f] if f in SEEN else 'untouched in development' if f in UNTOUCHED else 'passed in FORMAT-1 (not counted)'))
def gate_full(X):  # the same first-parser gate as above, on the unexcluded inputs
    R = np.random.RandomState(0); y, g = np.array(X[0]['y']), np.array(X[0]['g']); one = np.ones(len(y)); names = list(X[0]['scores'])
    A = {n: [answers(x, n, y) for x in X] for n in names}; S = {n: [ba(y, a, one) for a in A[n]] for n in names}
    best = max((n for n in names if n != 'engine'), key=lambda n: np.mean(S[n])); d = []
    for _ in range(1000):
        w = np.bincount(R.randint(0, g.max() + 1, g.max() + 1), minlength=g.max() + 1)[g]
        d.append(np.mean([ba(y, a, w) for a in A['engine']]) - np.mean([ba(y, a, w) for a in A[best]]))
    a = dict(engine=S['engine'], rival=S[best], low=np.percentile(d, 5))
    return np.mean(a['engine']) >= .90 and min(a['engine']) >= .85 and ahead(a), np.mean(a['engine']), np.mean(a['rival']), best
for f in sorted(FULL):
    okf, e, r, b = gate_full(FULL[f])
    print('FULL %-7s unexcluded: engine %.3f, best rival %.3f [%s], %s | reduced (judged): %s' % (f, e, r, b, 'LEARNED' if okf else '-', 'LEARNED' if f in learned_all else '-'))
lc = [f for f in learned if f in CONTAM]
if len(learned) >= need:
    if lc: print('GATE NOTE: gate passed with contaminated formats %s; LEARNED without them: %d (%s)' % (lc, len(learned) - len(lc), [f for f in learned if f not in CONTAM]))
    if all(f in SEEN for f in learned): print('GATE NOTE: gate passed on seen formats only (%s)' % learned)
elif lc: print('GATE NOTE: learned, contaminated: %s, gate not passed' % lc)
print('VERDICT:', 'GO ON' if len(learned) >= need else 'STOP', '(3 formats that failed in FORMAT-1 were needed)')
