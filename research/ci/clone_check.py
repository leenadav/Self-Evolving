"""Rebuild the experimental clone from committed patches and check it against the freezes.

The Go sources of the C gate, the L1 loop (with its contract-check hook) and variant F are committed as patches
against protocol-detector at the pinned commit. This applies them, in pins.json order, to a checkout of that
commit (which it never pushes or changes upstream), proves that every frozen file of the result matches its
sidecar hash, and with --test runs the Go tests of the clone's experimental packages (`-short`, offline,
vendored, the pinned toolchain from the checkout's go.mod). Python 3.9, standard library only.
Usage: clone_check.py --pd DIR [--test] [--summary FILE]
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def run(args, cwd, env=None):
    return subprocess.run(args, cwd=str(cwd), env=env, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode()  # noqa: S603


def entries(sidecar):
    for line in (ROOT / sidecar).read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split(None, 1)
            yield digest.lower(), name.strip().lstrip("*")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Rebuild the clone from patches and check its freezes.")
    parser.add_argument("--pd", required=True, help="protocol-detector checkout at the pinned commit")
    parser.add_argument("--pins", default=str(HERE / "pins.json"))
    parser.add_argument("--test", action="store_true", help="also run the Go tests of the experimental packages")
    parser.add_argument("--summary")
    args = parser.parse_args(argv)
    pins = json.loads(Path(args.pins).read_text(encoding="utf-8"))
    clone = pins["clone"]
    pd = Path(args.pd).resolve()
    lines, problems = [], []

    head = run(["git", "rev-parse", "HEAD"], pd).strip()
    if head != pins["pinned_base"]:
        problems.append("protocol-detector checkout is at {}, pinned {}".format(head, pins["pinned_base"]))
    if run(["git", "status", "--porcelain"], pd).strip():
        problems.append("protocol-detector checkout is not clean before the patches")
    if not problems:
        for patch in clone["patches"]:
            try:
                run(["git", "apply", "--whitespace=nowarn", str(ROOT / patch)], pd)
                lines.append("applied " + patch)
            except subprocess.CalledProcessError as error:
                problems.append("{} does not apply: {}".format(patch, error.stdout.decode().strip()[:400]))
                break

    checked = 0
    if not problems:
        for freeze in clone["freezes"]:
            for digest, name in entries(freeze["sidecar"]):
                if name in freeze.get("skip", []):
                    continue
                rel = name
                if freeze.get("strip_prefix") and rel.startswith(freeze["strip_prefix"]):
                    rel = rel[len(freeze["strip_prefix"]):]
                if freeze.get("strip_suffix") and rel.endswith(freeze["strip_suffix"]):
                    rel = rel[: -len(freeze["strip_suffix"])]
                path = pd / freeze["root"] / rel
                if not path.is_file():
                    problems.append("{}: {} is not in the rebuilt clone ({})".format(freeze["sidecar"], name, path.relative_to(pd)))
                    continue
                got = hashlib.sha256(path.read_bytes()).hexdigest()
                checked += 1
                if got != digest:
                    problems.append("{}: clone file {} has sha256 {}, frozen {}".format(freeze["sidecar"], path.relative_to(pd), got, digest))
        lines.append("clone freeze: {} frozen files checked in the rebuilt clone".format(checked))

    if not problems and args.test:
        env = dict(os.environ, GOTOOLCHAIN="local", GOPROXY="off", GOFLAGS="-mod=vendor", GOWORK="off")
        cmd = ["go", "test", "-short", "-count=1"] + clone["go_packages"]
        try:
            out = run(cmd, pd / "go", env)
            lines.append("$ " + " ".join(cmd))
            lines.extend(out.strip().splitlines())
        except subprocess.CalledProcessError as error:
            problems.append("go test failed:\n" + error.stdout.decode()[-4000:])

    lines += ["  FAILED " + p for p in problems]
    lines.append("clone check: " + ("ok" if not problems else "FAILED, {} problem(s)".format(len(problems))))
    print("\n".join(lines))
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as handle:
            handle.write("```\n" + "\n".join(lines) + "\n```\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
