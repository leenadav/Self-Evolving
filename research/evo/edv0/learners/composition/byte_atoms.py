"""Rule objects the byte-rule learner builds. Copied verbatim from FORMAT-1's engine.py (class Rule, show, RecSum, FileSum, u).
They are the learner's own representation of what it learned; they carry no menu entries."""


def u(b, p, w, e):
    return int.from_bytes(b[p:p + w], e) if 0 <= p and p + w <= len(b) else None


class Rule:
    """viol(b, view) -> True broken, False kept, None does not apply."""
    def __init__(self, text, viol, kind): self.text, self.viol, self.kind, self.n, self.bad = text, viol, kind, 0, 0


def show(A):
    A = sorted(A)
    if len(A) == 1: return '0x%02x' % A[0] + (' (%r)' % chr(A[0]) if 32 < A[0] < 127 else '')
    out = []; i = 0
    while i < len(A):
        j = i
        while j + 1 < len(A) and A[j + 1] == A[j] + 1: j += 1
        out.append('%d' % A[i] if i == j else '%d-%d' % (A[i], A[j])); i = j + 1
    return 'one of ' + ','.join(out)

class RecSum:
    def __init__(self, name, w, e, a, f): self.name, self.w, self.e, self.a, self.f = name, w, e, a, f
    def __str__(self): return 'each record ends with its %s (%d bytes, %s) over the record from +%d' % (self.name, self.w, self.e, self.a)
    def fix(self, b, E):
        rs, ok = E.view(b)
        for p, t in rs:
            if p + t <= len(b) and t - self.w >= self.a: b[p + t - self.w:p + t] = self.f(bytes(b[p + self.a:p + t - self.w])).to_bytes(self.w, self.e)
    def viol(self, b, V): return any(p + t > len(b) or t - self.w < self.a or self.f(b[p + self.a:p + t - self.w]) != u(b, p + t - self.w, self.w, self.e) for p, t in V[0])
    def where(self, b, E, r):
        p, t = r.choice(E.view(b)[0]); return r.randrange(p + t - self.w, p + t)
    def covers_field(self, b, x, E): return any(p + t - self.w <= x < p + t for p, t in E.view(b)[0])
class FileSum:
    def __init__(self, name, w, e, a, q, tail, f): self.name, self.w, self.e, self.a, self.q, self.tail, self.f = name, w, e, a, q, tail, f
    def at(self, b): return self.q if self.q is not None else len(b) - self.w - self.tail
    def __str__(self): return '%s (%d bytes, %s) of the bytes from %d stands %s' % (self.name, self.w, self.e, self.a, 'at byte %d' % self.q if self.q is not None else '%d bytes before the end' % (self.w + self.tail))
    def fix(self, b, E):
        q = self.at(b)
        if q > self.a and q + self.w <= len(b): b[q:q + self.w] = self.f(bytes(b[self.a:q])).to_bytes(self.w, self.e)
    def viol(self, b, V):
        q = self.at(b); return q < self.a or q + self.w > len(b) or self.f(b[self.a:q]) != u(b, q, self.w, self.e)
    def where(self, b, E, r): return r.randrange(self.at(b), self.at(b) + self.w)
