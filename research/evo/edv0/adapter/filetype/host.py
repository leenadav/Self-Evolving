#!/usr/bin/env python3
"""Put the learned rules into an ISOLATED copy of mimetype and check them there. Upstream is never changed.

  python3 host.py --module DIR --result result.json --test DIR --work DIR
Four builds: original, gap (the format's detector removed), learned, and the original reading whole files. Reports how many test files
each calls by the right name, every change on files of other formats, agreement of the Go and Python rule, and upstream's own tests.
"""
import argparse
import collections
import json
import os
import shutil
import subprocess

import emit_go
import run
import strings

ENV = dict(os.environ, GOPROXY="off", GOFLAGS="-mod=mod", GOTOOLCHAIN="local")
MAIN = '''package main
import ("fmt";"os";"strings";"github.com/gabriel-vasile/mimetype")
func main(){ if os.Args[1]=="full" { mimetype.SetLimit(0) }
 for _,f:=range os.Args[2:]{ m,e:=mimetype.DetectFile(f); if e!=nil{panic(e)}; c:=[]string{}
  for x:=m;x!=nil;x=x.Parent(){ c=append(c,strings.SplitN(x.String(),";",2)[0]) }; fmt.Println(strings.Join(c," ")) } }
'''
NAME = {"doc": "application/msword", "ppt": "application/vnd.ms-powerpoint", "xml": "text/xml"}


def build(work, tag, module, dets, edit=None):
    d = os.path.join(work, tag)
    shutil.copytree(module, d + "/m")
    subprocess.run(["chmod", "-R", "u+w", d], check=True)
    if dets:
        emit_go.install(d + "/m", dets)
    if edit:
        edit(d + "/m")
    os.makedirs(d + "/x")
    open(d + "/x/main.go", "w").write(MAIN)
    open(d + "/x/go.mod", "w").write("module x\ngo 1.24\nrequire github.com/gabriel-vasile/mimetype v1.4.17\n"
                                     "replace github.com/gabriel-vasile/mimetype => ../m\n")
    subprocess.run(["go", "build", "-o", "../bin", "."], cwd=d + "/x", env=ENV, check=True)
    return d


def ask(d, files, mode="head"):
    return [ln.split() for ln in subprocess.run([d + "/bin", mode] + files, check=True, capture_output=True, text=True).stdout.splitlines()]


def main():
    ap = argparse.ArgumentParser()
    for k in ("--module", "--result", "--test", "--work"):
        ap.add_argument(k, required=True)
    a = ap.parse_args()
    res = json.load(open(a.result))["formats"]
    R, X = run.load(a.test)
    files = [os.path.join(a.test, "files", "%s.bin" % r["id"]) for r in R]
    orig = build(a.work, "original", a.module, None)
    o, whole = ask(orig, files), ask(orig, files, "full")
    for f in sorted(res):
        rules = [[tuple((p, bytes.fromhex(s)) for p, s in c) for c in r] for r in res[f]["rules"]]
        g = ask(build(a.work, "gap_" + f, a.module, {f: None}), files)
        ld = build(a.work, "learned_" + f, a.module, {f: rules})
        new = ask(ld, files)
        py = [strings.vote(rules, x) for x in X]
        n = sum(r["y"] == f for r in R)
        hit = lambda A: sum(NAME[f] in c for c, r in zip(A, R) if r["y"] == f)  # noqa: E731
        fp = lambda A: sum(NAME[f] in c for c, r in zip(A, R) if r["y"] != f and not (f == "xml" and r["y"] == "kml"))  # noqa: E731
        print("%s: right name  original %d/%d, gap %d, learned %d, original on whole files %d; wrong name on other files: original %d, "
              "learned %d" % (f, hit(o), n, hit(g), hit(new), hit(whole), fp(o), fp(new)))
        print("   Go says yes where the Python rule says no:", sum(NAME[f] in c and not p for c, p in zip(new, py)))
        ch = collections.Counter((r["y"], c[0], d[0]) for r, c, d in zip(R, o, new) if r["y"] != f and c[0] != d[0])
        print("   other formats' answers changed against the original:", dict(ch))
        t = subprocess.run(["go", "test", "./..."], cwd=ld + "/m", env=ENV, capture_output=True, text=True).stdout
        bad = [ln.strip() for ln in t.splitlines() if ln.lstrip().startswith("--- FAIL")]
        print("   upstream tests:", "all pass" if not bad else "%d failing lines: %s" % (len(bad), "; ".join(bad)[:600]))


if __name__ == "__main__":
    main()
