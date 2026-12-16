"""Non-counted, single public knockout. No admission, private inputs or product checkout writes."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent))
from adapter.protocol import build, clone, frames, observe  # noqa: E402
from adapter.protocol.adapter import ProtocolAdapter  # noqa: E402
from dev_gaps import knockouts, make_traffic, spec_gen  # noqa: E402
from gate.backend import diff_scope, vacuous_guard  # noqa: E402
from run import edv0, gate_client, synth_loop, synth_select  # noqa: E402
from structure import struct0  # noqa: E402

BASE = 'e5c0f908c9e5d11252cc2683b68e2b2c4fe3031a'
CASE = 'ko-tplink'
# This is a replay of known edits, not a sandbox for arbitrary generated programs.
PUBLIC_EDITS = {
    'library_register': '39cd053b748472d11a52a36fa77cfab086caa4df582ce54f84fe4a242bf978f0',
    'synth': '0eb2fa32db3470e146d88f445d5bfc17ecafcc5c4283b51f5f759dd46883dba4',
}


def compare(labels, target, base, gap, changed) -> dict:
    if not labels or any(len(x) != len(labels) or any(not isinstance(y, str) or not y or y in ('!error', '!input') for y in x)
                         for x in (base, gap, changed)):
        raise ValueError('incomplete replay')
    hit = 'identified ' + target
    positives = [i for i, label in enumerate(labels) if label == target]
    other = [i for i, label in enumerate(labels) if label != target]
    return dict(rows=len(labels), positives=len(positives),
                hits=[sum(x[i] == hit for i in positives) for x in (base, gap, changed)],
                restored=sum(base[i] == hit != gap[i] and changed[i] == hit for i in positives),
                other_changed=sum(changed[i] != gap[i] for i in other),
                other_restored=sum(base[i] != gap[i] and changed[i] == base[i] for i in other),
                other_different_from_base=sum(changed[i] != base[i] for i in other),
                new_false_targets=sum(changed[i] == hit != gap[i] for i in other),
                different_from_base=sum(a != b for a, b in zip(base, changed)))


def gap_summary(labels, target, base, before):
    # For the knockout the comparison point is the intact detector, not the knockout itself.
    counts = compare(labels, target, base, base, before)
    return dict(rows=counts['rows'], positives=counts['positives'], hits=counts['hits'][1:],
                other_changed=counts['other_changed'], new_false_targets=counts['new_false_targets'],
                different_from_base=counts['different_from_base'])


@contextmanager
def replay_context(work, env):
    # observe.run_cases inherits the environment and cwd. Only for this single-threaded CLI.
    cwd, saved, tmp = Path.cwd(), os.environ.copy(), tempfile.tempdir
    try:
        os.chdir(work)
        os.environ.clear()
        os.environ.update(env)
        tempfile.tempdir = env['TMPDIR']
        yield
    finally:
        tempfile.tempdir = tmp
        os.environ.clear()
        os.environ.update(saved)
        os.chdir(cwd)


def dev_rows(tree, binary, path):
    # Preserve the canonical set-1 source strings (352b00c); the full output must match its pin.
    fixture = (tree / 'migration/fixtures/cases.json').read_bytes()
    rows = make_traffic.rows(json.loads(fixture)['cases'], hashlib.sha256(fixture).hexdigest())
    rows = [r for r in rows if r['split'] == 'dev']
    # spec_gen.keep appends per split. Pass only dev cases; never replay or write the other split.
    generated = [c for c in spec_gen.cases() if int(hashlib.sha256(c['id'].encode()).hexdigest()[-1], 16) % 2 == 0]
    path.parent.mkdir(parents=True)
    path.write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows))
    cases, results = path.parent / 'generated.json', path.parent / 'results.json'
    cases.write_text(json.dumps({'cases': generated}))
    results.write_text(json.dumps({'results': observe.run_cases(binary, generated)}))
    spec_gen.main(['keep', cases, results, path.parent])
    return synth_select.load_dev_traffic(str(path))


def proposals(tree, work, traffic, target):
    ad = ProtocolAdapter(str(tree), str(work / 'adapter'), [str(traffic)], infer_structure=True,
                         structure_source='staged', structure_transforms=True, structure_js=True)
    rows = ad.staged_structure_rows()
    old = struct0.OPTIONS.copy()
    try:
        struct0.OPTIONS.update(transforms=True, js=True)
        records = [struct0.knowledge_record(r) for r in struct0.structure_clusters(rows, target, cv=False)]
    finally:
        struct0.OPTIONS.update(old)
    profiles, log = synth_loop.candidates(ad.file_text, records)
    # A missing registration is not a missing parser. Ask the stock operator for an independent repair.
    driver = edv0.Run(ad, gate_client.LocalGateStub(None), str(work / 'log.jsonl'), cand_cap=1)
    edits, _ = driver.operator_candidates({}, [{'kind': 'reference_label', 'provenance': 'supplied',
                                               'payload': {'label': target}}])
    if len(edits) != 1 or edits[0]['template'] != 'library_register':
        raise ValueError('expected one unambiguous registration proposal')
    if not profiles:
        raise ValueError('profile/1 produced no comparison edit: %r' % log)
    return [edits[0], profiles[0]], dict(staged=len(rows), synth=log, unique=len(ad.by_id))


def check_patch(diff):
    paths = build.check_diff(diff)
    if not paths or not all(x.startswith('go/internal/') and x.endswith('.go') for x in paths):
        raise ValueError('expected internal Go source only')
    if any(diff_scope.check(diff).values()) or vacuous_guard.check(diff):
        raise ValueError('gate static check refused patch')
    return paths


def prepare_patch(name, diff, gap, tree, work, env):
    if name not in PUBLIC_EDITS or hashlib.sha256(diff.encode()).hexdigest() != PUBLIC_EDITS[name]:
        raise ValueError('not a pinned public demo patch')
    paths = check_patch(diff)
    shutil.copytree(gap, tree, ignore=shutil.ignore_patterns('bin'))
    build.apply_diff(str(tree), diff)
    if name == 'library_register':
        # The stock insertion leaves a second blank line. Preserve the original generated diff too.
        (work / 'library_register.raw.diff').write_text(diff)
        rel, = paths
        subprocess.run(['gofmt', '-w', rel], cwd=tree, env=env, check=True, timeout=30)
        diff = synth_loop._unified(rel, (gap / rel).read_text(), (tree / rel).read_text())
        check_patch(diff)
    (work / (name + '.diff')).write_text(diff)
    return paths, diff


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--work', type=Path, required=True)
    args = ap.parse_args()
    work = args.work.resolve()
    if os.geteuid() in (0, 62100, 62200, 62300):
        ap.error('use a normal development user outside the gate')
    for src in (args.repo.resolve(), ROOT.parents[2]):
        if src == work or src in work.parents:
            ap.error('use a fresh scratch directory outside both repositories')
    work.mkdir(mode=0o700)
    start = time.monotonic()
    times = {}

    def timed(key, fn, *args, **kwargs):
        t = time.monotonic()
        value = fn(*args, **kwargs)
        times[key] = round(time.monotonic() - t, 4)
        return value

    # Product CLI builds of this fixed public demo only; NOT the admission sandbox.
    env = build._env(build.goroot(), str(work / 'cache'))

    def product(tree):
        subprocess.run(['go', 'build', '-trimpath', '-buildvcs=false', '-o', 'bin/protodetect', './cmd/protodetect'],
                       cwd=tree / 'go', env=env, check=True, timeout=900)
        binary = tree / 'go/bin/protodetect'
        shutil.copyfile(build.content_source(str(tree)), observe.content_for(binary))
        return str(binary)

    clean, gap = work / 'base', work / 'gap'
    tree_id = timed('archive', clone.materialize, str(clean), str(args.repo), BASE)
    shutil.copytree(clean, gap)
    target = knockouts.apply(gap, CASE)['family']
    original = timed('build_base', product, clean)
    traffic = work / synth_select.ALLOWED_SUFFIX
    with replay_context(work, env):
        rows = timed('dev_rows', dev_rows, clean, original, traffic)
    items = [(str(i), frames.encode(r['transport'], [('C', bytes.fromhex(r['hex']))])) for i, r in enumerate(rows)]
    labels = [r['label'] for r in rows]

    def replay(binary):
        with replay_context(work, env):
            answers = observe.project_bytes(binary, items)
        return [answers[i] for i, _ in items]

    base = timed('replay_base', replay, original)
    before = timed('replay_gap', replay, timed('build_gap', product, gap))
    initial = gap_summary(labels, target, base, before)
    if (len(labels), initial['positives'], initial['hits']) != (799, 27, [27, 0]):
        raise ValueError('public gap not reproduced: %r' % initial)
    candidates, log = timed('propose', proposals, gap, work, traffic, target)
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT.parents[2], text=True).strip()

    summary = dict(research_commit=git('rev-parse', 'HEAD'), research_dirty=bool(git('status', '--porcelain')),
                   runner_sha256=build.sha_file(__file__), counted=False, admitted=False, case=CASE, commit=BASE, tree_sha256=tree_id,
                   limitations=list(synth_select.SENTENCES),
                   base_binary_sha256=build.sha_file(original), gap_binary_sha256=build.sha_file(gap / 'go/bin/protodetect'),
                   dev_sha256=build.sha_file(traffic), go=clone.pins()['go_version'],
                   verification='product CLI only; gate static checks only', gap_vs_base=initial, learning=log, results={}, seconds=times)
    answers = dict(base=base, gap=before)
    for c in candidates:
        name, diff = c['template'], c['diff']
        tree = work / name
        paths, diff = timed('prepare_' + name, prepare_patch, name, diff, gap, tree, work, env)
        binary = timed('build_' + name, product, tree)
        after = timed('replay_' + name, replay, binary)
        answers[name] = after
        counts = compare(labels, target, base, before, after)
        summary['results'][name] = dict(counts, meta=c['meta'], paths=paths, binary_sha256=build.sha_file(binary),
                                        raw_diff_sha256=PUBLIC_EDITS[name], diff_sha256=hashlib.sha256(diff.encode()).hexdigest())
    times['total'] = round(time.monotonic() - start, 4)
    (work / 'answers.json').write_text(json.dumps(answers))
    text = json.dumps(summary, indent=2, sort_keys=True)
    (work / 'report.json').write_text(text + '\n')
    print(text)
    if summary['results']['library_register']['different_from_base']:
        raise SystemExit('registration did not reproduce the original')


if __name__ == '__main__':
    main()
