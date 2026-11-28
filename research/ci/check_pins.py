"""Fail when a pinned or frozen artifact no longer matches its committed sha256.

Checks, over the tracked tree only:
  1. every entry of every tracked `*.sha256` sidecar (`<hash>  <name>`), resolved next to the sidecar as
     `<name>`, `<name>.txt`, `src/<basename>.txt` or `src/<basename>`, or through `sidecar_aliases` in pins.json
     (an alias `clone:<path>` is a file that exists only in the reconstructed clone and is checked by
     clone_check.py); an entry that resolves to nothing fails;
  2. the `*_sha256` fields of the freeze manifests listed in pins.json (an unmapped top-level `*_sha256` field
     fails, so a new pin cannot go unchecked) and their `pinned_base`;
  3. hashes declared in prose (pins.json `declared`): the hash must still be written in the declaring file and
     the file must match it;
  4. `sidecar_superseded`: a sidecar entry whose file was legitimately re-pinned elsewhere is proved against the
     file at the commit it was written for (`git show`), and the file now against its current pin.
A mismatch is a broken freeze: report it, never edit the hash to match. Python 3.9, standard library only.
Usage: check_pins.py [--root DIR] [--pins FILE] [--summary FILE]   |   check_pins.py --self-test
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HEX64 = re.compile(r"^[0-9a-f]{64}$")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    return subprocess.run(["git", *args], cwd=str(root), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout  # noqa: S603,S607


def tracked(root):
    return {name.decode() for name in git(root, "ls-files", "-z").split(b"\0") if name}


def parse_sidecar(text):
    entries = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2 or not HEX64.match(parts[0].lower()):
            entries.append((number, None, line.strip()))
            continue
        entries.append((number, parts[0].lower(), parts[1].strip().lstrip("*")))
    return entries


def resolve(sidecar, name, files):
    base = os.path.dirname(sidecar)
    leaf = os.path.basename(name)
    for candidate in (name, name + ".txt", "src/" + leaf + ".txt", "src/" + leaf):
        path = os.path.normpath(os.path.join(base, candidate))
        if path in files:
            return path
    return None


def check(root, pins):
    root = Path(root)
    files = tracked(root)
    ok, problems, deferred = [], [], []

    def file_hash(path):
        return sha256_bytes((root / path).read_bytes())

    def expect(label, path, want):
        if path not in files:
            problems.append("{}: {} is not a tracked file".format(label, path))
        elif file_hash(path) != want:
            problems.append("{}: {} has sha256 {}, pinned {}".format(label, path, file_hash(path), want))
        else:
            ok.append(path)

    aliases = pins.get("sidecar_aliases", {})
    superseded = {(s["sidecar"], s["entry"]): s for s in pins.get("sidecar_superseded", [])}
    manifests = {m["file"]: m for m in pins.get("manifests", [])}
    for sidecar in list(aliases) + [s for s, _ in superseded]:
        if sidecar not in files:
            problems.append("pins.json names a sidecar that is not tracked: " + sidecar)

    for sidecar in sorted(f for f in files if f.endswith(".sha256")):
        for number, want, name in parse_sidecar((root / sidecar).read_text(encoding="utf-8")):
            label = "{}:{}".format(sidecar, number)
            if want is None:
                problems.append("{}: not a '<sha256>  <name>' line: {}".format(label, name))
                continue
            if (sidecar, name) in superseded:
                entry = superseded[(sidecar, name)]
                path = os.path.normpath(os.path.join(os.path.dirname(sidecar), name))
                try:
                    old = sha256_bytes(git(root, "show", "{}:{}".format(entry["pinned_at_commit"], path)))
                except subprocess.CalledProcessError:
                    problems.append("{}: cannot read {} at {} (shallow clone?)".format(label, path, entry["pinned_at_commit"]))
                    continue
                if old != want:
                    problems.append("{}: {} at {} has sha256 {}, sidecar says {}".format(label, path, entry["pinned_at_commit"], old, want))
                    continue
                current = entry["current_pin"]
                manifest = json.loads((root / current["manifest"]).read_text(encoding="utf-8"))
                expect(label + " (superseded, current pin " + current["manifest"] + ")", path, manifest[current["field"]])
                continue
            alias = aliases.get(sidecar, {}).get(name)
            if alias and alias.startswith("clone:"):
                deferred.append("{} -> {}".format(name, alias))
                continue
            path = alias or resolve(sidecar, name, files)
            if path is None:
                problems.append("{}: {} resolves to no tracked file (add a sidecar_aliases entry)".format(label, name))
                continue
            expect(label, path, want)

    for name, spec in manifests.items():
        if name not in files:
            problems.append("manifest not tracked: " + name)
            continue
        data = json.loads((root / name).read_text(encoding="utf-8"))
        if "pinned_base" in data and data["pinned_base"] != pins.get("pinned_base"):
            problems.append("{}: pinned_base {} differs from pins.json {}".format(name, data["pinned_base"], pins.get("pinned_base")))
        for field in sorted(k for k in data if k.endswith("_sha256") and HEX64.match(str(data[k]))):
            if field not in spec["pairs"]:
                problems.append("{}: field {} is not mapped to a file in pins.json".format(name, field))
        for field, rel in sorted(spec["pairs"].items()):
            if field not in data or not HEX64.match(str(data[field])):
                problems.append("{}: field {} is missing or not a sha256".format(name, field))
                continue
            expect("{} {}".format(name, field), os.path.normpath(os.path.join(spec["base"], rel)), data[field])

    for entry in pins.get("declared", []):
        where = entry["declared_in"]
        if where not in files or entry["sha256"] not in (root / where).read_text(encoding="utf-8"):
            problems.append("declared pin {} for {} is no longer written in {}".format(entry["sha256"][:12], entry["file"], where))
            continue
        expect("declared in " + where, entry["file"], entry["sha256"])

    return ok, problems, deferred


def report(ok, problems, deferred):
    lines = ["pins: {} hash checks passed, {} deferred to the clone check".format(len(ok), len(deferred))]
    lines += ["  deferred: " + d for d in deferred]
    lines += ["  FAILED " + p for p in problems]
    lines.append("pins: " + ("ok" if not problems else "FAILED, {} problem(s)".format(len(problems))))
    return lines


def self_test():
    tree = Path(tempfile.mkdtemp(prefix="pins-self-test-"))

    def run(*args):
        subprocess.run(["git", *args], cwd=str(tree), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # noqa: S603,S607

    def write(path, data):
        (tree / path).parent.mkdir(parents=True, exist_ok=True)
        (tree / path).write_bytes(data)

    run("init", "-q")
    run("config", "user.email", "ci@example.invalid")
    run("config", "user.name", "ci")
    h = sha256_bytes
    write("a/src/x.go.txt", b"x")
    write("a/F.sha256", "{}  src/x.go\n".format(h(b"x")).encode())
    write("a/old.md", b"v1")
    write("a/O.sha256", "{}  old.md\n".format(h(b"v1")).encode())
    run("add", "-A")
    run("commit", "-qm", "one")
    first = git(tree, "rev-parse", "HEAD").decode().strip()
    write("a/old.md", b"v2")
    write("a/M.json", json.dumps({"pinned_base": "p", "doc_sha256": h(b"v2")}).encode())
    write("a/README.md", ("pin " + h(b"x")).encode())
    run("add", "-A")
    run("commit", "-qm", "two")
    pins = {
        "pinned_base": "p",
        "sidecar_superseded": [{"sidecar": "a/O.sha256", "entry": "old.md", "pinned_at_commit": first,
                                "current_pin": {"manifest": "a/M.json", "field": "doc_sha256"}}],
        "manifests": [{"file": "a/M.json", "base": "a", "pairs": {"doc_sha256": "old.md"}}],
        "declared": [{"file": "a/src/x.go.txt", "sha256": h(b"x"), "declared_in": "a/README.md"}],
    }
    ok, problems, _ = check(tree, pins)
    assert problems == [] and len(ok) == 4, (ok, problems)
    write("a/src/x.go.txt", b"tampered")
    _, problems, _ = check(tree, pins)
    assert sum("has sha256" in p for p in problems) == 2, problems
    write("a/src/x.go.txt", b"x")
    write("a/M.json", json.dumps({"pinned_base": "q", "doc_sha256": h(b"v2"), "new_sha256": h(b"v2")}).encode())
    _, problems, _ = check(tree, pins)
    assert any("pinned_base" in p for p in problems) and any("not mapped" in p for p in problems), problems
    write("a/M.json", json.dumps({"pinned_base": "p", "doc_sha256": h(b"v2")}).encode())
    write("a/G.sha256", "{}  missing.go\n".format(h(b"m")).encode())
    run("add", "-A")
    _, problems, _ = check(tree, pins)
    assert any("resolves to no tracked file" in p for p in problems), problems
    print("check_pins self-test: ok")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Verify pinned and frozen sha256 hashes.")
    here = Path(__file__).resolve().parent
    parser.add_argument("--root", default=str(here.parents[1]))
    parser.add_argument("--pins", default=str(here / "pins.json"))
    parser.add_argument("--summary")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    pins = json.loads(Path(args.pins).read_text(encoding="utf-8"))
    ok, problems, deferred = check(args.root, pins)
    lines = report(ok, problems, deferred)
    print("\n".join(lines))
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
