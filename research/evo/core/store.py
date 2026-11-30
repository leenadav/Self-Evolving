"""Append-only JSONL store of knowledge and verification-trace records, hash-chained.

A record: {"seq", "kind", "provenance", "payload", "prev", "entry_sha256"}.
  kind        "knowledge" (something the engine now holds) or "verification" (a trace of a check that was run)
  provenance  "supplied" (given to the engine from outside) or "acquired" (the engine obtained it itself)
  entry_sha256 = sha256(prev + canonical_json(record without entry_sha256)); the first record's prev is GENESIS.
Nothing is ever rewritten: `append` opens the file in append mode only, and `verify_chain` rejects any edit, drop, reorder or truncation-with-continuation."""
import hashlib
import json
import os

GENESIS = "0" * 64
KINDS = ("knowledge", "verification")
PROVENANCE = ("supplied", "acquired")


class StoreError(Exception):
    pass


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def entry_hash(prev, body):
    return hashlib.sha256((prev + canonical(body)).encode("utf-8")).hexdigest()


class Store(object):
    def __init__(self, path):
        self.path = path
        self._head, self._seq = GENESIS, 0
        if os.path.exists(path) and os.path.getsize(path) > 0:
            recs = self.read()
            verify_records(recs)
            self._head, self._seq = recs[-1]["entry_sha256"], recs[-1]["seq"] + 1

    @property
    def head(self):
        return self._head

    def append(self, kind, provenance, payload):
        if kind not in KINDS:
            raise StoreError("unknown kind %r" % (kind,))
        if provenance not in PROVENANCE:
            raise StoreError("unknown provenance %r" % (provenance,))
        body = {"seq": self._seq, "kind": kind, "provenance": provenance, "payload": payload, "prev": self._head}
        canonical(body)   # must be JSON-serialisable before anything is written
        rec = dict(body, entry_sha256=entry_hash(self._head, body))
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(canonical(rec) + "\n")
        self._head, self._seq = rec["entry_sha256"], self._seq + 1
        return rec

    def read(self):
        return read_records(self.path)


def verify_records(recs):
    prev = GENESIS
    for i, r in enumerate(recs):
        body = {k: r[k] for k in ("seq", "kind", "provenance", "payload", "prev")}
        if r["seq"] != i:
            raise StoreError("seq %r at line %d" % (r["seq"], i))
        if r["prev"] != prev:
            raise StoreError("broken chain at seq %d" % i)
        if r["kind"] not in KINDS or r["provenance"] not in PROVENANCE:
            raise StoreError("bad kind/provenance at seq %d" % i)
        if entry_hash(prev, body) != r["entry_sha256"]:
            raise StoreError("hash mismatch at seq %d" % i)
        prev = r["entry_sha256"]
    return prev


def read_records(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(ln) for ln in f if ln.strip()]


def verify_chain(path):
    """Returns the head hash of a valid chain (GENESIS for an empty file); raises StoreError otherwise."""
    return verify_records(read_records(path))
