"""Replay observer: runs a built detector over a staged input set and returns one projection and one verdict class per input.

The projection is what M1 sees (its executor prints it, with no newline): `identified <family>` (family = the detector's protocol name
normalised by families.norm, version suffix cut), `identified <a>+<b>` when the two directions name different families, and for every
other engine status `!<status>` (`!unknown`, `!malformed`, `!incomplete`, ...), which M1 reads as an abstention-like value, so a gap
shows as an abstention cluster even with no labels (arm R-none). A case the binary refuses gives `!unsupported <reason>` (e.g.
`!unsupported datagram candidate tplink-smarthome`), an input that does not parse `!input`, and a flow with no record `!no_record`.

Verdict classes (the observer's view, with the SUPPLIED expected family):
  correct      identified as the expected family
  collision    identified as another family (or identified while the family has no detector family)
  conflicting  the two directions name different families
  identified   identified, no expectation for this input
  unknown      engine status unknown
  rejected     malformed or invalidated
  abstained    incomplete, detecting, budget_exhausted, no_handshake, no_record, !unsupported, !input

    python3 -B observe.py exec BIN INPUT          one input, prints the projection (M1's executor)
"""
import json
import os
import subprocess
import sys
import tempfile
import time

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from adapter.protocol import families as F  # noqa: E402
from adapter.protocol import frames as FR  # noqa: E402

CLASSES = ("correct", "collision", "conflicting", "identified", "unknown", "rejected", "abstained")
CHUNK = 400


def content_for(binary):
    """The content pack beside a built artifact (build.py copies the tree's migration/fixtures/content.json there)."""
    return os.path.join(os.path.dirname(os.path.abspath(binary)), "content.json")


def project(result):
    if not isinstance(result, dict) or result.get("error"):
        return "!error"
    if result.get("unsupported"):
        why = str(result["unsupported"]).split("Go backend:", 1)[-1].strip()
        return ("!unsupported " + " ".join(why.split())[:80]).strip()
    recs = result.get("records") or []
    if not recs:
        return "!no_record"
    parts = []
    for r in recs:
        st = r.get("engine_status") or "none"
        c, s = F.norm(r.get("client_protocol")), F.norm(r.get("server_protocol"))
        if st != "identified":
            parts.append("!" + st)
        elif c and s and c != s:
            parts.append("%s %s+%s" % (st, c, s))
        elif c or s:
            parts.append("%s %s" % (st, c or s))
        else:
            parts.append("!identified")  # identified with no application protocol (an encryption-only answer)
    return "; ".join(parts)


def project_engine(result):
    """Dev-only opt-in projection (--dev-projection engine): the engine's own final observation (status + application_protocol, the
    field the v2 gate's label_of reads), not the serve record's client_protocol. A label with no catalog entry is kept here, where the
    serve projection drops it to "!identified". Same "<status>[ <protocol>]" shape as project(); errors and unsupported as project()."""
    if not isinstance(result, dict) or result.get("error") or result.get("unsupported"):
        return project(result)
    # the gate's label_of fallback exactly (final, else the top-level observation); a session-format replay result (the dev check's
    # cases) carries neither, and then the last event observation is read: a stated difference from the gate (PR #504)
    o = result.get("final") or result.get("observation")
    if not isinstance(o, dict):
        obs = [e.get("observation") for pk in (result.get("packets") or []) for e in (pk.get("events") or []) if e.get("observation")]
        o = obs[-1] if obs else None
    if not o:
        return "!no_observation"
    st = o.get("status") or "none"
    if st != "identified":
        return "!" + st
    ap = F.norm(o.get("application_protocol"))
    return "%s %s" % (st, ap) if ap else "!identified"


def directions(result):
    """Per-direction answer of the first flow record: {"client": {"status", "protocol", "family"}, "server": {...}}, plus the record's
    reasons (the engine's own words). Empty dict when there is no record."""
    recs = (result or {}).get("records") or [] if isinstance(result, dict) else []
    if not recs:
        return {}
    r = recs[0]
    out = {"engine_status": r.get("engine_status"), "reasons": r.get("reasons") or []}
    for side in ("client", "server"):
        raw = r.get(side + "_protocol")
        out[side] = {"protocol": raw, "family": F.norm(raw)}
    return out


def classify(projection, expected=None, labelled=False):
    head = projection.split(";", 1)[0].strip()
    st, _, fam = head.partition(" ")
    st = st.lstrip("!")
    if "+" in fam:
        return "conflicting"
    if st == "identified" and fam and not head.startswith("!"):
        if not labelled:
            return "identified"
        return "correct" if expected and fam == expected else "collision"
    if st == "unknown":
        return "unknown"
    if st in ("malformed", "invalidated"):
        return "rejected"
    return "abstained"


def run_cases(binary, cases, timeout=300, chunk_caps=None, chunk_walls=None):
    """Replay session cases with one detector binary; returns {case id: raw result}.
    HANG-3 (dev-only opt-in, both default None = unchanged): chunk_caps[i] replaces `timeout` for the i-th replay call (a chunk of up
    to CHUNK cases; a missing entry keeps `timeout`); chunk_walls, a list, receives each completed call's wall seconds in order."""
    out = {}
    with tempfile.TemporaryDirectory(prefix="evo_obs_") as tmp:
        with open(content_for(binary), "rb") as f:
            pack = f.read()
        with open(os.path.join(tmp, "content.json"), "wb") as f:
            f.write(pack)
        for i in range(0, len(cases), CHUNK):
            doc = {"schema": 1, "canonicalization": {}, "reference": {}, "cases": cases[i:i + CHUNK]}
            cp, rp = os.path.join(tmp, "cases.json"), os.path.join(tmp, "results.json")
            with open(cp, "w") as f:
                json.dump(doc, f)
            t = timeout if chunk_caps is None or i // CHUNK >= len(chunk_caps) else chunk_caps[i // CHUNK]
            t0 = time.monotonic()
            r = subprocess.run([binary, "replay", "--cases", cp, "--out", rp], stdin=subprocess.DEVNULL, capture_output=True, timeout=t)
            if chunk_walls is not None:
                chunk_walls.append(round(time.monotonic() - t0, 4))
            if r.returncode != 0:
                for c in cases[i:i + CHUNK]:
                    out[c["id"]] = {"error": "replay exit %d" % r.returncode}
                continue
            with open(rp) as f:
                out.update(json.load(f)["results"])
    return out


def project_bytes(binary, items, timeout=300, raw=None, chunk_caps=None, chunk_walls=None, mode="serve"):
    """items: [(id, evo-input bytes)] -> {id: projection}. If raw is a dict, it also receives {id: replay result}. mode "engine"
    (dev-only opt-in) projects with project_engine; the default "serve" is unchanged."""
    pf = {"serve": project, "engine": project_engine}[mode]
    cases, proj = [], {}
    for iid, data in items:
        c = FR.to_session_case(iid, data)
        if c is None:
            proj[iid] = "!input"
        else:
            cases.append(c)
    kw = {}
    if chunk_caps is not None:
        kw["chunk_caps"] = chunk_caps
    if chunk_walls is not None:
        kw["chunk_walls"] = chunk_walls
    for iid, res in run_cases(binary, cases, timeout, **kw).items():
        proj[iid] = pf(res)
        if raw is not None:
            raw[iid] = res
    return proj


def observe(binary, workdir, meta=None):
    """Projection and verdict class for every staged input, plus a per-family summary."""
    from adapter.protocol import corpus as CO
    meta = meta if meta is not None else CO.load_meta(workdir)
    items = []
    for m in meta:
        with open(os.path.join(workdir, "inputs", m["input_id"] + ".bin"), "rb") as f:
            items.append((m["input_id"], f.read()))
    proj = project_bytes(binary, items)
    rows, summary = [], {}
    for m in meta:
        p = proj.get(m["input_id"], "!error")
        cls = classify(p, m.get("expected"), m.get("labelled"))
        rows.append({"input_id": m["input_id"], "projection": p, "class": cls, "families": m["families"], "expected": m.get("expected")})
        for fam in m["families"]:
            s = summary.setdefault(fam, dict((c, 0) for c in CLASSES))
            s[cls] += 1
    return {"inputs": rows, "per_family": summary}


def main(argv):
    if len(argv) == 3 and argv[0] == "exec":
        with open(argv[2], "rb") as f:
            data = f.read()
        side = argv[2] + ".options.json"   # corpus.OPTIONS_SUFFIX: the input's session options (OBS-1 step B), if it has any
        if os.path.exists(side):
            with open(side) as f:
                FR.REPLAY_OPTIONS["x"] = json.load(f)
        p = project_bytes(argv[1], [("x", data)], timeout=60)["x"]
        sys.stdout.write(p)  # no newline: the projection equals its label text byte for byte
        return 0
    sys.stderr.write(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
