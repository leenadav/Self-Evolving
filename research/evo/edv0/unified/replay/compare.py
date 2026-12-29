"""Compare a replay run with FORMAT-2's stored results, as declared in DECLARATION_REPLAY_FORMAT2.md.
    python3 compare.py REPLAY_DIR [STORED_DIR]
Checks per build: scores of every judged item, rule texts, question count, log lines, the no-questions control, test labels. Then re-runs judge2.py
(f48ad076, unchanged copy) on the replay files and on the stored dev files and compares its output line by line. Exit 0 only if everything is identical."""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LABEL = "replay mode: confirmation off, so this does not show no-harm for the K>0 config"
print(LABEL)
D = sys.argv[1]; S = sys.argv[2] if len(sys.argv) > 2 else "/mnt/project-files/newhost/format2/final2"
def environment(oracle):
    import hashlib
    vs = {"python": sys.version.split()[0]}
    for m in ("numpy", "sklearn", "lz4", "PIL"):
        try:
            vs[m] = __import__(m).__version__
        except Exception:
            vs[m] = "missing"
    vs["go"] = subprocess.run(["go", "version"], capture_output=True, text=True).stdout.strip()
    vs["oracle sha256"] = hashlib.sha256(open(oracle, "rb").read()).hexdigest()[:16] if oracle and os.path.exists(oracle) else "not given (set ORACLE=...)"
    return vs
print("environment:", environment(os.environ.get("ORACLE")))
DEV = ("png", "gif", "bmp", "gzip", "wav", "jpeg", "lz4", "bplist")
diff, n = [], 0
for p in sorted(glob.glob(D + "/*_?.json")):
    a = json.load(open(p)); o = json.load(open(os.path.join(S, os.path.basename(p)))); n += 1
    checks = dict(engine_scores=a["scores"]["engine"] == o["scores"]["engine"], rules=a["rules"] == o["rules"], questions=a["questions"] == o["questions"], log=a["said"] == o["said"],
                  no_question_scores=a["scores"]["engine 2, no questions"] == o["scores"]["engine 2, no questions"], test_labels=a["y"] == o["y"], rivals=all(a["scores"][k] == o["scores"][k] for k in o["scores"] if k not in ("engine", "engine 2, no questions")))
    bad = [k for k, v in checks.items() if not v]
    if bad:
        diff.append((os.path.basename(p), bad))
print("builds compared: %d; identical on every per-build check: %d; different: %d" % (n, n - len(diff), len(diff)))
for name, bad in diff:
    print("  DIFFERENT", name, bad)
tmp = tempfile.mkdtemp(); st = os.path.join(tmp, "stored")
os.makedirs(st)
for f in DEV:
    for b in range(3):
        shutil.copy(os.path.join(S, "%s_%d.json" % (f, b)), st)
def judge(d):
    r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "judge2.py"), d], capture_output=True, text=True); return r.stdout.splitlines(), r.returncode
mine, rc1 = judge(D); ref, rc2 = judge(st)
same = mine == ref and rc1 == rc2
print("judge2.py (f48ad076) output identical on replay files and stored dev files: %s (%d lines)" % (same, len(ref)))
for l1, l2 in zip(mine, ref):
    if l1 != l2:
        print("  replay:", l1[:200]); print("  stored:", l2[:200]); break
for l in mine:
    if l.startswith(("LEARNED", "VERDICT", "mean over")):
        print(l)
import hashlib
raw = hashlib.sha256(b"".join(open(p, "rb").read() for p in sorted(glob.glob(D + "/*_?.json")))).hexdigest()[:16]
print("manifest sha of the %d raw replay files: %s" % (n, raw)); print(LABEL)
shutil.rmtree(tmp)
sys.exit(0 if not diff and same and n == 24 else 1)
