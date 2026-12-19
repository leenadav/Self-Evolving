#!/usr/bin/env python3
"""FRAME-1 envcheck (dev-only, run by hand; needs the pinned Go and a protocol-detector export): the TCP "payload" frame in the
engine, against compile.matches, on the cases the KH and the CF asked for.

  python3 frame_check.py --tree TREE --work NEW_DIR [--plant anchor|offbyone|noend|retire]

Compiles a fixed set of payload profiles (opaque labels, catalog off) into a copy of TREE, then
1. ENGINE (a generated Go test in package engine, engine.Inspector fed and ended directly): trusted end (the tracker's FIN
   reason, the library's EndEOF, a replay stream case's "fin") vs retirement, abort and unknown reasons; exactly PAYLOAD_MAX and PAYLOAD_MAX + 1 bytes; a config whose
   byte allowance cuts the turn (8,192 < 10,000: no) or does not (12,000 >= 10,000: yes), and a 20,000-byte turn under the default
   allowance (PAYLOAD_MAX kills the unit); E2 (a 23-byte prefix dispatch left waiting); an empty direction; one label with a fixed
   unit (decides on arrival) and a payload unit (decides at the end); two payload labels with the same prefix, in both orders
   (the first label in compile order whose dispatch check holds is the only one tried: deterministic, and stated); 1-byte feeds
   (dispatch decides on the first chunk: a stated pre-existing limit of every compiled TCP rule); 2,000 random waiting prefixes
   through E2 (no panic, and never an identification compile.matches refuses).
2. FLOWS (the built binary's replay, the path the dev check uses): one client turn + FIN; a turn in 1,400-byte segments delivered
   out of order (reassembled: identified); a gap (a lost middle segment: the FIN is not contiguous, no decision); no FIN (capture
   end: no decision); RST instead of FIN (no decision); client turn, server bytes, client turn (the WHOLE client direction is
   judged, server bytes never enter it); two client writes before the FIN (judged together).
--plant makes one deliberate compiler bug (wrong end-hook anchor, off-by-one PAYLOAD_MAX in Go, end hook skipped, retirement
accepted as a trusted end); the check must then fail. Writes WORK/frame_check.json."""
import argparse
import json
import os
import random
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import compile as C  # noqa: E402
from adapter.protocol import build as B  # noqa: E402
from adapter.protocol import frames as FR  # noqa: E402
from adapter.protocol import observe as O  # noqa: E402

FIN_REASON, EOF_REASON, STREAM_FIN = C.END_REASONS[0][1], C.END_REASONS[1][1], C.END_REASONS[2][1]
RETIRE_REASONS = ("Capture ended before initial message completed", "Idle timeout before initial message completed",
                  "Observed RST before initial message completed; reset not endpoint-validated",
                  "Connection reset before identification", "Observation aborted by the host before identification")


def _tcp(atoms, payload=True):
    c = {"transport": "tcp", "atoms": atoms}
    if payload:
        c["frame"] = "payload"
    return c


def profiles(swap=False):
    s = lambda o, h: {"a": "bytes", "at": "start", "o": o, "hex": h}  # noqa: E731
    e = lambda h: {"a": "bytes", "at": "end", "o": 0, "hex": h}  # noqa: E731
    out = [
        {"label": "fr-a", "clauses": [_tcp([s(0, "7e7e01"), {"a": "len_le", "n": 40}, e("0a")])]},
        {"label": "fr-b", "clauses": [_tcp([s(0, "3132"), {"a": "len_ge", "n": 23}, {"a": "len_le", "n": 23}])]},
        {"label": "fr-c1" if not swap else "fr-c2", "clauses": [_tcp([s(0, "5a5a"), e("01")])]},
        {"label": "fr-c2" if not swap else "fr-c1", "clauses": [_tcp([s(0, "5a5a"), e("02")])]},
        {"label": "fr-d", "clauses": [_tcp([s(0, "d0d1d2d3")], payload=False), _tcp([s(0, "d0d1"), e("ff")])]},
        {"label": "fr-e", "clauses": [_tcp([s(0, "e5e5")])]},
        {"label": "fr-f", "clauses": [_tcp([s(0, "f7f7"), {"a": "lenfield", "o": 2, "w": 1, "c": 0}], payload=False)]},
        # FRAME_DESIGN rev 1 (hold test): fixed bytes at 0 and 5 (first byte not in the base dispatch table), and at 0 and 23
        {"label": "fr-g", "clauses": [_tcp([s(0, "f6"), {"a": "eq", "at": "start", "o": 5, "w": 1, "v": 0x41}, e("0a")])]},
        {"label": "fr-h", "clauses": [_tcp([s(0, "f5"), s(23, "42"), e("0a")])]},
    ]
    return [C.canonical(dict(p, schema="profile/1")) for p in out]


GO = r'''package engine

import (
	"math/rand"
	"testing"

	"github.com/leenadav/protocol-detector/go/internal/contracts"
)

func p1FrameRun(t *testing.T, maxBytes int, chunks [][]byte, reason string) string {
	cfg := contracts.DefaultConfig()
	if maxBytes > 0 {
		cfg.MaxBytes = maxBytes
	}
	in, err := New(cfg, "")
	if err != nil {
		t.Fatal(err)
	}
	var events []contracts.Event
	for _, c := range chunks {
		events = append(events, in.Feed(c)...)
	}
	if reason != "" {
		events = append(events, in.End(reason)...)
	}
	for _, e := range events {
		if e.Observation.Status == contracts.Identified && e.Observation.ApplicationProtocol != nil {
			return *e.Observation.ApplicationProtocol
		}
	}
	return ""
}

func p1Rep(b byte, n int) []byte {
	out := make([]byte, n)
	for i := range out {
		out[i] = b
	}
	return out
}

func p1Cat(parts ...[]byte) []byte {
	var out []byte
	for _, p := range parts {
		out = append(out, p...)
	}
	return out
}

func p1Ones(b []byte) [][]byte {
	var out [][]byte
	for i := range b {
		out = append(out, b[i:i+1])
	}
	return out
}

var p1FrameCases = []struct {
	name     string
	maxBytes int
	chunks   [][]byte
	reason   string
	want     string
}{
@CASES@
}

func p1FrameStatus(t *testing.T, chunks [][]byte, reason string) string {
	in, err := New(contracts.DefaultConfig(), "")
	if err != nil {
		t.Fatal(err)
	}
	for _, c := range chunks {
		in.Feed(c)
	}
	if reason != "" {
		in.End(reason)
	}
	return string(in.Observation.Status)
}

var p1StatusCases = []struct {
	name   string
	chunks [][]byte
	reason string
	want   string
}{
@SCASES@
}

func TestP1FrameStatus(t *testing.T) {
	for _, c := range p1StatusCases {
		if got := p1FrameStatus(t, c.chunks, c.reason); got != c.want {
			t.Errorf("%s: status %q, want %q", c.name, got, c.want)
		}
	}
}

func TestP1Frame(t *testing.T) {
	for _, c := range p1FrameCases {
		if got := p1FrameRun(t, c.maxBytes, c.chunks, c.reason); got != c.want {
			t.Errorf("%s: engine %q, want %q", c.name, got, c.want)
		}
	}
}

// E2 on random prefixes that dispatch leaves waiting (all-digit and git-hex starts, fewer than 24 bytes): no panic, and the
// only label it may give is the one whose payload clause holds (compile order decides between labels; see the Python side).
func TestP1FrameE2Random(t *testing.T) {
	r := rand.New(rand.NewSource(20261219))
	alpha := []byte("0123456789abcdef12")
	for i := 0; i < 2000; i++ {
		n := 1 + r.Intn(23)
		b := make([]byte, n)
		for j := range b {
			b[j] = alpha[r.Intn(len(alpha))]
		}
		if r.Intn(2) == 0 {
			b[0] = '1'
		}
		if r.Intn(3) == 0 && n > 1 {
			b[1] = '2'
		}
		got := p1FrameRun(t, 0, [][]byte{b}, @FIN@)
		want := ""
		if n == 23 && b[0] == '1' && b[1] == '2' {
			want = "fr-b"
		}
		if got != want {
			t.Fatalf("prefix %q: engine %q, want %q", b, got, want)
		}
	}
}
'''


G_OK = b"\xf6abcdAxyz\n"
H_OK = b"\xf5" + b"h" * 22 + b"\x42" + b"tail\n"


def status_cases():
    """(name, chunks, reason, want status) for the hold test and the A fallback; base answers in comments (the differential
    diff_a.py compares them with the base tree)."""
    fin, rst = json.dumps(FIN_REASON), json.dumps(RETIRE_REASONS[0])
    bad = b"\xf6abcdBxyz\n"  # byte 5 differs from fr-g's fixed byte
    return [
        ("g: violates a fixed byte, no end (base: unknown on arrival)", [bad], '""', "unknown"),
        ("g: violates at byte 5, 1-byte feeds, no end (unknown on the 6th byte)", [bad[i:i + 1] for i in range(len(bad))], '""', "unknown"),
        ("g: 4 bytes then FIN (waited; base unknown)", [G_OK[:4]], fin, "unknown"),
        ("g: 4 bytes, no end (stated difference: base unknown on arrival)", [G_OK[:4]], '""', "detecting"),
        ("g: held, wrong tail, RST (A on retire; base unknown)", [G_OK[:-1] + b"!"], rst, "unknown"),
        ("g: held, wrong tail, FIN", [G_OK[:-1] + b"!"], fin, "unknown"),
        ("f: non-payload truncated frame + FIN", [b"\xf7\xf7\x64" + b"f" * 47], fin, "incomplete"),
    ]


def go_cases():
    """(name, maxBytes, chunks Go expr, reason, want, python_says) for the engine test; python_says is compile.matches on the
    concatenated turn, '-' where the case is about the end reason or the allowance, not the payload."""
    a_ok = b"\x7e\x7e\x01hello\n"
    fin, eof = json.dumps(FIN_REASON), json.dumps(EOF_REASON)
    cases = [
        ("fin: one chunk", 0, [a_ok], fin, "fr-a"),
        ("eof: library host's clean end", 0, [a_ok], eof, "fr-a"),
        ("fin: a replay stream case's end", 0, [a_ok], json.dumps(STREAM_FIN), "fr-a"),
        ("an unknown end text", 0, [a_ok], json.dumps("closed"), ""),
        ("no end: undecided", 0, [a_ok], '""', ""),
        ("a: tail byte missing", 0, [a_ok[:-1]], fin, ""),
        ("a: two chunks", 0, [a_ok[:5], a_ok[5:]], fin, "fr-a"),
        ("a: 41 bytes (len_le 40)", 0, [b"\x7e\x7e\x01" + b"x" * 37 + b"\n"], fin, ""),
        ("e: exactly PAYLOAD_MAX", 0, [b"\xe5\xe5" + b"z" * (C.PAYLOAD_MAX - 2)], fin, "fr-e"),
        ("e: PAYLOAD_MAX + 1", 0, [b"\xe5\xe5" + b"z" * (C.PAYLOAD_MAX - 1)], fin, ""),
        ("e: 20000 bytes, default allowance", 0, [b"\xe5\xe5" + b"z" * 19998], fin, ""),
        ("e: allowance 8192 cuts a 10000-byte turn", 8192, [b"\xe5\xe5" + b"z" * 9998], fin, ""),
        ("e: allowance 12000, 10000-byte turn", 12000, [b"\xe5\xe5" + b"z" * 9998], fin, "fr-e"),
        ("e: allowance 12000, 10000 bytes in 3 chunks", 12000, [b"\xe5\xe5" + b"z" * 3998, b"z" * 3000, b"z" * 3000], fin, "fr-e"),
        ("b: E2, 23 waiting bytes", 0, [b"12" + b"3" * 21], fin, "fr-b"),
        ("b: E2, 22 waiting bytes", 0, [b"12" + b"3" * 20], fin, ""),
        ("b: E2 under retirement", 0, [b"12" + b"3" * 21], json.dumps(RETIRE_REASONS[0]), ""),
        ("empty direction", 0, [], fin, ""),
        ("c: two labels, first one holds", 0, [b"\x5a\x5aq\x01"], fin, "@C1@"),
        ("c: two labels, second one holds", 0, [b"\x5a\x5aq\x02"], fin, "@C2@"),
        ("d: fixed unit decides on arrival", 0, [b"\xd0\xd1\xd2\xd3rest"], '""', "fr-d"),
        ("d: payload unit at the end", 0, [b"\xd0\xd1xyz\xff"], fin, "fr-d"),
        ("d: neither", 0, [b"\xd0\xd1xyz\xfe"], fin, ""),
        ("1-byte feeds (dispatch on the first byte)", 0, "ONES", fin, ""),
        ("g: one chunk", 0, [G_OK], fin, "fr-g"),
        ("g: 1-byte segments (waits for 2 fixed bytes)", 0, "ONES_G", fin, "fr-g"),
        ("g: 2-byte segments", 0, [G_OK[i:i + 2] for i in range(0, len(G_OK), 2)], fin, "fr-g"),
        ("g: 5 + rest (one fixed byte seen, waits)", 0, [G_OK[:5], G_OK[5:]], fin, "fr-g"),
        ("g: 6 + rest", 0, [G_OK[:6], G_OK[6:]], fin, "fr-g"),
        ("h: 23 + rest (24-byte bound: still waits)", 0, [H_OK[:23], H_OK[23:]], fin, "fr-h"),
        ("h: 24 + rest", 0, [H_OK[:24], H_OK[24:]], fin, "fr-h"),
        ("h: one chunk", 0, [H_OK], fin, "fr-h"),
    ]
    for r in RETIRE_REASONS:
        cases.append(("retire/abort: %s" % r[:30], 0, [a_ok], json.dumps(r), ""))
    return cases


def render_go(swap):
    out = []
    for name, mb, chunks, reason, want in go_cases():
        # two payload labels share the dispatch check; compile order (sorted labels) puts fr-c1 first and only it is tried.
        # Without swap fr-c1 wants a 01 tail, with swap a 02 tail.
        if want == "@C1@":
            want = "fr-c1" if not swap else ""
        if want == "@C2@":
            want = "" if not swap else "fr-c1"
        if chunks == "ONES_G":
            expr = "p1Ones([]byte(%s))" % lit(G_OK)
        elif chunks == "ONES":
            expr = "p1Ones([]byte(%s))" % lit(b"\x7e\x7e\x01hello\n")
        else:
            expr = "[][]byte{%s}" % ", ".join("[]byte(%s)" % lit(c) for c in chunks)
        out.append('\t{%s, %d, %s, %s, %s},' % (json.dumps(name), mb, expr, reason, json.dumps(want)))
    st = ['\t{%s, [][]byte{%s}, %s, %s},' % (json.dumps(n), ", ".join("[]byte(%s)" % lit(c) for c in ch), r, json.dumps(w))
          for n, ch, r, w in status_cases()]
    return (GO.replace("@CASES@", "\n".join(out)).replace("@SCASES@", "\n".join(st)).replace("@FIN@", json.dumps(FIN_REASON)))


def lit(b):
    return '"' + "".join("\\x%02x" % x for x in b) + '"'


def flow(recs, mode="fin", seg=1400):
    """A session replay case like frames.to_session_case, with a chosen end: fin, nofin, rst, gap (drop the 2nd client data
    segment), ooo (swap the 1st and 2nd client data segments)."""
    C_, S_ = (FR.CLIENT_IP, FR.CLIENT_PORT), (FR.SERVER_IP, FR.NEUTRAL_PORT)
    frames, ident = [], [1]

    def raw(src, dst, sp, dp, seq, ack, flags, payload):
        ident[0] += 1
        return FR._eth(FR._ip(src[0], dst[0], 6, FR._tcp(src[0], dst[0], sp, dp, seq, ack, flags, payload), ident[0]))
    cseq, sseq = 1000, 9000
    frames.append(raw(C_, S_, C_[1], S_[1], cseq, 0, 0x02, b""))
    frames.append(raw(S_, C_, S_[1], C_[1], sseq, cseq + 1, 0x12, b""))
    cseq, sseq = cseq + 1, sseq + 1
    frames.append(raw(C_, S_, C_[1], S_[1], cseq, sseq, 0x10, b""))
    cdata = []
    for d, payload in recs:
        for i in range(0, len(payload), seg):
            part = payload[i:i + seg]
            if d == "C":
                cdata.append(len(frames))
                frames.append(raw(C_, S_, C_[1], S_[1], cseq, sseq, 0x18, part))
                cseq += len(part)
            else:
                frames.append(raw(S_, C_, S_[1], C_[1], sseq, cseq, 0x18, part))
                sseq += len(part)
    if mode == "fin" or mode in ("gap", "ooo"):
        frames.append(raw(C_, S_, C_[1], S_[1], cseq, sseq, 0x11, b""))
    elif mode == "rst":
        frames.append(raw(C_, S_, C_[1], S_[1], cseq, sseq, 0x14, b""))
    if mode == "gap":
        del frames[cdata[1]]
    if mode == "ooo":
        i, j = cdata[0], cdata[1]
        frames[i], frames[j] = frames[j], frames[i]
    pk = [{"frame": f.hex(), "linktype": 1, "t": round(0.001 * k, 6)} for k, f in enumerate(frames)]
    return {"kind": "session", "finish": "eof", "options": {}, "packets": pk}


def flow_cases():
    big = b"\x7e\x7e\x01" + b"y" * 3000 + b"\n"  # fr-a refuses it (len_le 40); fr-e-like long turns below
    e_big = b"\xe5\xe5" + b"q" * 4000
    a_ok = b"\x7e\x7e\x01hello\n"
    return [
        ("one turn + FIN", [("C", a_ok)], "fin", "identified fr-a", True),
        ("long turn + FIN (len_le refuses)", [("C", big)], "fin", "!unknown", False),
        ("dispatch holds, payload fails at FIN", [("C", b"\xd0\xd1xyz\xfe")], "fin", "!unknown", False),
        ("non-payload label, whole frame", [("C", b"\xf7\xf7\x0a" + b"f" * 7)], "fin", "identified fr-f", True),
        ("non-payload label, truncated frame + FIN", [("C", b"\xf7\xf7\x64" + b"f" * 47)], "fin", "!incomplete", False),
        ("4002 bytes in 3 segments + FIN", [("C", e_big)], "fin", "identified fr-e", True),
        ("segments out of order", [("C", e_big)], "ooo", "identified fr-e", True),
        ("gap: a lost middle segment", [("C", e_big)], "gap", "NOT identified", None),
        ("no FIN (capture end)", [("C", a_ok)], "nofin", "NOT identified", None),
        ("RST instead of FIN", [("C", a_ok)], "rst", "NOT identified", None),
        ("client, 100 server bytes, client", [("C", a_ok[:-1]), ("S", b"s" * 100), ("C", b"\n")], "fin", "identified fr-a", None),
        ("two client writes before FIN", [("C", a_ok[:4]), ("C", a_ok[4:])], "fin", "identified fr-a", True),
    ]


def plant(kind):
    """Deliberate compiler bugs (in memory only) that the check must catch."""
    before = (C.HOOKS["end"], C.GO_PAYLOAD_HELPER, C.GO_PAYLOAD_END)
    if kind == "anchor":
        rel, old, new = C.HOOKS["end"]
        C.HOOKS["end"] = (rel, old.replace("in.candidate", "in.candidateX"), new)
    elif kind == "offbyone":
        C.GO_PAYLOAD_HELPER = C.GO_PAYLOAD_HELPER.replace("const p1PayloadMax = %d" % C.PAYLOAD_MAX,
                                                          "const p1PayloadMax = %d" % (C.PAYLOAD_MAX + 1))
    elif kind == "noend":  # the end hook is never inserted (its "new" text equals the anchor, so apply sees it as present)
        rel, old, new = C.HOOKS["end"]
        C.HOOKS["end"] = (rel, old, old)
    elif kind == "guard":  # profile1End decides parsers of labels without a payload clause too (CF finding on f15fee1)
        C.GO_PAYLOAD_END = C.GO_PAYLOAD_END.replace("if !ok || !e.HasPayload() {", "if !ok {", 1)
    elif kind == "nohold":  # the hold test admits every stream (FRAME_DESIGN rev 1 removed)
        C.GO_PAYLOAD_HELPER = C.GO_PAYLOAD_HELPER.replace("\tseen := 0\n", "\treturn 1\n\tseen := 0\n", 1)
    elif kind == "noretire":  # A missing on retirement: an untrusted end keeps the engine's own end
        C.GO_PAYLOAD_END = C.GO_PAYLOAD_END.replace("\theld := e.Held()\n", "\tif !trusted {\n\t\treturn nil\n\t}\n\theld := e.Held()\n", 1)
    elif kind == "hold24":  # off by one on the 24-byte bound of the hold test
        C.GO_PAYLOAD_HELPER = C.GO_PAYLOAD_HELPER.replace("p1HoldLookahead = %d" % C.LOOKAHEAD,
                                                          "p1HoldLookahead = %d" % (C.LOOKAHEAD - 1), 1)
    elif kind == "retire":  # every end counts as trusted (retirement decides payload clauses)
        C.GO_PAYLOAD_END = C.GO_PAYLOAD_END.replace("\ttrusted := (", "\ttrusted := true || (", 1)
    after = (C.HOOKS["end"], C.GO_PAYLOAD_HELPER, C.GO_PAYLOAD_END)
    if after == before:
        raise SystemExit("plant %s changed nothing: its target text is gone; fix the plant" % kind)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--plant", choices=("anchor", "offbyone", "noend", "retire", "guard", "nohold", "noretire", "hold24"))
    a = ap.parse_args(argv)
    if os.path.exists(a.work):
        raise SystemExit("--work exists; use a fresh directory")
    os.makedirs(a.work)
    if a.plant:
        plant(a.plant)
    res = {"compiler_sha256": C._self_sha(), "plant": a.plant, "payload_max": C.PAYLOAD_MAX, "runs": []}
    # Python side of the engine cases (the turn as d); the end-reason and allowance cases are engine-only facts
    py = []
    for swap in (False, True):
        profs = profiles(swap)
        for name, mb, chunks, reason, want in go_cases():
            d = {"ONES": b"\x7e\x7e\x01hello\n", "ONES_G": G_OK}[chunks] if isinstance(chunks, str) else b"".join(chunks)
            says = sorted(p["label"] for p in profs if C.matches(p, "tcp", d))
            py.append({"swap": swap, "case": name, "matches": says})
    res["python_matches"] = py
    ok_all = True
    for swap in (False, True):
        tree = os.path.join(a.work, "tree%d" % swap)
        shutil.copytree(a.tree, tree, symlinks=True)
        try:
            report = C.apply(tree, profiles(swap), catalog=False)
        except SystemExit as e:
            res["runs"].append({"swap": swap, "compile": "refused: %s" % e})
            ok_all = False
            continue
        with open(os.path.join(tree, "go/internal/engine/profile1_frame_test.go"), "w") as f:
            f.write(render_go(swap))
        gr, cache = B.goroot(), os.path.join(a.work, "cache")
        r = subprocess.run(B._jail(["go", "test", "-count=1", "-run", "TestP1Frame", "./internal/engine"]),
                           cwd=os.path.join(tree, "go"), env=B._env(gr, cache), capture_output=True, text=True)
        run = {"swap": swap, "touched": report["touched"], "engine_ok": r.returncode == 0, "engine_tail": (r.stdout + r.stderr)[-2500:]}
        ok_all &= r.returncode == 0
        if not swap:
            os.remove(os.path.join(tree, "go/internal/engine/profile1_frame_test.go"))
            b = B.compile_tree(tree, os.path.join(a.work, "out"), cache)
            run["build_ok"] = b.get("ok")
            if b.get("ok"):
                cases, rows = [], []
                for k, (name, recs, mode, want, py_turn) in enumerate(flow_cases()):
                    c = flow(recs, mode)
                    c["id"] = "f%02d" % k
                    cases.append(c)
                    rows.append((c["id"], name, want, py_turn, recs))
                raw = O.run_cases(b["artifact"], cases)
                flows = []
                for cid, name, want, py_turn, recs in rows:
                    got = O.project_engine(raw.get(cid))
                    good = got == want if not want.startswith("NOT") else not got.startswith("identified")
                    client = b"".join(x for d, x in recs if d == "C")
                    flows.append({"case": name, "engine": got, "want": want, "ok": good,
                                  "matches_on_client_direction": sorted(p["label"] for p in profiles() if C.matches(p, "tcp", client))})
                    ok_all &= good
                run["flows"] = flows
            else:
                ok_all = False
                run["build_error"] = b.get("error", "")[-1500:]
        res["runs"].append(run)
    res["ok"] = ok_all
    with open(os.path.join(a.work, "frame_check.json"), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    for run in res["runs"]:
        print("swap=%s engine_ok=%s %s" % (run["swap"], run.get("engine_ok"), run.get("compile", "")))
        if not run.get("engine_ok"):
            print(run.get("engine_tail", "")[-1500:])
        for fl in run.get("flows", []):
            print("  %-40s %-20s ok=%s" % (fl["case"], fl["engine"], fl["ok"]))
    print("ok" if ok_all else "FAILED")
    return 0 if ok_all else 1


if __name__ == "__main__":
    random.seed(0)
    sys.exit(main())
