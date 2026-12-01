"""Candidate job (trusted text, runs INSIDE the sandbox as uid 62300 through the broker; it executes candidate code, so nothing it
writes is trusted by the gate beyond being data).

  --mode build-replay : copy --src (the D0 go/ tree, <root>/d0) to ./src, apply ./diffs.json in order with `git apply -p1`, build
                        ./cmd/protodetect hermetically (GOTOOLCHAIN=local, GOPROXY=off, -mod=vendor, CGO_ENABLED=0, -trimpath,
                        -buildvcs=false, a fresh GOCACHE), then `protodetect replay --cases ./cases.json` to ./replay.json. The
                        cases file is the backend's inputs-only copy (opaque ids, no labels, no expected answers) with the content
                        pack beside it; this job never sees the frozen answers.
  --mode probe        : copy --src (the D0 go/ tree), apply the diffs, add the gate's boundary-length probe (./probe_test.go) as
                        go/internal/engine/zz_edv0_lengthprobe_test.go and run only that test; it writes ./probe.json.
  --mode test         : copy --src (the whole D0 tree, <root>/base: the full suite needs migration/), apply the diffs, then
                        `go test ./...` in src/go.
Writes ./status.json {"stage": "apply"|"build"|"replay"|"probe"|"test"|"done", "ok": bool, "detail": str, "wall_s": {...}}.
"""
import argparse
import json
import os
import shutil
import subprocess
import time

ap = argparse.ArgumentParser()
ap.add_argument("--mode", choices=("build-replay", "probe", "test"), required=True)
ap.add_argument("--probe-env", default="{}", help="JSON: EDV0_PROBE_LMAX, EDV0_PROBE_SEED, EDV0_PROBE_TIMEOUT_MS")
ap.add_argument("--src", required=True)
ap.add_argument("--toolchain", required=True)
a = ap.parse_args()
here = os.getcwd()
status = {"stage": "apply", "ok": False, "detail": "", "wall_s": {}}


def done(**kw):
    status.update(kw)
    with open(os.path.join(here, "status.json"), "w") as f:
        json.dump(status, f)
    raise SystemExit(0 if status["ok"] else 1)


def run(argv, cwd, env, timeout):
    t = time.monotonic()
    try:
        p = subprocess.run(argv, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
        code, out = p.returncode, p.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        code, out = None, "timeout"
    return code, out[-4000:], time.monotonic() - t


src = os.path.join(here, "src")
shutil.copytree(a.src, src, symlinks=True)
for dp, dns, fns in os.walk(src):  # the read-only source's modes came along; the job's own copy must be writable
    os.chmod(dp, 0o755)
    for n in fns:
        p = os.path.join(dp, n)
        if not os.path.islink(p):
            os.chmod(p, os.stat(p).st_mode | 0o200)
with open(os.path.join(here, "diffs.json")) as f:
    diffs = json.load(f)
genv = {"PATH": "/usr/bin:/bin", "HOME": here, "GIT_CONFIG_NOSYSTEM": "1", "LANG": "C.UTF-8"}
for i, d in enumerate(diffs):
    p = os.path.join(here, "diff-%d.patch" % i)
    with open(p, "w") as f:
        f.write(d)
    code, out, _ = run(["git", "apply", "-p1", "--whitespace=nowarn", p], src, genv, 120)
    if code != 0:
        done(stage="apply", ok=False, detail="diff %d of %d: %s" % (i + 1, len(diffs), out[-800:]))
tc = a.toolchain
env = {"PATH": os.path.join(tc, "bin") + ":/usr/bin:/bin", "GOROOT": tc, "GOTOOLCHAIN": "local", "GOPROXY": "off",
       "GOFLAGS": "-mod=vendor", "CGO_ENABLED": "0", "GOCACHE": os.path.join(here, "gocache"), "GOPATH": os.path.join(here, "gopath"),
       "HOME": here, "TMPDIR": here, "LANG": "C.UTF-8", "GOTELEMETRY": "off"}
gdir = os.path.join(src, "go")
if a.mode == "build-replay":
    code, out, w = run(["go", "build", "-trimpath", "-buildvcs=false", "-o", os.path.join(here, "protodetect"), "./cmd/protodetect"],
                       gdir, env, 900)
    status["wall_s"]["build"] = w
    if code != 0:
        done(stage="build", ok=False, detail=out[-1500:])
    code, out, w = run([os.path.join(here, "protodetect"), "replay", "--cases", os.path.join(here, "cases.json"), "--out",
                        os.path.join(here, "replay.json")], here, env, 600)
    status["wall_s"]["replay"] = w
    if code != 0:
        done(stage="replay", ok=False, detail=out[-1500:])
    done(stage="done", ok=True, detail=out.strip()[-300:])
elif a.mode == "probe":
    shutil.copyfile(os.path.join(here, "probe_test.go"), os.path.join(gdir, "internal", "engine", "zz_edv0_lengthprobe_test.go"))
    penv = dict(env, EDV0_PROBE_OUT=os.path.join(here, "probe.json"))
    penv.update({k: str(v) for k, v in json.loads(a.probe_env).items() if k in ("EDV0_PROBE_LMAX", "EDV0_PROBE_SEED", "EDV0_PROBE_TIMEOUT_MS")})
    code, out, w = run(["go", "test", "-count=1", "-timeout", "1500s", "-run", "^TestEDV0LengthProbe$", "./internal/engine/"], gdir, penv, 1800)
    status["wall_s"]["probe"] = w
    done(stage="probe" if code != 0 else "done", ok=code == 0, detail=out[-1500:])
else:
    code, out, w = run(["go", "test", "./..."], gdir, env, 1800)
    status["wall_s"]["test"] = w
    done(stage="test" if code != 0 else "done", ok=code == 0, detail=out[-2000:])
