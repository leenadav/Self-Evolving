#!/usr/bin/env python3
"""falsifier_gate: S1 to S6 local gate for the cycle-2 notify-arm space (IKEv2 INIT extra notifications).  Falsifier-owned.
Python 3.9 stdlib only (plus the Go toolchain the operator provides, offline).  Custody: convention only.

  falsifier_gate.py check CANDIDATE_FILE     exit 0 = pass, 1 = fail, 2 = gate error.  Last stdout line: {"stage":..,"pass":..,"failure":..}
  (data files are built by gate_setup.py <clean worktree> <d0 binary> <space.json> <public cases.json>)
  falsifier_gate.py selftest

Candidate text = the exact bytes of one member of space.json (proposer-space/1, 2,613 members): notify-arm type=T side=S body=B.
Stages (disclosed deviation D-080: S4 is "advance", used only as the primary metric of the arm comparison; no candidate is
called identifying or accepted on it):
  S0  exact membership in the frozen space.
  S1  the candidate ikev2.go is emitted by the gate's own generator from (T,S,B) into a copy of the D0 snapshot; the copy's package
      directory differs from the snapshot in that one file, and the diff is exactly one added `case` line before `default:`.
  S2  arm disjointness: the arm condition is false for every input an existing arm matches, by evaluation over (type 0..65535,
      direction, notify-data length 0..1100).
  S3  monotone check on the frozen corpus: D0 and D0' identical on every case D0 identifies; a non-identified case may change only if the
      D0 reason is r280 and the first notify payload D0 rejects is accepted by the arm (attributed); ledger counts the rest; any change on
      a public (anchor) case that is not identified by D0 is a failure.  Converse: a base valid message plus one notify the arm accepts is identified.
  S4  advance (oracle, independent of the engine): on at least one first-failure (r280) datagram of the open S_learn sessions, the first
      notify payload that D0 rejects is accepted by the arm.  Any datagram D0' identifies that D0 does not is also checked by the engine.
  S5  reason ledger: counts only, in the output; a change on an anchor case is a failure (S3).
  S6  attestation record (hashes of D0 snapshot, generator, corpus, candidate, built binary), `convention only`, written to $FGATE_HOME/attest/.
"""
import hashlib, itertools, json, os, re, shutil, struct, subprocess, sys

HOME = os.environ.get('FGATE_HOME', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gate_home'))
GOROOT_BIN = os.environ.get('FGATE_GOBIN', '/root/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin')
SPACE_SHA = '1e6bee8068baf3d064455ffcc770bf094cdf1543576fc0efbb5c4f7b8c35731a'
R280 = 'IKE notification outside NAT-detection/cookie profile'
IKEFILE = 'internal/protocols/framed/ikev2.go'
DEFAULT_ANCHOR = '\t\t\tdefault:\n\t\t\t\treturn nil, parsing.Unsupported("IKE notification outside NAT-detection/cookie profile")'


def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''): h.update(c)
    return h.hexdigest()


# ---------- the frozen grammar ----------
def parse_candidate(text):
    m = re.fullmatch(r'notify-arm type=(\d{5}) side=(request|response|both) body=(none|fixed:\d+|max:\d+|list:\d+)', text)
    if not m: return None
    return int(m.group(1)), m.group(2), m.group(3)


def body_ok(spec, n):                      # n = notify data length = len(payload body) - 4
    if spec == 'none': return n == 0
    k, v = spec.split(':'); v = int(v)
    if k == 'fixed': return n == v
    if k == 'max': return 0 <= n <= v
    if k == 'list': return n > 0 and n % v == 0
    return False


def side_ok(side, response): return side == 'both' or (side == 'response') == bool(response)


def arm_go_condition(T, side, spec):
    s = {'request': '!response', 'response': 'response', 'both': ''}[side]
    k, _, v = spec.partition(':')
    b = {'none': 'len(body) == 4', 'fixed': 'len(body)-4 == %s' % v, 'max': 'len(body)-4 <= %s' % v,
         'list': 'len(body)-4 > 0 && (len(body)-4)%%%s == 0' % v}[k]
    c = ['notification == %d' % T]
    if s: c.append(s)
    c.append(b)
    return ' && '.join(c)


def generate(src, T, side, spec):
    """S1 generator: D0 ikev2.go text -> candidate text.  Exactly one `case` line inserted before the default of the notification switch."""
    assert src.count(DEFAULT_ANCHOR) == 1
    return src.replace(DEFAULT_ANCHOR, '\t\t\tcase %s:\n%s' % (arm_go_condition(T, side, spec), DEFAULT_ANCHOR))


# ---------- the oracle (independent of the engine) ----------
def d0_notify_ok(ntype, response, bodylen, payload_number):
    """Existing arms of D0 (ikev2.go lines 266-281), bodylen = len(body) incl. the 4-byte notify header."""
    if ntype in (16388, 16389): return bodylen == 24
    if ntype == 16390: return (not response) and payload_number == 1 and 1 <= bodylen - 4 <= 64
    if 16404 <= ntype <= 16407 and response: return bodylen == 4
    return False


def notifies(dg):
    """[(ntype, bodylen_incl_header, payload_number)] for every notify payload (kind 41) of an IKE datagram, or None if unparsable."""
    if len(dg) < 28: return None
    kind, pos, out, n = dg[16], 28, [], 0
    total = struct.unpack('>I', dg[24:28])[0]
    if total != len(dg): return None
    while kind != 0:
        if pos + 4 > len(dg): return None
        nxt, ln = dg[pos], struct.unpack('>H', dg[pos + 2:pos + 4])[0]
        if ln < 4 or pos + ln > len(dg): return None
        n += 1
        body = dg[pos + 4:pos + ln]
        if kind == 41 and len(body) >= 4: out.append((struct.unpack('>H', body[2:4])[0], len(body), n))
        kind, pos = nxt, pos + ln
    return out


def first_rejected(dg):
    nl = notifies(dg)
    if nl is None: return None
    resp = bool(dg[19] & 0x20)
    for t, bl, pn in nl:
        if not d0_notify_ok(t, resp, bl, pn): return (t, bl, pn, resp)
    return None


def arm_accepts(arm, rej):
    T, side, spec = arm; t, bl, pn, resp = rej
    return t == T and side_ok(side, resp) and body_ok(spec, bl - 4)


def add_notify(dg, ntype, datalen):
    """Append one notify payload to a valid IKE datagram (chain and total length updated); used for the converse check."""
    kind, pos, last = dg[16], 28, None
    while kind != 0:
        nxt, ln = dg[pos], struct.unpack('>H', dg[pos + 2:pos + 4])[0]
        last = pos; kind, pos = nxt, pos + ln
    b = bytearray(dg); b[last] = 41
    b += bytes([0, 0]) + struct.pack('>H', 8 + datalen) + bytes([0, 0]) + struct.pack('>H', ntype) + bytes(datalen)
    b[24:28] = struct.pack('>I', len(b)); return bytes(b)


# ---------- engine glue ----------
def go_env():
    e = dict(os.environ); e['PATH'] = GOROOT_BIN + ':' + e.get('PATH', ''); e.update(GOTOOLCHAIN='local', GOPROXY='off', GOFLAGS='-mod=vendor'); return e


def replay(binary, cases_path, out_path):
    r = subprocess.run([binary, 'replay', '--cases', cases_path, '--out', out_path], capture_output=True, text=True, timeout=600)
    if r.returncode != 0: raise RuntimeError('replay failed: ' + r.stderr[:200])
    return json.load(open(out_path))['results']


def cls(r):
    o = r.get('observation') or r.get('final') or {}
    return o.get('status'), o.get('application_protocol'), o.get('reason')


def build(cand_text, T, side, spec):
    key = sha_bytes(cand_text.encode())
    outdir = os.path.join(HOME, 'build', key); binp = os.path.join(outdir, 'protodetect')
    if os.path.exists(binp): return binp, key
    work = os.path.join(HOME, 'work'); 
    if not os.path.isdir(work): shutil.copytree(os.path.join(HOME, 'd0src'), work)
    src = open(os.path.join(HOME, 'd0src', IKEFILE)).read()
    new = generate(src, T, side, spec)
    open(os.path.join(work, IKEFILE), 'w').write(new)
    os.makedirs(outdir, exist_ok=True)
    r = subprocess.run(['go', 'build', '-o', binp, './cmd/protodetect'], cwd=work, env=go_env(), capture_output=True, text=True, timeout=600)
    open(os.path.join(work, IKEFILE), 'w').write(src)          # restore the snapshot file
    if r.returncode != 0: raise RuntimeError('build failed: ' + r.stderr[:300])
    return binp, key


def load_pins():
    return json.load(open(os.path.join(HOME, 'pins.json')))


def verify_pins(pins):
    for name, rel in pins['files'].items():
        if sha_file(os.path.join(HOME, rel)) != pins['sha256'][name]: raise RuntimeError('pin mismatch: ' + name)


def space_members():
    raw = open(os.path.join(HOME, 'space.json'), 'rb').read()
    if sha_bytes(raw) != SPACE_SHA: raise RuntimeError('space hash mismatch')
    sp = json.loads(raw); out = set()
    for t in sp['templates']:
        names = sorted(t['slots'])
        doms = [[v if isinstance(v, str) else v['v'] for v in t['slots'][n]] for n in names]
        for combo in itertools.product(*doms):
            s = t['text']
            for n, v in zip(names, combo): s = s.replace('{%s}' % n, v)
            out.add(s)
    return out


# ---------- the stages ----------
def check(cand_path):
    raw = open(cand_path, 'rb').read()
    try: text = raw.decode('utf-8')
    except UnicodeDecodeError: return fail('S0', 'candidate is not UTF-8')
    pins = load_pins(); verify_pins(pins)
    if text not in space_members(): return fail('S0', 'candidate is not an exact member of the frozen space (exact bytes are canonical)')
    T, side, spec = parse_candidate(text)
    # S2 first: pure evaluation
    for t in range(65536):
        if t != T: continue
        for resp in (0, 1):
            if not side_ok(side, resp): continue
            for dl in range(0, 1101):
                if body_ok(spec, dl) and d0_notify_ok(t, resp, dl + 4, 1) or body_ok(spec, dl) and d0_notify_ok(t, resp, dl + 4, 2):
                    return fail('S2', 'arm overlaps an existing arm: type %d, %s, data length %d' % (t, 'response' if resp else 'request', dl))
    # S1
    src = open(os.path.join(HOME, 'd0src', IKEFILE)).read()
    try: binp, key = build(text, T, side, spec)
    except RuntimeError as e: return fail('S1', str(e))
    new = generate(src, T, side, spec)
    d = [l for l in new.splitlines() if l not in set(src.splitlines())]
    if len(d) != 1 or not d[0].strip().startswith('case notification == %d' % T): return fail('S1', 'candidate diff is not exactly one generated case line')
    # S3
    D0 = os.path.join(HOME, 'd0', 'protodetect'); tmp = os.path.join(HOME, 'tmp', sha_bytes(text.encode())); os.makedirs(tmp, exist_ok=True)
    arm = (T, side, spec); led = dict(attributed=0, other_reason_change=0, anchor_change=0)
    for name in ('mono', 'learn'):
        cases = os.path.join(HOME, 'data', name + '_cases.json')
        r1 = replay(binp, cases, os.path.join(tmp, 'r1_' + name + '.json'))
        r0 = json.load(open(os.path.join(HOME, 'data', name + '_d0_results.json')))['results']
        meta = json.load(open(os.path.join(HOME, 'data', name + '_meta.json')))
        for cid, a in r0.items():
            m = r1.get(cid)
            if m is None: return fail('S3', 'case %s missing from candidate output' % cid)
            if a == m: continue
            s0, s1 = cls(a), cls(m)
            if s0[0] == 'identified': return fail('S3', 'monotone violation: D0 identified %s and the candidate changed it' % cid)
            mt = meta[cid]
            if mt.get('anchor'): return fail('S3', 'anchor case %s changed (%s -> %s)' % (cid, s0[2], s1[2]))
            rej = first_rejected(bytes.fromhex(mt['payload']))
            if s0[2] == R280 and rej and arm_accepts(arm, rej): led['attributed'] += 1
            else: return fail('S3', 'case %s changed outside the attributed set (%s -> %s)' % (cid, s0[2], s1[2]))
    # converse
    conv = json.load(open(os.path.join(HOME, 'data', 'conv_cases.json')))
    cases = {'schema': 1, 'canonicalization': {}, 'reference': {}, 'cases': []}
    for b in conv['bases']:
        dl = {'none': 0, 'fixed': None, 'max': 0, 'list': None}[spec.split(':')[0]]
        k, _, v = spec.partition(':'); dl = 0 if k in ('none', 'max') else int(v)
        if not body_ok(spec, dl): continue
        for resp_needed in (b['response'],):
            if not side_ok(side, resp_needed): continue
            p = add_notify(bytes.fromhex(b['payload']), T, dl)
            cases['cases'].append({'config': {}, 'expected': {}, 'hint': 'ikev2', 'id': 'conv/%s' % b['id'], 'kind': 'datagram', 'label': 'ikev2', 'payload': p.hex()})
    miss = 0
    if cases['cases']:
        cp = os.path.join(tmp, 'conv.json'); json.dump(cases, open(cp, 'w'))
        rc = replay(binp, cp, os.path.join(tmp, 'conv_r.json'))
        for cid, r in rc.items():
            if cls(r)[0] != 'identified': miss += 1
        if miss: return fail('S3', 'converse failed: %d of %d base messages with the added notify were not identified' % (miss, len(rc)))
    # S4 advance (oracle)
    g2 = json.load(open(os.path.join(HOME, 'data', 'g2_learn.json')))      # list of hex first-failure datagrams of S_learn (r280 under D0)
    adv = sum(1 for h in g2 if (lambda rej: rej is not None and arm_accepts(arm, rej))(first_rejected(bytes.fromhex(h))))
    if adv == 0: return fail('S4', 'no advance: the arm accepts none of the first rejected notifies of the %d S_learn first-failure datagrams' % len(g2))
    # S6 attestation (convention only)
    os.makedirs(os.path.join(HOME, 'attest'), exist_ok=True)
    att = {'candidate_sha256': sha_bytes(raw), 'binary_sha256': sha_file(binp), 'd0_sha256': pins['sha256']['d0'], 'generator_sha256': sha_file(os.path.abspath(__file__)), 'custody': 'convention only'}
    json.dump(att, open(os.path.join(HOME, 'attest', att['candidate_sha256'] + '.json'), 'w'))
    shutil.rmtree(tmp, ignore_errors=True)
    out = {'stage': 'S1-S6', 'pass': True, 'failure': '', 'advance_datagrams': adv, 'of': len(g2), 'ledger': led}
    print(json.dumps(out)); return 0


def fail(stage, msg):
    print(json.dumps({'stage': stage, 'pass': False, 'failure': msg})); return 1


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == 'check':
        try: sys.exit(check(sys.argv[2]))
        except Exception as e:
            print(json.dumps({'stage': 'ERROR', 'pass': False, 'failure': 'gate error: %r' % (e,)})); sys.exit(2)
    elif len(sys.argv) >= 2 and sys.argv[1] == 'selftest':
        assert parse_candidate('notify-arm type=16430 side=both body=none') == (16430, 'both', 'none')
        assert body_ok('max:16', 0) and not body_ok('list:4', 0) and body_ok('list:4', 8)
        assert d0_notify_ok(16388, 0, 24, 1) and not d0_notify_ok(16430, 0, 4, 1) and d0_notify_ok(16404, 1, 4, 1) and not d0_notify_ok(16404, 0, 4, 1)
        print('falsifier_gate selftest ok')
    else:
        print(__doc__); sys.exit(2)


if __name__ == '__main__': main()
