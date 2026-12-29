#!/usr/bin/env python3
"""FILETYPE-2: draw and judge files from public package registries. Downloads and PARSES only; nothing downloaded is ever run.

  python3 draw.py --train DIR --gov DIR --out DIR [--seed filetype2] [--packages 450]
Packages in hash order: the newest version, or for Go the version the public index lists at a sampled date. A package is skipped when its name, its owner (forge account or own domain) or its author's address already occurs in the
training sample; owners and addresses are kept as hashes only. At most one file per format and per group (owner, else package).
Label: the format's own parser (Python, Ruby, Go, TOML, JSON, JavaScript); other files carry their extension's name.
"""
import argparse
import ast
import collections
import hashlib
import http.client
import io
import json
import os
import re
import shutil
import subprocess
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings
import zipfile
from concurrent.futures import ThreadPoolExecutor

HEAD, CAP, ARCHIVE = 4096, 1 << 20, 4000000
KNOWN = {"py", "js", "rb", "go", "rs", "c", "h", "cpp", "java", "ts", "css", "json", "md", "sh", "html", "xml", "txt", "yml", "yaml", "toml", "sql",
         "csv", "ini", "cfg", "rst", "svg", "tsx", "jsx", "scss", "proto", "erb", "pl", "php"}
UNSEEN = {"lua", "kt", "swift", "scala", "ex", "exs", "jl", "r", "tex", "bat", "ps1", "dart", "cs", "vue", "coffee", "hs", "el", "vim", "graphql",
          "sol", "tf", "hcl", "nix", "haml", "slim", "less", "groovy", "zig", "cu", "pyx", "conf", "properties", "tmpl", "mk", "s", "asm"}
WORDS = ("parser date color server react vue logger math string file css test config router stream cache api util array tree image form table chart game "
         "auth email queue sort random cli plugin theme button editor video map money weather music text http").split()
MAXN = {"py": 200, "rb": 200, "go": 200, "toml": 200, "json": 150, "js": 150, "ts": 150, "md": 150, "txt": 100, "yml": 150, "rs": 150}
q = urllib.parse.quote


def get(u, accept=None):
    h = {"User-Agent": "research-script"}
    if accept:
        h["Accept"] = accept
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60) as r:
                b = r.read(80000000 if accept or "names" in u else ARCHIVE + 1)
                return b if accept or "names" in u or len(b) <= ARCHIVE else None
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404, 410, 451):
                return None
            time.sleep(2 * (k + 1))
        except (OSError, http.client.HTTPException, EOFError):
            time.sleep(1 + k)
    return None


def js(u, accept=None):
    return json.loads(get(u, accept) or "{}")


def bang(s):
    return re.sub("[A-Z]", lambda m: "!" + m[0].lower(), s)


def meta(src, n):
    """(archive URL, texts naming the project's home, author addresses)."""
    if src == "pypi":
        j = js("https://pypi.org/pypi/%s/json" % q(n))
        i = j.get("info") or {}
        f = [x for x in j.get("urls", []) if x["filename"].endswith(".tar.gz") and x["size"] < 3000000]
        return (f[-1]["url"] if f else None, [i.get("home_page") or ""] + list((i.get("project_urls") or {}).values()),
                [i.get("author_email") or "", i.get("maintainer_email") or "", i.get("author") or ""])
    if src == "npm":
        j = js("https://registry.npmjs.org/%s/latest" % q(n, safe="@"))
        d, r = j.get("dist") or {}, j.get("repository") or ""
        a = j.get("author")
        return (d.get("tarball") if d.get("unpackedSize", 0) < 8000000 else None, [r.get("url") or "" if isinstance(r, dict) else r, str(j.get("homepage") or "")],
                [a.get("email") or a.get("name") or "" if isinstance(a, dict) else str(a or "")])
    if src == "gem":
        j = js("https://rubygems.org/api/v1/gems/%s.json" % q(n))
        return j.get("gem_uri"), [j.get("source_code_uri") or "", j.get("homepage_uri") or ""], [j.get("authors") or ""]
    name, v = n.split(" ")
    if src == "crate":
        return "https://static.crates.io/crates/%s/%s-%s.crate" % (name, name, v), [], []
    return "https://proxy.golang.org/%s/@v/%s.zip" % (bang(name), bang(v)), [name], []


FORGES = ("github.com", "gitlab.com", "bitbucket.org", "codeberg.org", "gitee.com", "gitea.com", "git.sr.ht", "sr.ht", "notabug.org", "gopkg.in",
          "gitcode.com", "framagit.org", "salsa.debian.org", "gitlab.freedesktop.org", "gitlab.gnome.org", "launchpad.net", "sourceforge.net")
SHARED = ("pypi.org", "pypi.python.org", "npmjs.com", "rubygems.org", "crates.io", "docs.rs", "rubydoc.info", "readthedocs.io", "readthedocs.org", "rtfd.io",
          "python.org", "example.com", "google.com", "medium.com", "discord.gg", "discord.com", "twitter.com", "x.com", "t.me", "opencollective.com",
          "patreon.com", "ko-fi.com", "buymeacoffee.com", "paypal.me", "linkedin.com", "youtube.com", "codecov.io", "gist.github.com")


def owners(texts):
    """Who a project belongs to: host + first path segment on code forges, x.github.io as github.com/x, else the host alone. Forges first."""
    forge, own = [], []
    for t in texts:
        m = re.match(r"(?:git\+)?(?:[a-z+]+://)?(?:[^@/\s]+@)?([a-z0-9-]+(?:\.[a-z0-9-]+)+)(?::\d+)?[/:]*([^/\s?#]*)", (t or "").strip().lower())
        if not m:
            continue
        h, seg = m[1].removeprefix("www."), m[2].removesuffix(".git")
        pages = re.fullmatch(r"([\w-]+)\.(github|gitlab)\.io", h)
        if pages:
            forge.append("%s.com/%s" % (pages[2], pages[1]))
        elif h in FORGES:
            if seg and seg not in ("sponsors", "orgs", "projects", "p", "apps"):
                forge.append(h + "/" + seg)
        elif not any(h == s or h.endswith("." + s) for s in SHARED):
            own.append(h)
    return forge + own


def keys(src, n, texts, people):
    k = {src + ":" + n.split(" ")[0].lower()}
    if src == "npm" and n[0] == "@":
        k.add("npm:" + n.split("/")[0].lower())
    k |= {"owner:" + o for o in owners(texts)}
    k |= {"person:" + p.strip().lower() for p in people if len(p.strip()) > 3}
    return {hashlib.sha256(x.encode()).hexdigest()[:16] for x in k}


def files(b, src):
    if src == "gem":
        with tarfile.open(fileobj=io.BytesIO(b)) as t:
            b = t.extractfile("data.tar.gz").read()
    if b[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(b))
        return [(i.filename, i.file_size, lambda i=i: z.read(i)) for i in z.infolist()]
    t = tarfile.open(fileobj=io.BytesIO(b), mode="r:*")
    return [(m.name, m.size, lambda m=m: t.extractfile(m).read()) for m in t.getmembers() if m.isfile()]


def package(src, n, order, banned):
    """One package: (group, keys, {ext: (path, bytes)}) or a reason for leaving it out."""
    try:
        url, home, people = meta(src, n)
        b = get(url) if url else None
        if not b:
            return "no archive"
        fs = files(b, src)
        if src == "crate":
            home = [m for p, _, rd in fs if p.count("/") == 1 and p.endswith("/Cargo.toml")
                    for m in re.findall(r'(?m)^(?:repository|homepage)\s*=\s*"([^"]*)', rd().decode("utf8", "replace"))]
        k = keys(src, n, home, people)
        if k & banned:
            return "shares a name, owner or author with training"
        best = {}
        for p, size, rd in fs:
            base = os.path.basename(p)
            e = base.rpartition(".")[2].lower()
            if "." in base and e in KNOWN | UNSEEN and 100 <= size <= CAP and not re.search(r"node_modules/|vendor/|\.egg-info/|PKG-INFO", p):
                o = order(p)
                if e not in best or o < best[e][0]:
                    best[e] = (o, p, rd)
        own = owners(home)
        return "owner:" + own[0] if own else src + ":" + n.split(" ")[0], k, {e: (p, rd()) for e, (_, p, rd) in best.items()}
    except (OSError, ValueError, KeyError, EOFError, RuntimeError, tarfile.TarError, zipfile.BadZipFile) as x:
        return "unreadable: " + type(x).__name__


def toml(b):
    import tomllib
    try:
        return bool(tomllib.loads(b.decode()))
    except (ValueError, RecursionError):
        return False


def judge(ext, path):
    """The label, or None to drop the file. Parsers only."""
    with open(path, "rb") as f:
        b = f.read()
    run = lambda *c: subprocess.run(list(c), capture_output=True, timeout=30).returncode == 0  # noqa: E731
    try:
        if ext == "py":
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                ast.parse(b)
            return ext
        if ext == "json":
            json.loads(b)
            return ext
        if ext == "toml":
            return ext if toml(b) else None
        if ext == "rb":
            return ext if run("ruby", "--disable=gems", "-c", path) else None
        if ext == "go":
            return ext if run("gofmt", "-e", "-l", path) else None
        if ext == "js":
            ok = False
            for s in (".cjs", ".mjs"):
                shutil.copy(path, path + s)
                ok = ok or run("node", "--check", path + s)
                os.unlink(path + s)
            return ext if ok else None
    except (ValueError, SyntaxError, RecursionError, MemoryError, subprocess.TimeoutExpired):
        return None
    if ext in ("txt", "csv", "cfg", "ini", "conf", "properties") and toml(b):
        return None                                     # TOML by the judge's own definition under another name
    return {"yaml": "yml", "tsx": "ts"}.get(ext, ext)


def names(key):
    simple = "application/vnd.pypi.simple.v1+json"
    out = {"pypi": [x["name"] for x in js("https://pypi.org/simple/", simple)["projects"]],
           "gem": [x for x in get("https://index.rubygems.org/names").decode().split("\n") if x and x != "---"]}
    with ThreadPoolExecutor(4) as ex:
        got = ex.map(lambda w: json.loads(get("https://registry.npmjs.org/-/v1/search?text=%s&size=250&from=250" % w) or b'{"objects":[]}'), WORDS)
        out["npm"] = sorted({o["package"]["name"] for j in got for o in j["objects"]})
    mods = {}
    for y in range(2020, 2026):
        for m in (2, 5, 8, 11):
            for ln in (get("https://index.golang.org/index?since=%d-%02d-17T00:00:00Z&limit=300" % (y, m)) or b"").decode().split("\n"):
                if ln:
                    j = json.loads(ln)
                    mods["/".join(j["Path"].split("/")[:2])] = j["Path"] + " " + j["Version"]
    out["go"] = sorted(mods.values())
    c = set()
    for k in range(20):
        h = int(key("crates%d" % k), 16)
        j = js("https://crates.io/api/v1/crates?letter=%s&page=%d&per_page=50&sort=alphabetical" % ("abcdefghijklmnopqrstuvwxyz"[h % 26], 1 + h // 26 % 40))
        c |= {x["id"] + " " + x["max_version"] for x in j.get("crates", [])}
        time.sleep(1)
    out["crate"] = sorted(c)
    return {k: sorted(v, key=lambda n: key(k + n)) for k, v in out.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--train", "--gov", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--seed", default="filetype2")
    ap.add_argument("--packages", type=int, default=450)
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.out, "rows.json")):
        raise SystemExit("already drawn: one draw only")
    for k in ("files", "aside"):
        os.makedirs(os.path.join(a.out, k), exist_ok=True)
    key = lambda s: hashlib.sha256((a.seed + ":" + s).encode()).hexdigest()  # noqa: E731
    pk = sorted({(p["src"], p["pkg"]) for p in json.load(open(os.path.join(a.train, "packages.json")))})
    kf = os.path.join(a.train, "keys.json")
    if not os.path.exists(kf):                          # who made the training packages; once
        with ThreadPoolExecutor(24) as ex:
            got = list(ex.map(lambda p: keys(p[0], p[1], *meta(*p)[1:]), pk))
        json.dump(sorted(set().union(*got)), open(kf, "w"))
    banned, lost, seen, n, rows = set(json.load(open(kf))), collections.Counter(), set(), collections.Counter(), []
    heads = set()
    for r in json.load(open(os.path.join(a.train, "rows.json"))):
        with open(os.path.join(a.train, "files", "%s.bin" % r["id"]), "rb") as f:
            heads.add(f.read(HEAD))
    todo = [(s, p) for s, v in names(key).items() for p in v[:a.packages]]
    with ThreadPoolExecutor(24) as ex:
        got = list(ex.map(lambda t: package(t[0], t[1], lambda p: key(t[1] + p), banned), todo))
    for (src, p), g in sorted(zip(todo, got), key=lambda t: key("take" + t[0][0] + t[0][1])):
        if isinstance(g, str):
            lost["package: " + g] += 1
            continue
        for ext, (path, b) in sorted(g[2].items()):
            y0 = {"yaml": "yml", "tsx": "ts"}.get(ext, ext)
            if (g[0], y0) in seen or n[y0] >= MAXN.get(y0, 100):
                continue
            i = key(src + p + path)[:16]
            dst = os.path.join(a.out, "files", i + ".bin")
            with open(dst, "wb") as f:
                f.write(b)
            y = judge(ext, dst)
            if y is None or b[:HEAD] in heads:
                lost["%s: %s" % (ext, "judge says no" if y is None else "same head")] += 1
                if y is None and ext in ("txt", "csv", "cfg", "ini", "conf", "properties"):
                    os.replace(dst, os.path.join(a.out, "aside", i + ".bin"))       # TOML under another name: scored apart
                else:
                    os.unlink(dst)
                continue
            heads.add(b[:HEAD])
            seen.add((g[0], y))
            n[y] += 1
            rows.append({"id": i, "y": y, "site": g[0], "src": src, "name": os.path.basename(path) if y == "toml" else "", "unseen": ext in UNSEEN})
    c = collections.Counter()
    for r in json.load(open(os.path.join(a.gov, "rows.json"))):         # FILETYPE-1 test files, never used by a rule of this run
        if r["y"] in ("txt", "html", "xml", "csv", "ps") and c[r["y"]] < 60:
            if judge(r["y"], os.path.join(a.gov, "files", "%s.bin" % r["id"])) is None:
                lost["gov %s: judge says no" % r["y"]] += 1
                shutil.copy(os.path.join(a.gov, "files", "%s.bin" % r["id"]), os.path.join(a.out, "aside", "g%s.bin" % r["id"]))
                continue
            c[r["y"]] += 1
            shutil.copy(os.path.join(a.gov, "files", "%s.bin" % r["id"]), os.path.join(a.out, "files", "g%s.bin" % r["id"]))
            rows.append({"id": "g%s" % r["id"], "y": r["y"], "site": "gov:" + r["site"], "src": "gov", "name": "", "unseen": False})
    json.dump(rows, open(os.path.join(a.out, "rows.json"), "w"))
    json.dump(lost, open(os.path.join(a.out, "dropped.json"), "w"), indent=1, sort_keys=True)
    print(len(rows), "files", dict(collections.Counter(r["y"] for r in rows)))
    print("packages asked", dict(collections.Counter(s for s, _ in todo)))
    print("dropped", dict(lost))


if __name__ == "__main__":
    main()
