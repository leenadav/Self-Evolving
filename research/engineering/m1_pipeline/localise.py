"""Stage 3, localise and name: contrast each bad cluster with its nearest differently-projected input, delta-debug the differing bytes down to the
essential ones, then rank source windows by how those bytes' values (and their neighbours) appear. Target-free; no coverage tool is assumed.
An optional LLM may name the gap; it is off by default and refuses to run until a pilot is approved (see llm_name)."""
import os, re, tempfile
from extract import run_executor, iface_timeout


def hamming(a, b, n=64):
    m = min(len(a), len(b), n)
    return sum(1 for i in range(m) if a[i] != b[i]) + abs(min(len(a), n) - min(len(b), n))


def nearest_contrast(rep, data, proj, bad_value):
    best, bd = None, 10 ** 9
    for iid, d in data.items():
        if proj[iid] == bad_value or proj[iid].startswith("!"):
            continue
        h = hamming(data[rep], d)
        if h < bd or (h == bd and best is not None and iid < best):
            best, bd = iid, h
    return best


def ddmin(positions, test, max_calls=200):
    """Smallest subset of positions for which test() is true (ddmin; 1-minimal when the budget allows)."""
    calls = [0]

    def t(s):
        calls[0] += 1
        return test(s)

    n = 2
    cur = list(positions)
    while len(cur) >= 2 and calls[0] < max_calls:
        chunk = max(1, len(cur) // n)
        subsets = [cur[i:i + chunk] for i in range(0, len(cur), chunk)]
        done = False
        for s in subsets:
            if calls[0] >= max_calls:
                break
            if t(s):
                cur, n, done = s, 2, True
                break
        if not done:
            for s in subsets:
                comp = [p for p in cur if p not in s]
                if calls[0] >= max_calls:
                    break
                if comp and t(comp):
                    cur, n, done = comp, max(n - 1, 2), True
                    break
        if not done:
            if n >= len(cur):
                break
            n = min(len(cur), n * 2)
    return cur, calls[0]


def essential_bytes(iface, rep_bytes, good_bytes, bad_value, workdir):
    m = min(len(rep_bytes), len(good_bytes), 64)
    diff = [i for i in range(m) if rep_bytes[i] != good_bytes[i]]
    if not diff:
        return [], 0
    path = os.path.join(workdir, "probe.bin")

    def test(sub):
        b = bytearray(rep_bytes)
        for i in sub:
            b[i] = good_bytes[i]
        with open(path, "wb") as f:
            f.write(bytes(b))
        v, _ = run_executor(iface["executor"], path, timeout=iface_timeout(iface))
        return v != bad_value

    if not test(diff):
        return [], 1
    ess, calls = ddmin(diff, test)
    return sorted(ess), calls + 1


def score_windows(inv, wants, near, has, win=7):
    """wants: values the accepted neighbour has at the essential positions; near: values adjacent to the bad values; has: the bad values."""
    out = []
    for rel, rows in inv.items():
        by_line = {n: (vals, text) for n, vals, text in rows}
        if not by_line:
            continue
        lines = sorted(by_line)
        for start in lines:
            vals = set()
            texts = []
            for ln in range(start, start + win):
                if ln in by_line:
                    vals.update(by_line[ln][0])
                    texts.append(by_line[ln][1])
            sc = 2.0 * len(vals & wants) + 1.0 * len(vals & near) + 0.5 * len(vals & has)
            if sc <= 0:
                continue
            if not (vals & wants):
                sc *= 0.5
            role = "other"
            blob = " ".join(texts)
            if vals & has:
                role = "rejecting_predicate"
            elif vals & near:
                role = "missing_branch"
            if re.search(r"\b(case|switch|match|elif|if)\b", blob):
                role = role if role != "other" else "dispatch"
            out.append((sc, rel, start, min(start + win - 1, lines[-1]), role))
    out.sort(key=lambda r: (-r[0], r[1], r[2]))
    picked = []
    for r in out:
        if all(not (r[1] == p[1] and abs(r[2] - p[2]) < win) for p in picked):
            picked.append(r)
        if len(picked) == 3:
            break
    return picked


def localise_cluster(iface, cl, data, proj, inv, workdir):
    ids = cl["ids"]
    rep = ids[0]
    bad_value = proj[rep]
    good = nearest_contrast(rep, data, proj, bad_value)
    info = {"rep": rep, "contrast": good, "essential": [], "calls": 0}
    wants, has, near = set(), set(), set()
    if good is not None:
        ess, calls = essential_bytes(iface, data[rep], data[good], bad_value, workdir)
        info["essential"], info["calls"] = ess, calls
        for p in ess:
            wants.add(data[good][p])
            has.add(data[rep][p])
            for d in (-2, -1, 1, 2):
                near.add(data[rep][p] + d)
    if not ess_ok(info):
        f = cl.get("feature")
        if f and f[0] == "b":
            has.add(f[2])
            for d in (-2, -1, 1, 2):
                near.add(f[2] + d)
    sites = score_windows(inv, wants, near - has, has)
    return info, sites, (wants, has)


def ess_ok(info):
    return bool(info["essential"])


def llm_name(gap, enabled=False, prompt_bundle=None):
    """Naming hook. No spend before Lee's pilot card: with enabled=True this refuses until a prompt bundle and a provider are wired in."""
    if not enabled:
        return None
    raise NotImplementedError("LLM naming is not wired: no spend is authorised before the pilot card is answered")
