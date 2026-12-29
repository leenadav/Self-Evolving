"""FORMAT adapter: the only field-specific code for parser formats. It
  - reads an item (a file as bytes),
  - asks the checker (a parser built into an accept/reject server) and says how,
  - makes changed copies of an item (fixed generic byte changes),
  - lists the supplied rule-kind menu (menu.py).
It holds no learning code: no search, no rule proposal, no scoring. Moved over from FORMAT-2's common.py (Oracle transport, mutate, test_set);
the counting, caching, budget and ledger that used to sit in Oracle now live in core/questions.py.
Import allowlist (rev 1.4 U5): see tests/test_unified_adapter.py."""
import hashlib
import os
import resource
import subprocess

from core.questions import Checker, SilentChecker
from adapter.format.menu import build_menu, ablated_menu


def _lim(): resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))


class ParserOracle:
    """Raw transport to the accept/reject server. answer(items) -> [bool]. A parser that dies on an input (out of memory) has rejected it."""
    def __init__(self, name, binary):
        self.name, self.binary = name, binary
        self.start()

    def start(self):
        self.p = subprocess.Popen([self.binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, preexec_fn=_lim, env=dict(os.environ, GOMAXPROCS='2'))

    def send(self, part):
        n = self.name.encode(); r = b''
        try:
            self.p.stdin.write(b''.join(bytes([len(n)]) + n + len(x).to_bytes(4, 'little') + x for x in part)); self.p.stdin.flush()
            while len(r) < len(part):
                c = self.p.stdout.read1(len(part) - len(r))
                if not c: raise BrokenPipeError
                r += c
            return r
        except BrokenPipeError:
            self.p.kill(); self.p.wait(); self.start()
            if len(part) == 1: return b'0'
            return b''.join(self.send([x]) for x in part)

    def answer(self, part): return [c == 49 for c in self.send(part)]   # one bool per item: the declared answer type (U4)
    def close(self): self.p.stdin.close(); self.p.wait()


def read_item(path):
    """An item of this field is the file's bytes."""
    with open(path, 'rb') as f: return f.read()


def _pos(r, n):
    if r.random() < .5: return r.randrange(n)
    return min(n - 1, int(2 ** (r.random() * n.bit_length())) - 1)


def mutate(b, others, r, kind=None):
    """One generic change. Fixed before any learner was written; the same for tests and rivals."""
    b = bytearray(b); n = len(b)
    k = r.randrange(12) if kind is None else kind
    if n < 4: k = 5
    if k in (0, 1): b[_pos(r, n)] = r.randrange(256)
    elif k == 2: b[_pos(r, n)] ^= 1 << r.randrange(8)
    elif k == 3: del b[r.randrange(1, n):]
    elif k == 4: del b[n - min(n - 1, 1 + r.randrange(16)):]
    elif k == 5: b += bytes(r.randrange(256) for _ in range(1 + r.randrange(64)))
    elif k == 6:
        p = _pos(r, n); del b[p:p + 1 + r.randrange(16)]
    elif k == 7:
        p = _pos(r, n); b[p:p] = bytes(r.randrange(256) for _ in range(1 + r.randrange(16)))
    elif k == 8:
        w = r.choice([1, 2, 4]); p = min(_pos(r, n), n - w); e = r.choice(['little', 'big'])
        v = (int.from_bytes(b[p:p + w], e) + r.choice([-16, -4, -2, -1, 1, 2, 4, 16])) % (1 << 8 * w)
        b[p:p + w] = v.to_bytes(w, e)
    elif k == 9:
        p = _pos(r, n); q = min(n, p + 1 + r.randrange(8)); b[p:q] = bytes([r.choice([0, 255])]) * (q - p)
    elif k == 10 and others:
        o = r.choice(others); p = _pos(r, n); b = b[:p] + bytearray(o[min(p, len(o)):])
    else:
        w = 1 + r.randrange(32); p = _pos(r, n); q = _pos(r, n); b[q:q + w] = b[p:p + w]
    if r.random() < .15: return mutate(bytes(b), others, r)
    return bytes(b)


def test_set(files, checker, r, per=12):
    """(item, label, group) for every file and `per` changed copies."""
    xs, g = [], []
    for i, f in enumerate(files):
        for x in [f] + [mutate(f, files, r) for _ in range(per)]:
            xs.append(x); g.append(i)
    return xs, checker.many(xs), g


class FormatAdapter:
    """One parser format. `binary` is the accept/reject server; `name` the parser it should use."""
    field = 'format'

    def __init__(self, name, binary):
        self.name, self.binary = name, binary
        self.menu = build_menu()
        self.mutate = mutate
        self.read = read_item

    def checker(self, budget=None, key=None):
        """The budgeted, counted, ledgered way to ask this format's parser."""
        return Checker(ParserOracle(self.name, self.binary), budget, key or (lambda x: hashlib.sha256(x).hexdigest()[:16]))

    def silent(self, examples):
        return SilentChecker(examples)

    def ablated(self):
        """U6: the same adapter with its rule kinds removed (menu without fold entries and checksums). Copy makers are generic byte changes and stay."""
        b = FormatAdapter(self.name, self.binary); b.menu = ablated_menu(); return b
