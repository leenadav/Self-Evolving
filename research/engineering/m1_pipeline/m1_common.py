"""Shared helpers for the M1 pipeline. Target-free: nothing here names a target, port, constant or site.
Python 3.9, standard library only. All run-time reads go through read_logged(), which records them for the provenance check."""
import hashlib, json, os, sys, time

PROV = []  # (path, sha256) of every file read at run time


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def read_logged(path, mode="rb"):
    with open(path, mode) as f:
        data = f.read()
    raw = data if isinstance(data, bytes) else data.encode()
    PROV.append((os.path.abspath(path), sha256_bytes(raw)))
    return data


def read_jsonl(path):
    out = []
    for line in read_logged(path, "r").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def pipeline_sha256():
    """Hash of the pipeline's own files (sorted names and contents), so the report states which code produced it."""
    here = os.path.dirname(os.path.abspath(__file__))
    h = hashlib.sha256()
    for name in sorted(n for n in os.listdir(here) if n.endswith(".py") or n == "LOCK.txt"):  # LOCK.txt pins the interpreter and states there are no third-party dependencies
        h.update(name.encode() + b"\0")
        with open(os.path.join(here, name), "rb") as f:
            h.update(f.read() + b"\0")
    return h.hexdigest()


class Budget:
    def __init__(self, spec):
        spec = spec or {}
        self.wall = spec.get("wall_seconds") or 1e9
        self.refq = spec.get("reference_queries") or 10 ** 9
        self.t0 = time.time()
        self.exec_calls = 0

    def left(self):
        return self.wall - (time.time() - self.t0)
