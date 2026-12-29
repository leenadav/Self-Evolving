"""I1: traced questions. A traced question runs the parser built with comparison hooks and returns its answer plus the
comparison records. Each traced question counts as one question of the same budget as the plain oracle, also when the
plain answer is already known (the records are new information). Records carry opaque site ids only."""
import hashlib, os, struct, subprocess
from common import ROOT, _lim

class Rec(tuple):
    """(site, width, const, a, b): width 0 = string comparison, a and b are then bytes."""
    __slots__ = ()
    site = property(lambda s: s[0]); w = property(lambda s: s[1]); const = property(lambda s: s[2])
    a = property(lambda s: s[3]); b = property(lambda s: s[4])

class Traced:
    def __init__(self, oracle):
        self.o, self.cache, self.used = oracle, {}, 0
        self.start()
    def start(self):
        self.p = subprocess.Popen([os.path.join(ROOT, 'oracle', 'oracle_traced')], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, preexec_fn=_lim, env=dict(os.environ, GOMAXPROCS='2'))
    def _read(self, n):
        r = b''
        while len(r) < n:
            c = self.p.stdout.read(n - len(r))
            if not c: raise BrokenPipeError
            r += c
        return r
    def _one(self, x):
        n = self.o.name.encode()
        try:
            self.p.stdin.write(bytes([len(n)]) + n + struct.pack('<I', len(x)) + x); self.p.stdin.flush()
            ok = self._read(1) == b'1'
            cnt, dropped = struct.unpack('<II', self._read(8)); recs = []
            for _ in range(cnt):
                site, w, c = struct.unpack('<IBB', self._read(6))
                if w:
                    a, b = struct.unpack('<QQ', self._read(16))
                else:
                    a = self._read(struct.unpack('<I', self._read(4))[0]); b = self._read(struct.unpack('<I', self._read(4))[0])
                recs.append(Rec((site, w, bool(c), a, b)))
            return ok, recs, dropped
        except BrokenPipeError:  # the parser died: a rejection with no records
            self.p.kill(); self.p.wait(); self.start()
            return False, [], 0
    def __call__(self, x):
        """(accepted, records, dropped). Costs one question of the shared budget unless this input was traced before."""
        if x in self.cache: return self.cache[x]
        if getattr(self.o, 'forbid', None) and hashlib.sha256(x).digest() in self.o.forbid:  # the fence (I1_RULE rev 2.10): charged, answered refused, never run or cached
            if x in self.o.fset: return False, [], 0
            if self.o.budget is not None and self.o.used + 1 > self.o.budget: raise RuntimeError('budget')
            self._one(bytes(len(x)))  # same-length zeros through the traced build: latency only, answer thrown away
            self.o.fset.add(x); self.o.fenced += 1; self.o.used += 1; self.used += 1
            return False, [], 0
        if self.o.budget is not None and self.o.used + 1 > self.o.budget: raise RuntimeError('budget')
        r = self._one(x); self.cache[x] = r; self.o.used += 1; self.used += 1
        if x not in self.o.cache: self.o.cache[x] = r[0]; self.o.log.append(x)
        return r
    def close(self): self.p.stdin.close(); self.p.wait()
