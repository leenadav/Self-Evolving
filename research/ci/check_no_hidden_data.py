"""Fail when a tracked file looks like hidden, held-out or sealed data, a raw capture, or a TLS key log.

Hidden data lives with the falsifiers; the repository holds only its hashes. Rules, over `git ls-files`:
  capture   a capture file name (.pcap, .pcapng, .cap, .erf, .snoop, also compressed) or capture magic bytes
            (pcap, pcap-ns, pcapng) at the start of any file or of a gzip file's decompressed content;
  keylog    an NSS key-log line or key-log file name (rule taken from protocol-detector tools/check_no_keylogs.py);
  path      a directory named hidden, held-out/heldout, holdout, sealed, private, companion, secret(s) or s6;
  name      a data file (.json, .jsonl, .csv, .gz, .bin, .npz, .pkl, ...) whose name says hidden, held-out,
            holdout, sealed, companion, private, secret, mutant or answers;
  blob      a data file with a quoted hex string over 128 characters or a base64 string of 120 or more (packet
            bytes; a sha256 or sha512 is shorter);
  size      a file over max_bytes.
Exceptions are in data_guard.json, each pinned by sha256 with a reason: a changed file loses its exception.
An exception for an untracked file fails too, so the list cannot go stale. Python 3.9, standard library only.
Usage: check_no_hidden_data.py [--root DIR] [--config FILE] [--summary FILE]   |   --self-test
"""
import argparse
import gzip
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CAPTURE_EXT = (".pcap", ".pcapng", ".cap", ".erf", ".snoop", ".ntar")
COMPRESSED = (".gz", ".xz", ".zst", ".bz2", ".zip")
DATA_EXT = (".json", ".jsonl", ".ndjson", ".csv", ".tsv", ".bin", ".dat", ".raw", ".gz", ".xz", ".zst", ".bz2", ".zip",
            ".tar", ".tgz", ".npz", ".npy", ".pkl", ".pickle", ".parquet", ".feather", ".h5", ".db", ".sqlite")
MAGIC = (b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d", b"\x0a\x0d\x0d\x0a")
HIDDEN_DIRS = {"hidden", "heldout", "holdout", "sealed", "private", "companion", "secret", "secrets", "s6"}
HIDDEN_WORDS = ("hidden", "heldout", "holdout", "sealed", "companion", "private", "secret", "mutant", "answers")
HEX_BLOB = re.compile(rb"[\"'][0-9a-fA-F]{129,}[\"']")
B64_BLOB = re.compile(rb"[\"'](?=[A-Za-z0-9+/]*[0-9+/])[A-Za-z0-9+/]{120,}={0,2}[\"']")
KEYLOG = re.compile(rb"^(CLIENT_RANDOM|(CLIENT|SERVER)_(HANDSHAKE|EARLY)?_?TRAFFIC_SECRET(_0|_N)?|EXPORTER_SECRET|EARLY_EXPORTER_SECRET)\s+[0-9a-fA-F]{64}\s+[0-9a-fA-F]{64,96}\s*$", re.M)
GZIP_LIMIT = 64 << 20


def norm(text):
    return re.sub(r"[-_. ]", "", text.lower())


def tracked(root):
    out = subprocess.run(["git", "ls-files", "-z"], cwd=str(root), stdout=subprocess.PIPE, check=True).stdout  # noqa: S603,S607
    return sorted(name.decode() for name in out.split(b"\0") if name)


def content(path, data):
    """The bytes the content rules read: a gzip file's decompressed content (capped), else the file."""
    if path.lower().endswith(".gz"):
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as handle:
                return handle.read(GZIP_LIMIT)
        except (OSError, EOFError):
            return data
    return data


def check(root, config):
    root = Path(root)
    files = tracked(root)
    present = set(files)
    problems = []
    used = set()

    def allowed(kind, name, digest):
        entry = config.get(kind, {}).get(name)
        if entry is None:
            return False
        used.add((kind, name))
        if entry.get("sha256") != digest:
            problems.append("{}: allow-listed in {} at sha256 {}..., now {}...; review it again".format(name, kind, str(entry.get("sha256"))[:12], digest[:12]))
            return True
        return True

    for name in files:
        path = root / name
        if not path.is_file():
            continue
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        lower = name.lower()
        stem = lower
        for ext in COMPRESSED:
            if stem.endswith(ext):
                stem = stem[: -len(ext)]
        leaf = lower.rsplit("/", 1)[-1]
        body = content(name, data)
        if stem.endswith(CAPTURE_EXT):
            problems.append("{}: capture file name (commit its sha256 only)".format(name))
        elif body[:4] in MAGIC or data[:4] in MAGIC:
            problems.append("{}: capture magic bytes (commit its sha256 only)".format(name))
        if leaf.endswith((".keys", ".keylog", "sslkeylog.txt", "keylog.txt")) or KEYLOG.search(body):
            problems.append("{}: TLS key log".format(name))
        dirs = [norm(part) for part in name.split("/")[:-1]]
        if any(part in HIDDEN_DIRS for part in dirs):
            problems.append("{}: inside a directory named for hidden or held-out data".format(name))
        is_data = lower.endswith(DATA_EXT)
        if is_data and any(word in norm(leaf) for word in HIDDEN_WORDS) and not allowed("allow_name", name, digest):
            problems.append("{}: data file named as hidden, held-out or sealed".format(name))
        if is_data and (HEX_BLOB.search(body) or B64_BLOB.search(body)) and not allowed("allow_blob", name, digest):
            problems.append("{}: data file carries raw byte strings (hex over 128 or base64 of 120+ characters)".format(name))
        if len(data) > config.get("max_bytes", 1 << 20) and not allowed("allow_large", name, digest):
            problems.append("{}: {} bytes, over the {} byte limit".format(name, len(data), config.get("max_bytes", 1 << 20)))

    for kind in ("allow_large", "allow_name", "allow_blob"):
        for name in config.get(kind, {}):
            if name not in present:
                problems.append("{} names a file that is not tracked: {}".format(kind, name))
            elif (kind, name) not in used:
                problems.append("{} entry no longer needed, remove it: {}".format(kind, name))
    return len(files), problems


def report(count, problems):
    lines = ["hidden-data guard: {} tracked files checked".format(count)]
    lines += ["  FAILED " + p for p in problems]
    lines.append("hidden-data guard: " + ("ok, hashes only" if not problems else "FAILED, {} problem(s)".format(len(problems))))
    return lines


def self_test():
    tree = Path(tempfile.mkdtemp(prefix="guard-self-test-"))
    subprocess.run(["git", "init", "-q"], cwd=str(tree), check=True)  # noqa: S603,S607

    def problems_with(files, config=None):
        for old in tracked(tree):
            subprocess.run(["git", "rm", "-q", "--cached", old], cwd=str(tree), check=True)  # noqa: S603,S607
            (tree / old).unlink()
        for name, data in files.items():
            (tree / name).parent.mkdir(parents=True, exist_ok=True)
            (tree / name).write_bytes(data)
            subprocess.run(["git", "add", name], cwd=str(tree), check=True)  # noqa: S603,S607
        return check(tree, config or {"max_bytes": 100})[1]

    h = hashlib.sha256
    assert problems_with({"a/ok.json": b'{"sha256": "' + b"ab" * 32 + b'"}', "a/README.md": b"sealed commitments"}) == []
    assert problems_with({"x.pcap": b"x"})[0].endswith("capture file name (commit its sha256 only)")
    assert "magic" in problems_with({"x.bin": b"\xd4\xc3\xb2\xa1rest"})[0]
    assert "magic" in problems_with({"x.jsonl.gz": gzip.compress(b"\x0a\x0d\x0d\x0arest")})[0]
    assert "capture" in problems_with({"t/y.pcapng.gz": gzip.compress(b"z")})[0]
    assert "key log" in problems_with({"k.txt": b"CLIENT_RANDOM " + b"1" * 64 + b" " + b"2" * 96 + b"\n"})[0]
    assert "directory" in problems_with({"r/held_out/n.md": b"x"})[0]
    assert "directory" in problems_with({"r/S6/n.py": b"x"})[0]
    assert "named as hidden" in problems_with({"r/hidden_companion.json": b"{}"})[0]
    assert problems_with({"r/heldout.go.txt": b"code"}) == []
    assert "raw byte strings" in problems_with({"r/d.json": b'{"payload": "' + b"0a" * 70 + b'"}'})[0]
    assert "raw byte strings" in problems_with({"r/d.jsonl": b'{"b": "' + b"QUJ0" * 40 + b'"}'})[0]
    assert "byte limit" in problems_with({"big.md": b"x" * 101})[0]
    big = b"x" * 101
    assert problems_with({"big.md": big}, {"max_bytes": 100, "allow_large": {"big.md": {"sha256": h(big).hexdigest()}}}) == []
    assert "review it again" in problems_with({"big.md": big + b"y"}, {"max_bytes": 100, "allow_large": {"big.md": {"sha256": h(big).hexdigest()}}})[0]
    assert "not tracked" in problems_with({"a.md": b"x"}, {"allow_large": {"gone.bin": {"sha256": "0"}}})[0]
    print("check_no_hidden_data self-test: ok")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fail on committed hidden, held-out or sealed data or raw captures.")
    here = Path(__file__).resolve().parent
    parser.add_argument("--root", default=str(here.parents[1]))
    parser.add_argument("--config", default=str(here / "data_guard.json"))
    parser.add_argument("--summary")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    count, problems = check(args.root, config)
    lines = report(count, problems)
    print("\n".join(lines))
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
