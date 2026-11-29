#!/usr/bin/env python3
"""Gate operator for M2 (mode K): one query, one word. Defences (a)-(d) of the math lane's M05 Prop 5, as far as the operator can enforce them.
  gate_bit.py LEDGER SET_ID GAP_ID SYSTEM R T C CASES PUBLIC_CASES [PAD_SECONDS]
Prints exactly one word to stdout: ACCEPT, REJECT, ERROR, CLOSED (the gap already accepted: stop at the first accept) or CAP (the set's cap is spent).
Reasons, counts and ratios are never printed (a): they go to the private ledger only. The call always lasts at least PAD_SECONDS (default 0) so that
run time does not tell accept from reject. Each set has a cap of queries (default 100) and is never reused after it (c). Python 3.9, standard library only."""
import fcntl, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
CAP = 100

def precheck(R, T, C, public):
    """ERROR comes only from here: R, T and the candidate run on the PUBLIC cases, never on hidden data and before any hidden evaluation.
    None means all three ran and the candidate's public output parses. verify_k_binary.py itself is the approved, hashed file and is not changed."""
    sys.path.insert(0, HERE)
    import tempfile, verify_k_binary as vk
    d = tempfile.mkdtemp(prefix='gb_')
    for name, b in (('R', R), ('T', T), ('C', C)):
        o = os.path.join(d, name + '.json'); rc, err, _, _ = vk.timed(b, public, o)
        if rc != 0 or err: return 'ERROR'
        try: vk.answers(o)
        except Exception: return 'ERROR'
    return None

def main(a):
    ledger, set_id, gap, system, R, T, C, cases = a[:8]
    public = a[8]; pad = float(a[9]) if len(a) > 9 else 0.0
    t0 = time.time()
    with open(ledger + '.lock', 'a') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        L = json.load(open(ledger)) if os.path.exists(ledger) else {'sets': {}, 'closed': {}}
        s = L['sets'].setdefault(set_id, {'queries': 0})
        key = set_id + '/' + gap + '/' + system
        if L['closed'].get(key): return 'CLOSED'
        if s['queries'] >= CAP: return 'CAP'
        s['queries'] += 1
        json.dump(L, open(ledger, 'w'))                    # charged before the run: a crash still counts
    word, detail = precheck(R, T, C, public), ''
    if word is None:                                       # the hidden evaluation: every outcome is ACCEPT or REJECT, whatever failed
        r = subprocess.run([sys.executable, '-B', os.path.join(HERE, 'verify_k_binary.py'), R, T, C, cases], capture_output=True, text=True)
        word, detail = ('ACCEPT' if r.returncode == 0 else 'REJECT'), r.stdout[-400:]
    with open(ledger + '.lock', 'a') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        L = json.load(open(ledger))
        L.setdefault('log', []).append({'set': set_id, 'gap': gap, 'system': system, 'word': word, 'detail': detail})
        if word == 'ACCEPT': L['closed'][key] = True
        json.dump(L, open(ledger, 'w'))
    left = pad - (time.time() - t0)
    if left > 0: time.sleep(left)
    return word

if __name__ == '__main__':
    if len(sys.argv) < 10: sys.exit(2)
    print(main(sys.argv[1:]))
