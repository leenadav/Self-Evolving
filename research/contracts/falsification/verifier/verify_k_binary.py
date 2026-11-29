#!/usr/bin/env python3
"""Mode K binary path (AMENDMENT_V5_K_MODE_DRAFT.md): runs reference R, received tree T and candidate C on a cases file with
`<bin> replay --cases F --out O`, compares answers with mode_k_compare.compare, then checks crash, timeout and A8 resources
(peak RSS <= 1.10x, CPU <= 1.25x of T, medians of alternating runs, as v5). Only counts and reasons are printed.
Usage: verify_k_binary.py R T C CASES   Exit 0 ACCEPT, 1 REJECT, 2 error. Python 3.9, standard library only."""
import json, os, statistics, subprocess, sys, tempfile, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mode_k_compare import compare
RSS_RATIO, CPU_RATIO, RSS_RUNS, CPU_RUNS, TIMEOUT = 1.10, 1.25, 5, 11, 120

def timed(binary, cases, out, timeout=TIMEOUT):
    p = subprocess.Popen([binary, 'replay', '--cases', cases, '--out', out], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={'PATH': '/usr/bin:/bin'})
    t = threading.Timer(timeout, p.kill); t.start()
    try: _, status, ru = os.wait4(p.pid, 0)
    finally: t.cancel()
    p.returncode = 0
    if os.WIFSIGNALED(status): return -1, 'timeout_or_signal', 0, 0
    return os.WEXITSTATUS(status), None, ru.ru_utime + ru.ru_stime, ru.ru_maxrss

def answers(out):
    res = json.load(open(out))['results']
    a = {}
    for k, v in res.items():
        o = v.get('observation') or v.get('final') or {}
        a[k] = ((o.get('application_protocol') or '').strip().lower() or None)
    return a

def run(R, T, C, cases):
    reasons = []; d = tempfile.mkdtemp(prefix='vk_')
    outs = {}
    for name, b in (('R', R), ('T', T), ('C', C)):
        o = os.path.join(d, name + '.json'); rc, err, _, _ = timed(b, cases, o)
        if rc != 0 or err:
            if name == 'C': return 'REJECT', ['candidate crashed or timed out (%s rc=%s)' % (err, rc)]
            raise RuntimeError('%s failed' % name)
        outs[name] = answers(o)
    v, why, cnt = compare(outs['R'], outs['T'], outs['C']); reasons += why
    rss = {'T': [], 'C': []}; cpu = {'T': [], 'C': []}
    for i in range(max(RSS_RUNS, CPU_RUNS)):
        for name, b in (('T', T), ('C', C)):
            rc, err, c, r = timed(b, cases, os.path.join(d, 'x.json'))
            if rc != 0 or err: return 'REJECT', reasons + ['candidate crashed or timed out during resource runs']
            if i < CPU_RUNS: cpu[name].append(c)
            if i < RSS_RUNS: rss[name].append(r)
    cr = statistics.median(cpu['C']) / statistics.median(cpu['T']); rr = statistics.median(rss['C']) / statistics.median(rss['T'])
    if rr > RSS_RATIO: reasons.append('RSS ratio %.3f > %.2f' % (rr, RSS_RATIO))
    if cr > CPU_RATIO: reasons.append('CPU ratio %.3f > %.2f' % (cr, CPU_RATIO))
    print(json.dumps(dict(counts=cnt, rss_ratio=round(rr, 3), cpu_ratio=round(cr, 3))))
    return ('REJECT' if reasons else 'ACCEPT'), reasons

if __name__ == '__main__':
    if len(sys.argv) != 5: sys.exit(2)
    try: v, why = run(*sys.argv[1:5])
    except Exception as e: print('verifier error:', e); sys.exit(2)
    print(v, '; '.join(why)); sys.exit({'ACCEPT': 0, 'REJECT': 1}[v])
