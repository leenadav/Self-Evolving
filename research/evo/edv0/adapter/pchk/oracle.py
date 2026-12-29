"""Protocol checker adapter (UNI-1, PROTOCOL_CHECKER_RULE rev 0.18, A1): the isolated-matcher oracle. It reads, hashes and asks; it holds no learning code.

One oracle is bound to ONE family X. A question is one message (transport, bytes); the answer is ONE boolean: does X's own matcher accept it, run in isolation
(adapter/pchk/xmatch.go.txt: the family is the hint of a fresh inspector, so dispatch is skipped and no earlier question leaves state). Nothing else leaves the server:
no detected label, no other family, no error text. An 'E' reply (no isolated matcher for X on this transport, or an internal error) is a bug that voids the build:
it raises, it is never turned into an answer.

Fence (rule A2): a message the fence holds answers False through the same path, is charged like any question by the core, and costs about the same time (the server runs X's matcher on an all-zero message of the same length and the reply is discarded). There is no distinct 'refused' value. The count is kept in the
oracle for the judge and is not part of any answer. Latency matching is approximate; no arm reads timing (code read).
Exec-only: the binary path is read by this oracle from the environment and never given to an arm."""
import hashlib
import os
import subprocess

from adapter.pchk.config import BATCH, BIN_ENV, MAP_ENV, TRANSPORTS


class CheckerError(Exception):
    """The server gave no answer for a question: the build is void."""


def read_item(path):
    with open(path, "rb") as f:
        return f.read()


def digest(data):
    """The digest of a message as the test maker and the KH's fence list define it: sha256 of the raw bytes alone (no transport)."""
    return hashlib.sha256(data).hexdigest()


def digest_fence(digests):
    """A fence from a set of sha256(data) hex digests, built the way Baselines' maker and the KH's lists build theirs. Returns fenced(transport, data) -> bool."""
    held = frozenset(digests)
    return lambda transport, data: digest(data) in held


def load_map(raw):
    """Token-to-family map text (one 'token<TAB>name' per line) -> {token: name}."""
    out = {}
    for line in raw.decode("utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            tok, name = line.split("\t")
            out[tok.strip()] = name.strip()
    return out


class ProtocolOracle(object):
    def __init__(self, family, allowed, fence=None, binary=None, argv=None):
        """fence: a callable fenced(transport, data) -> bool (the KH's yes/no script wrapped, or digest_fence(digests)); None = nothing fenced."""
        if family not in allowed:
            raise ValueError("family %r is not one of the allowed families: refused, the build is void" % (family,))
        self.family, self.fence = family, fence or (lambda transport, data: False)
        cmd = argv if argv is not None else [binary or os.environ[BIN_ENV]]
        self._p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=1, universal_newlines=True)
        self._judge_fenced, self.digests = 0, []
        caps = self._call("caps %s" % family)
        self.transports = tuple(t for t in TRANSPORTS if ("%s=1" % t) in caps.split())
        if not self.transports:
            self.close()
            raise CheckerError("family %r has no isolated matcher on any transport (X1 strict): the run waits for the PI" % (family,))

    def _call(self, line):
        self._p.stdin.write(line + "\n"); self._p.stdin.flush()
        got = self._p.stdout.readline()
        if not got:
            raise CheckerError("the matcher server ended")
        return got.strip()

    def answer(self, items):
        """items: [(transport, bytes)] -> [bool]. At most BATCH per call (the core's Checker sends no more)."""
        if len(items) > BATCH:
            raise ValueError("more than %d items in one call" % BATCH)
        out = []
        for transport, data in items:
            if transport not in TRANSPORTS:
                raise CheckerError("unknown transport %r" % (transport,))
            self.digests.append(digest(data))
            fenced = bool(self.fence(transport, data))
            reply = self._call("ask %s %s %s" % (self.family, transport, (b"\0" * len(data) if fenced else data).hex()))
            if reply not in ("0", "1"):
                if transport not in self.transports and reply == "E":
                    reply = "0"      # X has a matcher on the other transport only: on this one nothing of X's can accept
                else:
                    raise CheckerError("no answer from the matcher (%r): the build is void" % (reply,))
            if fenced:
                self._judge_fenced += 1
                out.append(False)
            else:
                out.append(reply == "1")
        return out

    def judge_fenced_total(self):
        """For the judge only: how many questions were fenced. Never passed to an arm."""
        return self._judge_fenced

    def close(self):
        if self._p.poll() is None:
            self._p.stdin.close(); self._p.wait(timeout=10)
        self._p.stdout.close()
