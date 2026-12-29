"""Freeze and check the unified core by sha (rev 1.2 point 4: one core sha per field test, listed in its RESULT).
    python3 tools/freeze.py                  print every core file sha, the combined core sha, and the protected-path check
    python3 tools/freeze.py --write FILE     also write the freeze list to FILE
    python3 tools/freeze.py --check FILE     exit 1 unless the core equals the list in FILE (the CF's 'core diff is empty')
    python3 tools/freeze.py --protected      exit 1 unless the EDv0 admission gates and the six original core files are byte-identical to main (rev 1.4)"""
import hashlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))          # research/evo/edv0
REPO = os.path.dirname(os.path.dirname(os.path.dirname(ROOT)))
BASE = "cb935d2c23e54f4b01997ef1614bdce6e27207d7"
PROTECTED = ["research/evo/gate"] + ["research/evo/edv0/core/%s.py" % n for n in ("loop", "checker", "store", "triage", "observe", "economics")] + ["research/evo/edv0/run/gate_client.py"]


def core():
    out = []
    for f in sorted(os.listdir(os.path.join(ROOT, "core"))):
        if f.endswith(".py"):
            out.append(("core/" + f, hashlib.sha256(open(os.path.join(ROOT, "core", f), "rb").read()).hexdigest()))
    return out, hashlib.sha256("".join("%s %s\n" % x for x in out).encode()).hexdigest()


def protected():
    r = subprocess.run(["git", "-C", REPO, "diff", "--stat", BASE, "--"] + PROTECTED, capture_output=True, text=True)
    return r.stdout.strip() == "" and r.returncode == 0, r.stdout.strip()


a = sys.argv[1:]
out, comb = core(); text = "".join("%s %s\n" % x for x in out) + "core %s\n" % comb
ok, diff = protected()
if a[:1] == ["--protected"]:
    print("protected paths identical to main %s: %s" % (BASE[:8], ok)); print(diff); sys.exit(0 if ok else 1)
if a[:1] == ["--check"]:
    if open(a[1]).read().strip() != text.strip():
        print("CORE CHANGED since the freeze in", a[1]); print(text); sys.exit(1)
    print("core identical to the freeze, sha", comb); sys.exit(0)
print(text, end=""); print("protected paths (gate tree, six original core files, gate_client) identical to main %s: %s" % (BASE[:8], ok))
if a[:1] == ["--write"]:
    open(a[1], "w").write(text)
