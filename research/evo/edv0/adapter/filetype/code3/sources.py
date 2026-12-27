"""FILETYPE-3: more registries, for file formats the first five rarely hold. Same rules as code/draw.py: download and parse, never run."""
import gzip
import hashlib
import http.client
import importlib.util
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


base = load("code_draw", os.path.join(os.path.dirname(HERE), "code", "draw.py"))

# formats outside the training sample of FILETYPE-2; about half are kept out of training here too, chosen by the hash of the format's family.
# A family whose main format is already in training (Perl, C++, JavaScript, shell) is not held out.
FOREIGN = sorted(base.UNSEEN | {"pm", "t", "erl", "hrl", "dart", "m", "mm", "cabal", "plist", "gradle", "adoc", "org", "cmake", "eex", "heex", "pod", "xs", "hpp", "cc",
                                "mjs", "styl", "pug", "hbs", "ejs", "svelte", "elm", "ml", "mli", "clj", "f90", "v", "vhd", "awk", "fish", "zsh", "ron", "po", "strings"})
KIN = {"pm": None, "t": None, "pod": None, "xs": None, "cc": None, "hpp": None, "cu": None, "mjs": None, "zsh": None, "exs": "ex", "eex": "ex", "heex": "ex", "hrl": "erl",
       "mm": "m", "mli": "ml", "cabal": "hs", "asm": "s"}
HELD_OUT = {e for e in FOREIGN if KIN.get(e, e) and hashlib.sha256(("heldout:" + KIN.get(e, e)).encode()).digest()[0] % 2}
# held-out formats with a close relative in training (Terraform, XML, CSS, HTML/JavaScript, INI, shell, embedded Ruby)
RELATED = {"hcl", "plist", "less", "vue", "ejs", "eex", "heex", "conf", "properties", "bat", "ps1", "fish", "mk"}
RARE = {"java", "c", "h", "cpp", "php", "pl", "sql", "scss", "ini", "jsx"}       # in FILETYPE-2's training sample, but few
NATIVE = ("react-native ios android swift kotlin capacitor cordova coffeescript lua terraform shader vim emacs svelte pug handlebars less stylus elm postgres").split()
EXTRA = ("hackage", "cpan", "pub", "native")


def get(u, cap=base.ARCHIVE, **h):
    for k in range(4):
        try:
            q = urllib.request.Request(u, headers=dict({"User-Agent": "research-script", "Accept-Encoding": "gzip"}, **h))
            with urllib.request.urlopen(q, timeout=60) as r:
                b = r.read(cap + 1)
                if len(b) > cap:
                    return None
                return gzip.decompress(b) if r.headers.get("Content-Encoding") == "gzip" and not u.endswith("gz") else b
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404, 410, 451):
                return None
            time.sleep(2 * (k + 1))
        except (OSError, http.client.HTTPException, EOFError):
            time.sleep(1 + k)
    return None


def js(u):
    b = get(u, 80000000, Accept="application/json") or b"{}"
    return json.loads(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)       # a package whose name ends in "gz" is left packed by get


def names(key, want=EXTRA):
    out = {}
    if "hackage" in want:
        out["hackage"] = [x["packageName"] for x in js("https://hackage.haskell.org/packages/.json")]
    if "cpan" in want:
        t = gzip.decompress(get("https://www.cpan.org/modules/02packages.details.txt.gz", 80000000)).decode("latin1").split("\n\n", 1)[1]
        by = {}
        for ln in t.split("\n"):
            p = ln.split()
            if len(p) == 3 and p[2].endswith(".tar.gz"):
                by.setdefault(p[2].split("/")[2], []).append(p[2])      # one distribution per author
        out["cpan"] = [min(set(v), key=lambda n: key("cpan" + n)) for _, v in sorted(by.items())]
    if "pub" in want:
        out["pub"] = js("https://pub.dev/api/package-names").get("packages", [])
    if "native" in want:
        out["native"] = sorted({o["package"]["name"] for w in NATIVE for o in js("https://registry.npmjs.org/-/v1/search?text=%s&size=250" % w).get("objects", [])})
    return {k: sorted(v, key=lambda n: key(k + n)) for k, v in out.items()}


def meta(src, n):
    q = urllib.parse.quote
    if src == "native":
        return base_meta("npm", n)
    if src == "hackage":
        v = (js("https://hackage.haskell.org/package/%s/preferred" % q(n)).get("normal-version") or [None])[0]
        return v and "https://hackage.haskell.org/package/%s-%s/%s-%s.tar.gz" % (n, v, n, v), [], []
    if src == "cpan":
        return "https://www.cpan.org/authors/id/" + n, [], ["cpan:" + n.split("/")[2]]
    if src == "pub":
        p = (js("https://pub.dev/api/packages/" + q(n)).get("latest") or {})
        s = p.get("pubspec") or {}
        return p.get("archive_url"), [str(s.get("repository") or ""), str(s.get("homepage") or "")], []
    return base_meta(src, n)


def package(src, n, order, banned):
    """As base.package, reading the project's home out of the .cabal file for Hackage."""
    r = base_package(src, n, order, banned)
    if src == "hackage" and not isinstance(r, str):
        c = r[2].get("cabal")
        home = re.findall(r"(?im)^\s*(?:homepage|location|bug-reports)\s*:\s*(\S+)", c[1].decode("utf8", "replace")) if c else []
        k = r[1] | base.keys(src, n, home, [])
        if k & banned:
            return "shares a name, owner or author with training"
        o = base.owners(home)
        return ("owner:" + o[0] if o else r[0]), k, r[2]
    if src == "cpan" and not isinstance(r, str):
        return "cpan:" + n.split("/")[2], r[1], r[2]
    return r


base_meta, base_package = base.meta, base.package
base.meta = meta
base.UNSEEN |= set(FOREIGN)
