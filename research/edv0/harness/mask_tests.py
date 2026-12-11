"""Mask custody tests (PI 22:24Z condition 2). usage: python3 -B mask_tests.py EDV0_DIR SCRATCH
 1 real_masks_empty_python:  inside the mask, every MASK_LIST dir lists empty from a Python subprocess (names only; nothing read)
 2 real_masks_empty_go:      the same from a Go binary built and run inside the mask
 3 planted_unreadable_python: a planted file in a temp stand-in dir is readable unmasked and unreadable masked (cat subprocess)
 4 planted_unreadable_go:     the same file is unreadable from a Go binary built inside the mask (go toolchain runs masked)
 5 real_build_ok_masked:      edv0's own build.py (Go build through nested unshare -rn) succeeds inside the mask
 6 refuse_missing_path / 7 refuse_bad_sha: mask_exec exits 97 before the command starts"""
import glob
import hashlib
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as Hn  # noqa: E402

edv0, scratch = sys.argv[1], sys.argv[2]
tmp = tempfile.mkdtemp(dir=scratch)
res = {}
GO = sorted(glob.glob(os.path.expanduser("~/go/pkg/mod/golang.org/toolchain@v0.0.1-go*.linux-amd64/bin/go")))[-1]


STATUS = os.path.join(tmp, "status.json")


def masked(lst, sha, cmd, need=(), **kw):
    env = dict(kw.pop("env", os.environ), MASK_NEED=os.pathsep.join(need))
    return subprocess.run(["unshare", "-r", "-m", sys.executable, "-B", os.path.join(HERE, "mask_exec.py"), lst, sha, STATUS, "--"] + cmd,
                          capture_output=True, text=True, env=env, **kw)


real = [x.strip() for x in open(Hn.MASK_LIST) if x.startswith("/")]
r = masked(Hn.MASK_LIST, Hn.MASK_SHA, [sys.executable, "-c", "import os,sys,json; print(json.dumps([len(os.listdir(p)) for p in sys.argv[1:]]))"] + real)
st = json.load(open(STATUS)) if r.returncode == 0 else {}
# per path the test reports only "unreadable" (0 entries visible); it never reads or prints contents
res["real_masks_empty_python"] = r.returncode == 0 and json.loads(r.stdout) == [0] * len(real) and st.get("per_path") == ["unreadable"] * len(real)
res["canary_unreadable_in_child"] = st.get("canary") == "unreadable"
r = masked(Hn.MASK_LIST, Hn.MASK_SHA, ["cat", Hn.MASK_LIST])
res["list_file_hidden_in_child"] = r.returncode == 0 and r.stdout == "" and os.path.getsize(Hn.MASK_LIST) > 0

# a small Go program: lists dirs given as args (count of entries) or reads a file given after "read"
mod = os.path.join(tmp, "gomod")
os.makedirs(mod)
open(os.path.join(mod, "go.mod"), "w").write("module masktest\n\ngo 1.21\n")
open(os.path.join(mod, "main.go"), "w").write('''package main

import (
	"fmt"
	"os"
)

func main() {
	if os.Args[1] == "read" {
		_, err := os.ReadFile(os.Args[2])
		fmt.Println(err == nil)
		return
	}
	n := 0
	for _, p := range os.Args[1:] {
		e, err := os.ReadDir(p)
		if err != nil {
			fmt.Println("err", p)
			os.Exit(3)
		}
		n += len(e)
	}
	fmt.Println(n)
}
''')
goenv = dict(os.environ, GOTOOLCHAIN="local", GOPROXY="off", GOFLAGS="-mod=mod", GOCACHE=os.path.join(tmp, "gocache"), CGO_ENABLED="0",
             GOROOT=os.path.dirname(os.path.dirname(GO)))
binp = os.path.join(tmp, "masktest")
build_cmd = [GO, "build", "-o", binp, "."]
r = masked(Hn.MASK_LIST, Hn.MASK_SHA, ["sh", "-c", 'cd "$0" && "$@"', mod] + build_cmd, env=goenv)
built_masked = r.returncode == 0
if not built_masked:
    sys.stderr.write("go build masked failed: rc %d %s\n" % (r.returncode, r.stderr[-600:]))
r = masked(Hn.MASK_LIST, Hn.MASK_SHA, [binp] + real)
res["real_masks_empty_go"] = built_masked and r.returncode == 0 and r.stdout.strip() == "0"

# planted stand-in
stand = os.path.join(tmp, "stand_in_sealed")
os.makedirs(stand)
planted = os.path.join(stand, "planted.txt")
open(planted, "w").write("planted\n")
lst = os.path.join(tmp, "mask_test_list.txt")
open(lst, "w").write(stand + "\n")
sha = hashlib.sha256(open(lst, "rb").read()).hexdigest()
un = subprocess.run(["cat", planted], capture_output=True, text=True)
canary_d = os.path.join(tmp, "x_canary_masked")
os.makedirs(canary_d)
open(os.path.join(canary_d, "canary.txt"), "w").write("c\n")
open(lst, "w").write(stand + "\n" + canary_d + "\n")
sha = hashlib.sha256(open(lst, "rb").read()).hexdigest()
r = masked(lst, sha, [sys.executable, "-c", "import subprocess,sys; sys.exit(subprocess.run(['cat', sys.argv[1]], capture_output=True).returncode)", planted])
res["planted_unreadable_python"] = un.returncode == 0 and r.returncode != 0
r1 = subprocess.run([binp, "read", planted], capture_output=True, text=True)
r2 = masked(lst, sha, ["sh", "-c", 'cd "$0" && "$1" build -o "$2" . && "$2" read "$3"', mod, GO, binp + "2", planted], env=goenv)
res["planted_unreadable_go"] = r1.stdout.strip() == "true" and r2.returncode == 0 and r2.stdout.strip().endswith("false")

# edv0's own Go build inside the mask
t = os.path.join(tmp, "tree")
os.makedirs(t)
subprocess.run("git -C /home/user/protocol-detector archive e5c0f90 | tar -x -C %s" % t, shell=True, check=True)
r = masked(Hn.MASK_LIST, Hn.MASK_SHA, [sys.executable, "-B", "adapter/protocol/build.py", "--tree", t, "--out", os.path.join(tmp, "out"),
                                        "--cache", os.path.join(tmp, "cache")], cwd=edv0)
res["real_build_ok_masked"] = r.returncode == 0 and '"ok": true' in r.stdout

# fail closed
bad = os.path.join(tmp, "bad_list.txt")
open(bad, "w").write("/nonexistent/sealed_dir\n" + canary_d + "\n")
r = masked(bad, hashlib.sha256(open(bad, "rb").read()).hexdigest(), ["true"])
res["refuse_missing_path"] = r.returncode == 97
r = masked(Hn.MASK_LIST, "0" * 64, ["true"])
res["refuse_bad_sha"] = r.returncode == 97
r = masked(lst, sha, ["true"], need=[planted])
res["refuse_needed_path_masked"] = r.returncode == 97
nocan = os.path.join(tmp, "nocanary_list.txt")
open(nocan, "w").write(stand + "\n")
r = masked(nocan, hashlib.sha256(open(nocan, "rb").read()).hexdigest(), ["true"])
res["refuse_no_canary"] = r.returncode == 97
print(json.dumps(res, sort_keys=True))
subprocess.run(["rm", "-rf", tmp])
sys.exit(0 if all(res.values()) else 1)
