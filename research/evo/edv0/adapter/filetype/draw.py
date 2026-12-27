#!/usr/bin/env python3
"""Draw and judge the FILETYPE-1 test files from GovDocs1 (public, free). Run once, after the RULE is reviewed.

  python3 draw.py --dump dump.sql --dev pick.json --dev-files DIR --out DIR      (needs network, xmllint-free: lxml, LibreOffice)
dump.sql is the corpus's own metadata (docid -> source URL). pick.json lists the development draw: its ids are never reused, and a
format's test files come from sites that gave no development file OF THAT FORMAT; doc, ppt and xml take sites with no development
file of ANY format first (flagged strict). Where a negative format has no such site left,
unused files of used sites are taken and flagged same_site. The label is the judge's verdict; a file whose extension and verdict
disagree is dropped and counted. A head equal to a development head or an earlier test head is dropped and counted.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import time
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

BASE = "https://digitalcorpora.s3.amazonaws.com/corpora/files/govdocs1/zipfiles/"
WANT = {"doc": 150, "ppt": 150, "xml": 150, "xls": 100, "html": 120, "kml": 40, "kmz": 20, "docx": 40, "pptx": 40, "wp": 40, "txt": 40,
        "csv": 40, "pdf": 40, "ps": 40, "gif": 40, "jpg": 40, "rtf": 40, "gz": 40, "swf": 40}
PER_SITE, CAP, HEAD = 3, 1 << 20, 4096
LO = (("writer_MS_Word_9", "doc"), ("calc_MS_Excel_9", "xls"), ("impress_MS_PowerPoint_97", "ppt"), ("writer_MS_Word_2007", "docx"),
      ("MS PowerPoint 2007", "pptx"), ("calc_dBase", "dbf"), ("writer_WordPerfect", "wp"))
UNO = r'''
import json,sys,time,subprocess,uno
from com.sun.star.beans import PropertyValue
paths,prof=json.load(open(sys.argv[1])),sys.argv[2]
subprocess.Popen(["soffice","--headless","--norestore","-env:UserInstallation=file://"+prof,"--accept=socket,host=127.0.0.1,port=2099;urp;"],stdout=-3,stderr=-3)
x=uno.getComponentContext(); r=x.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver",x)
for _ in range(60):
    try: c=r.resolve("uno:socket,host=127.0.0.1,port=2099;urp;StarOffice.ComponentContext"); break
    except Exception: time.sleep(.5)
t=c.ServiceManager.createInstanceWithContext("com.sun.star.document.TypeDetection",c); out={}
for p in paths:
    d=PropertyValue(); d.Name="URL"; d.Value="file://"+p
    try: out[p]=t.queryTypeByDescriptor((d,),True)[0]
    except Exception as e: out[p]="ERR "+type(e).__name__
print(json.dumps(out))
c.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop",c).terminate()
'''


def rng(u, a, b=None, tail=None):
    err = None
    for k in range(5):
        try:
            q = urllib.request.Request(u, headers={"Range": "bytes=-%d" % tail if tail else "bytes=%d-%d" % (a, b)})
            with urllib.request.urlopen(q, timeout=60) as r:
                return r.read(), r.headers["Content-Range"]
        except OSError as e:
            err = e
            time.sleep(1 + k)
    raise err


def directory(z):
    u = "%s%03d.zip" % (BASE, z)
    d, cr = rng(u, 0, tail=200000)
    base = int(cr.split("/")[1]) - len(d)
    e = d.rfind(b"PK\5\6")
    size, off = struct.unpack("<II", d[e + 12:e + 20])
    c = d[off - base:off - base + size] if off >= base else rng(u, off, off + size - 1)[0]
    out, p = [], 0
    while c[p:p + 4] == b"PK\1\2":
        m = struct.unpack("<HHHHHHIIIHHHHHII", c[p + 4:p + 46])
        name = c[p + 46:p + 46 + m[9]].decode("latin1")
        if not name.endswith("/"):
            out.append((name, m[3], m[7], m[8], m[15], z))
        p += 46 + m[9] + m[10] + m[11]
    return out


def fetch(f, path):
    d, _ = rng("%s%03d.zip" % (BASE, f[5]), f[4], f[4] + 330 + len(f[0]) + f[2])
    nl, xl = struct.unpack("<HH", d[26:30])
    raw = d[30 + nl + xl:30 + nl + xl + f[2]]
    raw = zlib.decompress(raw, -15) if f[1] == 8 else raw
    if len(raw) != f[3]:
        raise SystemExit("short file %s" % f[0])
    with open(path, "wb") as h:
        h.write(raw)


def site(u):
    h = (urlparse(u).hostname or "").lower().split(".")
    return ".".join(h[-(3 if len(h) >= 3 and h[-1] == "us" else 2):])


def root(b):
    from lxml import etree
    try:
        return etree.QName(etree.fromstring(b, etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True))).localname.lower()
    except (etree.XMLSyntaxError, ValueError):
        return None


def root_in(head):
    """Does the root element start inside these bytes?"""
    from lxml import etree
    p = etree.XMLPullParser(events=("start",), resolve_entities=False, no_network=True)
    try:
        p.feed(head)
    except etree.XMLSyntaxError:
        pass
    return next(iter(p.read_events()), None) is not None


def verdict(ext, path, lo):
    """The judge's format, or None. Any well-formed XML: by its root element; kmz: sound zip with a well-formed KML member; Office and
    WordPerfect: LibreOffice's type detection; the other negatives: their extension, unless LibreOffice calls them an Office format."""
    v = next((n for k, n in LO if lo.startswith(k)), None)
    with open(path, "rb") as f:
        r = root(f.read())
    if r or ext in ("xml", "kml"):              # well-formed XML is judged by its root whatever the extension says
        return r if r in ("kml", "html") else ("xml" if r else None)
    if ext == "kmz":
        try:
            with zipfile.ZipFile(path) as z:
                if z.testzip() is None and any(root(z.read(n)) == "kml" for n in z.namelist() if n.lower().endswith(".kml")):
                    return "kmz"
        except (zipfile.BadZipFile, OSError, zlib.error, RuntimeError):
            pass
        return None
    if ext in ("doc", "xls", "ppt", "docx", "pptx", "wp"):
        return v
    return ext if v is None else None


def choose(by, dsite):
    """by: format -> [(order key, id, zip entry, site)]; dsite: format -> sites of its development files."""
    anysite, pick = set().union(*dsite.values()), []

    def tier(e, s):
        """0: a site with no development file at all; 1: none of this format; 2: a site that gave this format."""
        return 2 if s in dsite.get(e, ()) else int(s in anysite)
    for e in sorted(WANT):
        n, c = 0, collections.Counter()
        # positives: tier 0 first, then 1, never 2. negatives: 0 and 1 alike, then 2
        for tiers in ((0,), (1,)) if e in ("doc", "ppt", "xml") else ((0, 1), (2,)):
            for _, i, f, s in sorted(by[e]):
                if n < WANT[e] and c[s] < PER_SITE and tier(e, s) in tiers:
                    c[s] += 1
                    n += 1
                    pick.append({"id": i, "ext": e, "f": f, "site": s, "same_site": tier(e, s) == 2, "strict": tier(e, s) == 0})
    return pick


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--dump", "--dev", "--dev-files", "--out"):
        ap.add_argument(k, required=True)
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.out, "rows.json")):
        raise SystemExit("already drawn: one draw only")
    os.makedirs(os.path.join(a.out, "files"), exist_ok=True)
    dev = json.load(open(a.dev))
    used, dsite = {r["id"] for r in dev}, collections.defaultdict(set)
    for r in dev:
        dsite[r["ext"]].add(r["site"])
    heads = {hashlib.sha256(open(os.path.join(a.dev_files, "%d.bin" % i), "rb").read(HEAD)).digest() for i in used}
    with open(a.dump, "rb") as f:
        urls = {int(m[1]): m[2].decode("latin1") for m in re.finditer(rb"\((\d+),'((?:[^'\\]|\\.)*)','", f.read())}
    with ThreadPoolExecutor(40) as ex:
        files = [x for part in ex.map(directory, range(1000)) for x in part]
    by = collections.defaultdict(list)
    for f in files:
        s, _, e = os.path.basename(f[0]).partition(".")
        e = {"wpd": "wp"}.get(e.lower(), e.lower())
        if e in WANT and s.isdigit() and int(s) in urls and int(s) not in used and 0 < f[3] <= CAP:
            by[e].append((hashlib.sha256(("filetype1:%d" % int(s)).encode()).hexdigest(), int(s), f, site(urls[int(s)])))
    pick = choose(by, dsite)
    path = lambda r: os.path.abspath(os.path.join(a.out, "files", "%d.bin" % r["id"]))  # noqa: E731
    with ThreadPoolExecutor(32) as ex:
        list(ex.map(lambda r: fetch(r["f"], path(r)), pick))
    lst = os.path.join(a.out, "paths.json")
    json.dump([path(r) for r in pick], open(lst, "w"))
    lo = json.loads(subprocess.run(["/usr/bin/python3", "-c", UNO, lst, os.path.abspath(os.path.join(a.out, "lo"))], check=True,
                                   capture_output=True, text=True, timeout=300).stdout)
    rows, lost, late = [], collections.Counter(), 0
    for r in pick:
        with open(path(r), "rb") as f:
            head = f.read(HEAD)
        h = hashlib.sha256(head).digest()
        v = verdict(r["ext"], path(r), lo[path(r)])
        if v != r["ext"]:
            lost["%s judged %s" % (r["ext"], v)] += 1
        elif h in heads:
            lost["%s same head" % r["ext"]] += 1
        else:
            heads.add(h)
            rows.append({"id": r["id"], "y": v, "site": r["site"], "same_site": r["same_site"], "strict": r["strict"]})
            late += v == "xml" and not root_in(head)
    json.dump(rows, open(os.path.join(a.out, "rows.json"), "w"))
    json.dump(lost, open(os.path.join(a.out, "dropped.json"), "w"), indent=1, sort_keys=True)
    for y in sorted(WANT):
        g = [r for r in rows if r["y"] == y]
        print(y, "files", len(g), "sites", len({r["site"] for r in g}), "from a used site", sum(r["same_site"] for r in g))
        print("   from a site with no development file of any format", sum(r["strict"] for r in g))
    print("xml files whose root starts after the head:", late)
    print("dropped", dict(lost))


if __name__ == "__main__":
    sys.exit(main())
