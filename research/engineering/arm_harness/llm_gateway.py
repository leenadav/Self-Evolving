#!/usr/bin/env python3
"""Metered LLM gateway for arm harness v2 (prereg PREREG_M1_M2_OUTPUT_AND_SCOPE.md §2, plan section 8).

The arm has no network. Its only route to a model is this gateway, which listens on a Unix socket owned by the harness;
inside the jail a byte relay on 127.0.0.1:PORT forwards to it. The gateway holds every provider key, so the arm never
sees one, and it meters every call from the provider's own usage fields, never from the arm.

Routes (PROVIDER is a name from the run config, so any number of providers fit):

  POST /PROVIDER/v1/messages           Anthropic-style API (kind "anthropic", or a stub with shape "anthropic")
  POST /PROVIDER/v1/chat/completions   OpenAI-style API (kind "openai": any OpenAI-compatible endpoint, including a
                                       local server such as llama.cpp on the host loopback; or a stub, shape "openai")
  GET  /PROVIDER/v1/models             the configured models of PROVIDER

Both routes accept streaming and non-streaming requests; tool and function calling pass through unchanged. For an
OpenAI-style stream the gateway sets stream_options.include_usage so the provider reports usage in the last chunk.

Per call it logs (llm_calls.jsonl in the harness log directory, never visible to the arm): provider, requested model,
the model id the provider returned (dated), input, cached-read, cache-write and output tokens, usd from the pinned price
table, wall seconds, for a local provider the CPU seconds the server process used and usd 0, HTTP status, and the
sha256 of the request and response bodies. The bodies themselves go to llm/NNNNNN.request and llm/NNNNNN.response.

Budgets: the run's "tokens" (input + output, all providers) and "usd" caps. A call that starts after a cap is reached
gets HTTP 429 with error type "budget_exhausted" and the cap's name; a call in flight when the cap is crossed finishes
(the overshoot is at most one call and is logged). A model that is not in the provider's price table gets HTTP 400, so
every metered call has a price.

  python3 -I -B llm_gateway.py --self-test
"""
import hashlib
import http.server
import json
import math
import os
import sys
import socket
import socketserver
import ssl
import threading
import time
import urllib.error
import urllib.request

GATEWAY_SCHEMA = "llm-call/1"
ANTHROPIC_VERSION = "2023-06-01"  # pinned; the arm's header is ignored
MAX_REQUEST_BYTES = 4 << 20
# Request fields the gateway forwards (review G3). Anything else is refused, so the arm cannot ask the provider to
# run server-side tools (web search, code execution, files), MCP connectors or containers, which would reach the
# network or knowledge outside the jail and its provenance.
ANTHROPIC_FIELDS = {"model", "messages", "system", "max_tokens", "stop_sequences", "stream", "temperature", "top_p",
                    "top_k", "tools", "tool_choice", "metadata", "thinking"}
OPENAI_FIELDS = {"model", "messages", "max_tokens", "max_completion_tokens", "temperature", "top_p", "stop", "stream",
                 "stream_options", "tools", "tool_choice", "parallel_tool_calls", "response_format", "seed",
                 "presence_penalty", "frequency_penalty", "n"}
_DATED = __import__("re").compile(r"(19|20)\d{2}-?\d{2}-?\d{2}")


ANTHROPIC_BLOCKS = {"text", "tool_use", "tool_result", "image", "thinking", "redacted_thinking"}
OPENAI_PARTS = {"text", "image_url"}


def _blocks_ok(shape, content, depth=0):
    """None if every content block stays inside the jail's knowledge: text, tool calls and results, and images
    given inline as base64 data. Any URL or file_id source would make the provider fetch for the arm (review G3)."""
    if isinstance(content, str) or content is None:
        return None
    if not isinstance(content, list) or depth > 4:
        return "content must be a string or a list of blocks"
    for b in content:
        if not isinstance(b, dict):
            return "a content block must be an object"
        t = b.get("type")
        if shape == "anthropic":
            if t not in ANTHROPIC_BLOCKS:
                return "content block type %r is not forwarded" % t
            if t == "image":
                src = b.get("source") or {}
                if src.get("type") != "base64" or set(src) - {"type", "media_type", "data"}:
                    return "images must be inline base64 (no url or file sources)"
            if t == "tool_result":
                why = _blocks_ok(shape, b.get("content"), depth + 1)
                if why:
                    return why
        else:
            if t not in OPENAI_PARTS:
                return "content part type %r is not forwarded" % t
            if t == "image_url":
                url = (b.get("image_url") or {}).get("url", "")
                if not isinstance(url, str) or not url.startswith("data:"):
                    return "image_url must be a data: URI"
    return None


def check_content(shape, req):
    if shape == "anthropic":
        why = _blocks_ok(shape, req.get("system"))
        if why:
            return why
    for m in req.get("messages") or []:
        if not isinstance(m, dict):
            return "a message must be an object"
        why = _blocks_ok(shape, m.get("content"))
        if why:
            return why
    return None


def check_request(shape, req, max_out):
    """None if the request may be forwarded, else the reason. Also returns the output-token bound to reserve."""
    allowed = ANTHROPIC_FIELDS if shape == "anthropic" else OPENAI_FIELDS
    extra = sorted(set(req) - allowed)
    if extra:
        return "fields not forwarded by the harness: %s" % ", ".join(extra), None
    for t in req.get("tools") or []:
        if not isinstance(t, dict):
            return "a tool must be an object", None
        if shape == "anthropic":
            if t.get("type") not in (None, "custom") or "input_schema" not in t:
                return "only client-side custom tools are forwarded (got type %r)" % t.get("type"), None
        elif t.get("type") != "function":
            return "only function tools are forwarded", None
    if shape == "openai" and req.get("n", 1) != 1:
        return "n must be 1", None
    why = check_content(shape, req)
    if why:
        return why, None
    want = req.get("max_tokens") if shape == "anthropic" else (req.get("max_completion_tokens") or req.get("max_tokens"))
    if shape == "anthropic" and not isinstance(want, int):
        return "max_tokens is required", None
    if want is not None and (not isinstance(want, int) or want < 1 or want > max_out):
        return "max_tokens must be 1..%d" % max_out, None
    return None, (want or max_out)


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def proc_cpu_seconds(pid):
    """utime + stime of a process (and its waited-for children), from /proc; None if unreadable."""
    try:
        with open("/proc/%d/stat" % pid) as f:
            parts = f.read().rsplit(")", 1)[1].split()
        ticks = os.sysconf("SC_CLK_TCK")
        return (int(parts[11]) + int(parts[12]) + int(parts[13]) + int(parts[14])) / float(ticks)
    except (OSError, ValueError, IndexError):
        return None


# llama-server flags a decisive run may use (those of local_llm_server.sh); anything else, such as --lora,
# --control-vector or a draft model, could alter the model and fails closed. Value-taking flags map to a check.
SERVER_FLAGS = {"-m": None, "--model": None, "--alias": None, "--host": lambda v: v == "127.0.0.1",
                "--port": str.isdigit, "-t": str.isdigit, "--threads": str.isdigit, "-c": str.isdigit,
                "--ctx-size": str.isdigit, "--parallel": str.isdigit, "-np": str.isdigit}
SERVER_SWITCHES = {"--no-webui", "--jinja"}
# llama-server also reads LLAMA_ARG_* variables as flags, so they bypass the argv check: none is allowed
# (local_llm_server.sh sets none). LLAMA_* and GGML_* variables are recorded in every snapshot.
SERVER_ENV_ALLOWED = set()


# Shared libraries may come only from the server's build directory or the system loader paths.
SYSTEM_LIB_DIRS = ("/lib/", "/lib64/", "/usr/lib/", "/usr/lib64/", "/usr/local/lib/")


def libs_digest(libs):
    """One sha256 over the sorted [path, sha256] pairs: the value pinned as server_libs_sha256."""
    return hashlib.sha256(json.dumps(sorted(libs), separators=(",", ":")).encode()).hexdigest()


def server_libs(pid, exe):
    """Every executable file-backed mapping and every shared object mapped by the server, with its sha256, and the paths outside the allowed
    directories. Hashing goes through /proc/PID/map_files when readable, so a library replaced on disk after load
    is hashed as mapped."""
    build = os.path.dirname(os.path.realpath(exe)) + "/"
    seen = {}
    with open("/proc/%d/maps" % pid) as f:
        for line in f:
            parts = line.split(None, 5)
            if len(parts) < 6:
                continue
            path = parts[5].strip()
            base = os.path.basename(path.replace(" (deleted)", ""))
            # every file-backed mapping that is executable or named like a shared object (falsifier, #157), except
            # the server executable itself, which is pinned on its own as server_exe_sha256
            if (not path.startswith("/") or path in seen or os.path.realpath(path) == os.path.realpath(exe)
                    or not ("x" in parts[1] or ".so" in base)):
                continue
            mf = "/proc/%d/map_files/%s" % (pid, parts[0])
            try:
                seen[path] = _sha_path(mf)
            except OSError:
                seen[path] = _sha_path(path) if os.path.exists(path) else None
    libs = sorted([p, h] for p, h in seen.items())
    bad = [p for p, h in libs if h is None or p.endswith("(deleted)")
           or not (os.path.realpath(p).startswith(build) or os.path.realpath(p).startswith(SYSTEM_LIB_DIRS))]
    return libs, bad


def server_env(pid):
    """(recorded LLAMA_*/GGML_* variables, disallowed LLAMA_ARG_* names) from /proc/PID/environ."""
    with open("/proc/%d/environ" % pid, "rb") as f:
        pairs = [x.decode("utf-8", "replace").split("=", 1) for x in f.read().split(b"\0") if b"=" in x]
    rec = {k: v for k, v in pairs if k.startswith(("LLAMA_", "GGML_", "LD_"))}
    return rec, sorted(k for k in rec if (k.startswith("LLAMA_ARG_") and k not in SERVER_ENV_ALLOWED)
                       or k in ("LD_PRELOAD", "LD_AUDIT"))


def server_argv_problems(argv):
    """Flags outside the allowlist, or values that fail its check (fail closed)."""
    out, i = [], 1
    while i < len(argv):
        a = argv[i]
        if a in SERVER_SWITCHES:
            i += 1
            continue
        if a in SERVER_FLAGS and i + 1 < len(argv):
            chk = SERVER_FLAGS[a]
            if chk is not None and not chk(argv[i + 1]):
                out.append("%s %s" % (a, argv[i + 1]))
            i += 2
            continue
        out.append(a)
        i += 1
    return out


def _sha_path(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def _proc_start_ticks(pid):
    """Field 22 of /proc/PID/stat (start time since boot, in clock ticks): a pid reused after a restart differs."""
    try:
        with open("/proc/%d/stat" % pid) as f:
            return int(f.read().rsplit(")", 1)[1].split()[19])
    except (OSError, ValueError, IndexError):
        return None


def server_identity(pid, model_file):
    """What the running local server actually is, from /proc (review: the gateway hashed the file on disk, not
    the model the server loaded). Records the pid and its start time (a restart changes them), the full cmdline
    and its -m/--model path, the executable's sha256, and whether the server maps the very inode that the
    gateway hashed (a file swapped on disk after load shows as another inode or "(deleted)")."""
    r = {"pid": pid, "start_ticks": _proc_start_ticks(pid)}
    try:
        with open("/proc/%d/cmdline" % pid, "rb") as f:
            argv = [a.decode("utf-8", "replace") for a in f.read().split(b"\0") if a]
        r["cmdline"] = argv
        model_arg = None
        for i, a in enumerate(argv):
            if a in ("-m", "--model") and i + 1 < len(argv):
                model_arg = argv[i + 1]
            elif a.startswith("--model="):
                model_arg = a.split("=", 1)[1]
        r["model_arg"] = model_arg
        r["argv_disallowed"] = server_argv_problems(argv)
        r["env"], r["env_disallowed"] = server_env(pid)
        cwd = os.readlink("/proc/%d/cwd" % pid)
        r["model_arg_realpath"] = os.path.realpath(os.path.join(cwd, model_arg)) if model_arg else None
        r["exe"] = os.readlink("/proc/%d/exe" % pid)
        h = hashlib.sha256()
        with open("/proc/%d/exe" % pid, "rb") as f:
            for b in iter(lambda: f.read(1 << 22), b""):
                h.update(b)
        r["exe_sha256"] = h.hexdigest()
        r["libs"], r["libs_disallowed"] = server_libs(pid, r["exe"])
        r["libs_sha256"] = libs_digest(r["libs"])
        mf = os.path.realpath(model_file)
        st = os.stat(mf)
        r["model_file_realpath"], r["model_file_inode"] = mf, [st.st_dev, st.st_ino]
        r["model_arg_matches"] = r["model_arg_realpath"] == mf
        mapped, deleted = False, False
        with open("/proc/%d/maps" % pid) as f:
            for line in f:
                parts = line.split(None, 5)
                if len(parts) == 6 and parts[5].strip().startswith(mf):
                    path = parts[5].strip()
                    if path.endswith("(deleted)"):
                        deleted = True
                    elif path == mf and int(parts[4]) == st.st_ino:
                        mapped = True
        r["model_inode_mapped"], r["model_mapping_deleted"] = mapped, deleted
    except (OSError, ValueError) as e:
        r["error"] = "%s: %s" % (type(e).__name__, e)
    return r


def identity_problems(name, snaps, call_ids, exe_sha256=None, model_sha256=None, libs_sha256=None):
    """Reasons a decisive run with this local provider is invalid: an unreadable or mismatched server identity,
    or a server whose pid, start time or executable changed between the start, any call and the end."""
    out = []
    if not snaps or snaps[0].get("pid") is None:
        return ["local provider %s: no server identity (pid_file missing or unreadable)" % name]
    s0 = snaps[0]
    for s in snaps:
        if s.get("error"):
            out.append("local provider %s: server identity unreadable at %s: %s" % (name, s.get("at"), s["error"]))
            continue
        if s.get("argv_disallowed"):
            out.append("local provider %s: server argv outside the allowlist: %s" % (name, " ".join(s["argv_disallowed"])))
        if s.get("env_disallowed"):
            out.append("local provider %s: server environment sets %s" % (name, " ".join(s["env_disallowed"])))
        if s.get("env") != s0.get("env"):
            out.append("local provider %s: server environment changed between start and %s" % (name, s.get("at")))
        if s.get("libs_disallowed"):
            out.append("local provider %s: shared library outside the build and system dirs: %s"
                       % (name, " ".join(s["libs_disallowed"])))
        if libs_sha256 and s.get("libs_sha256") != libs_sha256:
            out.append("local provider %s: server shared libraries are not the pinned set at %s" % (name, s.get("at")))
        if exe_sha256 and s.get("exe_sha256") != exe_sha256:
            out.append("local provider %s: server executable is not the pinned build at %s" % (name, s.get("at")))
        if model_sha256 and "model_file_sha256_now" in s and s["model_file_sha256_now"] != model_sha256:
            out.append("local provider %s: model file changed in place by %s" % (name, s.get("at")))
        if not s.get("model_arg_matches"):
            out.append("local provider %s: server -m path %r is not the hashed model file" % (name, s.get("model_arg")))
        if not s.get("model_inode_mapped") or s.get("model_mapping_deleted"):
            out.append("local provider %s: server does not map the hashed model file's inode at %s" % (name, s.get("at")))
        if (s.get("pid"), s.get("start_ticks"), s.get("exe_sha256")) != (s0.get("pid"), s0.get("start_ticks"), s0.get("exe_sha256")):
            out.append("local provider %s: server changed between start and %s" % (name, s.get("at")))
    for c in call_ids:
        if (c[0], c[1]) != (s0.get("pid"), s0.get("start_ticks")):
            out.append("local provider %s: call %s went to another server process" % (name, c[2]))
    return sorted(set(out), key=out.index)


class Meter:
    """Token and usd accounting shared by every request thread."""

    def __init__(self, budget, logdir):
        self.budget = budget or {}
        self.logdir = logdir
        os.makedirs(os.path.join(logdir, "llm"), mode=0o700, exist_ok=True)
        self.f = open(os.path.join(logdir, "llm_calls.jsonl"), "a")
        self.lock = threading.Lock()
        self.n = 0
        self.tokens = 0
        self.usd = 0.0
        self.calls = 0
        self.refused = 0
        self.reserved_tokens = 0
        self.reserved_usd = 0.0
        self.by_provider = {}

    def reserve(self, tokens, usd):
        """Admission (review G2): reserve the call's worst case; refuse if used + reserved + this would cross a cap."""
        with self.lock:
            cap_t, cap_u = self.budget.get("tokens"), self.budget.get("usd")
            if cap_t is not None and self.tokens + self.reserved_tokens + tokens > int(cap_t):
                return "tokens"
            if cap_u is not None and self.usd + self.reserved_usd + usd > float(cap_u) + 1e-12:
                return "usd"
            self.reserved_tokens += tokens
            self.reserved_usd += usd
            return None

    def release(self, tokens, usd):
        with self.lock:
            self.reserved_tokens -= tokens
            self.reserved_usd -= usd

    def exhausted(self):
        with self.lock:
            cap_t, cap_u = self.budget.get("tokens"), self.budget.get("usd")
            if cap_t is not None and self.tokens >= int(cap_t):
                return "tokens"
            if cap_u is not None and self.usd >= float(cap_u):
                return "usd"
        return None

    def next_id(self):
        with self.lock:
            self.n += 1
            return self.n

    def write_body(self, n, what, body):
        with open(os.path.join(self.logdir, "llm", "%06d.%s" % (n, what)), "wb") as f:
            f.write(body)

    def record(self, rec):
        with self.lock:
            if rec.get("counted"):
                self.calls += 1
                self.tokens += rec["input_tokens"] + rec["output_tokens"]
                self.usd += rec["usd"]
                p = self.by_provider.setdefault(rec["provider"], {"calls": 0, "input_tokens": 0, "output_tokens": 0,
                                                                 "cached_input_tokens": 0, "usd": 0.0,
                                                                 "local_cpu_seconds": 0.0, "wall_seconds": 0.0,
                                                                 "model_ids": []})
                for mid in (rec.get("model_returned"), rec.get("model_file_sha256") and "sha256:" + rec["model_file_sha256"]):
                    if mid and mid not in p["model_ids"]:
                        p["model_ids"].append(mid)
                p["calls"] += 1
                for k in ("input_tokens", "output_tokens", "cached_input_tokens", "usd", "wall_seconds"):
                    p[k] += rec[k]
                p["local_cpu_seconds"] += rec.get("local_cpu_seconds") or 0.0
            else:
                self.refused += 1
            rec["cumulative_tokens"], rec["cumulative_usd"] = self.tokens, round(self.usd, 6)
            self.f.write(json.dumps(rec, sort_keys=True) + "\n")
            self.f.flush()

    def summary(self):
        with self.lock:
            return {"calls": self.calls, "refused": self.refused, "tokens": self.tokens, "usd": round(self.usd, 6),
                    "by_provider": {k: dict(v, usd=round(v["usd"], 6)) for k, v in sorted(self.by_provider.items())}}


def price(pcfg, model, u):
    m = pcfg["models"][model]
    if pcfg.get("local"):
        return 0.0
    per = 1e-6
    uncached = max(0, u["input_tokens"] - u["cached_input_tokens"] - u["cache_write_tokens"])
    return round(per * (uncached * m["in_per_mtok"] + u["cached_input_tokens"] * m.get("cached_in_per_mtok", m["in_per_mtok"])
                        + u["cache_write_tokens"] * m.get("cache_write_per_mtok", m["in_per_mtok"])
                        + u["output_tokens"] * m["out_per_mtok"]), 8)


def _usage_zero():
    return {"input_tokens": 0, "output_tokens": 0, "cached_input_tokens": 0, "cache_write_tokens": 0}


def usage_anthropic(obj, u):
    """Fold an Anthropic usage object into u. input_tokens there excludes cache reads and writes; ours includes them."""
    if not isinstance(obj, dict):
        return
    cr, cw = int(obj.get("cache_read_input_tokens") or 0), int(obj.get("cache_creation_input_tokens") or 0)
    if "input_tokens" in obj:
        u["input_tokens"] = int(obj.get("input_tokens") or 0) + cr + cw
        u["cached_input_tokens"], u["cache_write_tokens"] = cr, cw
    if "output_tokens" in obj:
        u["output_tokens"] = int(obj.get("output_tokens") or 0)  # cumulative in message_delta


def usage_openai(obj, u):
    if not isinstance(obj, dict):
        return
    u["input_tokens"] = int(obj.get("prompt_tokens") or 0)
    u["output_tokens"] = int(obj.get("completion_tokens") or 0)
    det = obj.get("prompt_tokens_details") or {}
    u["cached_input_tokens"] = int(det.get("cached_tokens") or 0) if isinstance(det, dict) else 0


class SSEUsage:
    """Reads usage and the returned model id out of a server-sent-event stream, line by line."""

    def __init__(self, shape):
        self.shape, self.u, self.model, self.buf = shape, _usage_zero(), None, b""

    def feed(self, chunk):
        self.buf += chunk
        while b"\n" in self.buf:
            line, self.buf = self.buf.split(b"\n", 1)
            line = line.strip()
            if not line.startswith(b"data:"):
                continue
            data = line[5:].strip()
            if not data or data == b"[DONE]":
                continue
            try:
                ev = json.loads(data)
            except ValueError:
                continue
            if self.shape == "anthropic":
                if ev.get("type") == "message_start":
                    msg = ev.get("message") or {}
                    self.model = msg.get("model") or self.model
                    usage_anthropic(msg.get("usage"), self.u)
                elif ev.get("type") == "message_delta":
                    usage_anthropic(ev.get("usage"), self.u)
            else:
                self.model = ev.get("model") or self.model
                if ev.get("usage"):
                    usage_openai(ev["usage"], self.u)


# ---------------------------------------------------------------- stub provider (development and tests; no spend)


def stub_response(shape, model, req, body):
    """A deterministic reply in the provider's shape. Input tokens = ceil(len(request body) / 4); output tokens = 8."""
    tin, tout = int(math.ceil(len(body) / 4.0)), 8
    rid = _sha(body)[:16]
    dated = model + "-stub-20261129"
    text = "stub reply %s" % rid
    stream = bool(req.get("stream"))
    if shape == "anthropic":
        if not stream:
            return "application/json", json.dumps({"id": "msg_" + rid, "type": "message", "role": "assistant",
                                                   "model": dated, "content": [{"type": "text", "text": text}],
                                                   "stop_reason": "end_turn", "usage": {"input_tokens": tin,
                                                                                        "output_tokens": tout}}).encode()
        evs = [("message_start", {"type": "message_start", "message": {"id": "msg_" + rid, "type": "message",
                                                                       "role": "assistant", "model": dated, "content": [],
                                                                       "usage": {"input_tokens": tin, "output_tokens": 1}}}),
               ("content_block_start", {"type": "content_block_start", "index": 0,
                                        "content_block": {"type": "text", "text": ""}}),
               ("content_block_delta", {"type": "content_block_delta", "index": 0,
                                        "delta": {"type": "text_delta", "text": text}}),
               ("content_block_stop", {"type": "content_block_stop", "index": 0}),
               ("message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn"},
                                  "usage": {"output_tokens": tout}}),
               ("message_stop", {"type": "message_stop"})]
        return "text/event-stream", b"".join(b"event: %s\ndata: %s\n\n" % (e.encode(), json.dumps(d).encode()) for e, d in evs)
    usage = {"prompt_tokens": tin, "completion_tokens": tout, "total_tokens": tin + tout}
    if not stream:
        return "application/json", json.dumps({"id": "chatcmpl-" + rid, "object": "chat.completion", "model": dated,
                                               "choices": [{"index": 0, "finish_reason": "stop",
                                                            "message": {"role": "assistant", "content": text}}],
                                               "usage": usage}).encode()
    chunks = [{"id": "chatcmpl-" + rid, "object": "chat.completion.chunk", "model": dated,
               "choices": [{"index": 0, "delta": {"role": "assistant", "content": text}, "finish_reason": None}]},
              {"id": "chatcmpl-" + rid, "object": "chat.completion.chunk", "model": dated,
               "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]}]
    if (req.get("stream_options") or {}).get("include_usage"):
        chunks.append({"id": "chatcmpl-" + rid, "object": "chat.completion.chunk", "model": dated, "choices": [],
                       "usage": usage})
    return "text/event-stream", b"".join(b"data: %s\n\n" % json.dumps(c).encode() for c in chunks) + b"data: [DONE]\n\n"


# ---------------------------------------------------------------- HTTP server on a Unix socket


class _UnixHTTPServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"  # one request per connection; a stream ends when the connection closes
    server_version = "arm-harness-llm-gateway/2"

    def address_string(self):
        return "arm"

    def log_message(self, fmt, *args):  # the call log is the record; nothing on stderr
        pass

    def _send(self, status, ctype, body, extra=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status, etype, msg):
        self._send(status, "application/json", json.dumps({"type": "error", "error": {"type": etype, "message": msg}}).encode())

    def _route(self):
        parts = self.path.split("?", 1)[0].strip("/").split("/", 1)
        if len(parts) != 2:
            return None, None, None
        g = self.server.gw
        pcfg = g.providers.get(parts[0])
        if pcfg is None:
            return None, None, None
        shape = pcfg.get("shape") if pcfg["kind"] == "stub" else pcfg["kind"]
        return parts[0], pcfg, (shape, "/" + parts[1])

    def do_GET(self):
        name, pcfg, r = self._route()
        if name is None or r[1] != "/v1/models":
            return self._error(404, "not_found", "unknown route")
        data = [{"id": m, "object": "model"} for m in sorted(pcfg["models"])]
        self._send(200, "application/json", json.dumps({"object": "list", "data": data}).encode())

    def do_POST(self):
        g = self.server.gw
        name, pcfg, r = self._route()
        n = g.meter.next_id()
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if length < 0 or length > MAX_REQUEST_BYTES:
            g.meter.record({"schema": GATEWAY_SCHEMA, "n": n, "at": round(time.time(), 3), "provider": name,
                            "route": self.path, "counted": False, "refusal": "request size"})
            return self._error(413 if length > 0 else 400, "invalid_request_error", "request size not accepted")
        body = self.rfile.read(length) if length else b""
        rec = {"schema": GATEWAY_SCHEMA, "n": n, "at": round(time.time(), 3), "provider": name, "route": r[1] if r else self.path,
               "request_sha256": _sha(body), "counted": False}
        g.meter.write_body(n, "request", body)
        if name is None or r[1] not in ("/v1/messages", "/v1/chat/completions"):
            rec["refusal"] = "unknown route"
            g.meter.record(rec)
            return self._error(404, "not_found", "unknown route")
        shape, path = r
        if (shape == "anthropic") != (path == "/v1/messages"):
            rec["refusal"] = "route does not match the provider's API"
            g.meter.record(rec)
            return self._error(404, "not_found", "provider %s speaks the %s API" % (name, shape))
        try:
            req = json.loads(body or b"{}")
        except ValueError:
            rec["refusal"] = "request is not JSON"
            g.meter.record(rec)
            return self._error(400, "invalid_request_error", "request body is not JSON")
        model = req.get("model")
        rec["model_requested"] = model
        rec["stream"] = bool(req.get("stream"))
        if model not in pcfg["models"]:
            rec["refusal"] = "model not in the price table"
            g.meter.record(rec)
            return self._error(400, "invalid_request_error", "model %r is not configured for %s" % (model, name))
        why, out_bound = check_request(shape, req, int(pcfg.get("max_output_tokens", 8192)))
        if why:
            rec["refusal"] = why
            g.meter.record(rec)
            return self._error(400, "invalid_request_error", why)
        if shape == "openai" and req.get("max_tokens") is None and req.get("max_completion_tokens") is None:
            req["max_tokens"] = out_bound  # a bound is always sent, so the reservation holds
            rec["max_tokens_injected"] = out_bound
        # worst case: every request byte a token (an upper bound for these tokenizers) plus the output bound
        res_t = len(body) + out_bound
        res_u = price(pcfg, model, {"input_tokens": len(body), "cached_input_tokens": 0, "cache_write_tokens": 0,
                                    "output_tokens": out_bound})
        cap = g.meter.reserve(res_t, res_u)
        if cap:
            rec["refusal"] = "budget_exhausted:" + cap
            g.meter.record(rec)
            return self._error(429, "budget_exhausted", "run %s budget would be crossed" % cap)
        rec["reserved_tokens"], rec["reserved_usd"] = res_t, res_u
        if not g.slots.acquire(timeout=g.timeout):
            g.meter.release(res_t, res_u)
            rec["refusal"] = "concurrency"
            g.meter.record(rec)
            return self._error(429, "rate_limited", "too many concurrent calls")
        if shape == "openai" and req.get("stream"):
            so = dict(req.get("stream_options") or {})
            if not so.get("include_usage"):
                so["include_usage"] = True
                req["stream_options"] = so
                body = json.dumps(req).encode()
                rec["stream_options_injected"] = True
        body = json.dumps(req).encode()
        rec["forwarded_sha256"] = _sha(body)
        try:
            g.call(self, name, pcfg, shape, path, req, body, rec)
        finally:
            g.slots.release()
            g.meter.release(res_t, res_u)


class Gateway:
    def __init__(self, sock_path, llm_cfg, budget, logdir, opener=None):
        self.providers = {}
        for name, p in sorted((llm_cfg or {}).get("providers", {}).items()):
            if p.get("kind") not in ("anthropic", "openai", "stub"):
                raise ValueError("provider %s: kind must be anthropic, openai or stub" % name)
            if p["kind"] == "stub" and p.get("shape") not in ("anthropic", "openai"):
                raise ValueError("stub provider %s needs shape anthropic or openai" % name)
            if not p.get("models"):
                raise ValueError("provider %s has no models (price table)" % name)
            frozen = (llm_cfg or {}).get("frozen_models")
            for m, pr in p["models"].items():
                if not p.get("local") and p["kind"] != "stub" and not ("in_per_mtok" in pr and "out_per_mtok" in pr):
                    raise ValueError("provider %s model %s: in_per_mtok and out_per_mtok are required" % (name, m))
                if p["kind"] != "stub" and not p.get("local"):  # review G4: dated snapshot ids only, no aliases
                    if not _DATED.search(m):
                        raise ValueError("provider %s model %s is not a dated snapshot id" % (name, m))
                    if frozen is not None and m not in frozen:
                        raise ValueError("provider %s model %s is not in the frozen model list" % (name, m))
                if p.get("local") and not p.get("model_file"):
                    raise ValueError("local provider %s needs model_file (identified by its sha256)" % name)
            q = dict(p)
            if p.get("model_file"):  # a local model is identified by its file hash, recorded on every call
                h = hashlib.sha256()
                with open(p["model_file"], "rb") as f:
                    for b in iter(lambda: f.read(1 << 22), b""):
                        h.update(b)
                q["model_file_sha256"] = h.hexdigest()
                if p.get("model_file_sha256") and p["model_file_sha256"] != q["model_file_sha256"]:
                    raise ValueError("provider %s: model file hash differs from the declared one" % name)
            if p["kind"] == "stub" or p.get("local"):
                q["models"] = {m: dict({"in_per_mtok": 0.0, "out_per_mtok": 0.0}, **pr) for m, pr in p["models"].items()}
            self.providers[name] = q
        self.meter = Meter(budget, logdir)
        self.server_snaps, self.server_calls = {}, {}
        for name, q in sorted(self.providers.items()):
            if q.get("local"):
                self._snap(name, "start")
        self.slots = threading.BoundedSemaphore(int((llm_cfg or {}).get("max_concurrent", 2)))
        self.local_lock = threading.Lock()  # local inference is serialised so its CPU time is attributable
        self.timeout = float((llm_cfg or {}).get("timeout_seconds", 600))
        self.opener = opener or urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context()))
        self.local_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # host loopback: no proxy
        self.sock_path = sock_path
        if os.path.exists(sock_path):
            os.unlink(sock_path)
        self.server = _UnixHTTPServer(sock_path, Handler)
        self.server.gw = self
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @staticmethod
    def _read_pid(pcfg):
        try:
            with open(pcfg["pid_file"]) as f:
                return int(f.read().strip())
        except (KeyError, OSError, ValueError):
            return None

    def _snap(self, name, at):
        q = self.providers[name]
        pid = self._read_pid(q)
        snap = dict(server_identity(pid, q["model_file"]) if pid else {"pid": None}, at=at, provider=name)
        if at == "end":  # an in-place overwrite keeps the inode: re-hash the file the run started with
            try:
                snap["model_file_sha256_now"] = _sha_path(q["model_file"])
            except OSError as e:
                snap["error"] = snap.get("error") or "model file unreadable at end: %s" % e
        self.server_snaps.setdefault(name, []).append(snap)
        with open(os.path.join(self.meter.logdir, "local_servers.jsonl"), "a") as f:
            f.write(json.dumps(snap, sort_keys=True) + "\n")

    def local_server_problems(self):
        """Call after close(): the reasons a decisive run is invalid because of its local servers."""
        out = []
        for name in sorted(self.server_snaps):
            q = self.providers[name]
            for k in ("server_exe_sha256", "server_libs_sha256"):
                if not q.get(k):
                    out.append("local provider %s: no pinned %s" % (name, k))
            out += identity_problems(name, self.server_snaps[name], self.server_calls.get(name, []),
                                     q.get("server_exe_sha256"), q.get("model_file_sha256"), q.get("server_libs_sha256"))
        return out

    def close(self):
        for name, q in sorted(self.providers.items()):
            if q.get("local"):
                self._snap(name, "end")
        self.server.shutdown()
        self.server.server_close()
        try:
            os.unlink(self.sock_path)
        except OSError:
            pass

    def _upstream(self, pcfg, shape, path, body, h):
        headers = {"Content-Type": "application/json"}
        key = os.environ.get(pcfg["key_env"], "") if pcfg.get("key_env") else ""
        if shape == "anthropic":
            headers["anthropic-version"] = ANTHROPIC_VERSION
            if pcfg.get("betas"):  # a fixed, configured set; never the arm's header (review G3)
                headers["anthropic-beta"] = ",".join(pcfg["betas"])
            if key:
                headers["x-api-key"] = key
        elif key:
            headers["Authorization"] = "Bearer " + key
        url = pcfg["base"].rstrip("/") + path
        op = self.local_opener if pcfg.get("local") else self.opener
        return op.open(urllib.request.Request(url, data=body, headers=headers, method="POST"),
                                timeout=self.timeout)

    def call(self, h, name, pcfg, shape, path, req, body, rec):
        t0 = time.time()
        local = bool(pcfg.get("local"))
        pid = None
        if local and pcfg.get("pid_file"):
            try:
                with open(pcfg["pid_file"]) as f:
                    pid = int(f.read().strip())
            except (OSError, ValueError):
                pid = None
        lock = self.local_lock if local else None
        if lock:
            lock.acquire()
        cpu0 = proc_cpu_seconds(pid) if pid else None
        if local:
            rec["server_pid"], rec["server_start_ticks"] = pid, _proc_start_ticks(pid) if pid else None
            self.server_calls.setdefault(name, []).append((pid, rec["server_start_ticks"], rec.get("n")))
        u, model_ret, status, resp_hash, err = _usage_zero(), None, None, None, None
        try:
            if pcfg["kind"] == "stub":
                ctype, out = stub_response(shape, req["model"], req, body)
                status = 200
                h.send_response(200)
                h.send_header("Content-Type", ctype)
                h.send_header("Content-Length", str(len(out)))
                h.end_headers()
                h.wfile.write(out)
                resp_hash = _sha(out)
                self.meter.write_body(rec["n"], "response", out)
                self._parse(shape, req, ctype, out, u, rec)
                model_ret = rec.pop("_model", None)
            else:
                try:
                    resp = self._upstream(pcfg, shape, path, body, h)
                    status = resp.status
                except urllib.error.HTTPError as e:
                    resp, status = e, e.code
                ctype = resp.headers.get("Content-Type", "application/json")
                h.send_response(status)
                h.send_header("Content-Type", ctype)
                h.end_headers()
                hh = hashlib.sha256()
                sse = SSEUsage(shape) if "event-stream" in ctype else None
                whole = b""
                with open(os.path.join(self.meter.logdir, "llm", "%06d.response" % rec["n"]), "wb") as tf:
                    while True:
                        chunk = resp.read1(65536) if hasattr(resp, "read1") else resp.read(65536)
                        if not chunk:
                            break
                        hh.update(chunk)
                        tf.write(chunk)
                        if sse:
                            sse.feed(chunk)
                        else:
                            whole += chunk
                        if err is None:
                            try:
                                h.wfile.write(chunk)
                                h.wfile.flush()
                            except OSError:  # keep reading to the provider's final usage (review G1)
                                err = "arm closed the connection; upstream drained for usage"
                resp_hash = hh.hexdigest()
                if sse:
                    u, model_ret = sse.u, sse.model
                else:
                    self._parse(shape, req, ctype, whole, u, rec)
                    model_ret = rec.pop("_model", None)
        except (OSError, urllib.error.URLError) as e:
            err = "upstream: %s" % e
            if status is None:
                try:
                    h._error(502, "upstream_error", "provider unreachable")
                except OSError:
                    pass
                status = 502
        finally:
            cpu1 = proc_cpu_seconds(pid) if pid else None
            if lock:
                lock.release()
        rec.update(u)
        rec.update({"status": status, "model_returned": model_ret, "response_sha256": resp_hash,
                    "wall_seconds": round(time.time() - t0, 3), "local": local, "counted": True,
                    "usd": price(pcfg, req["model"], u)})
        if pcfg.get("model_file_sha256"):
            rec["model_file_sha256"] = pcfg["model_file_sha256"]
        if local:
            rec["local_cpu_seconds"] = round(cpu1 - cpu0, 3) if cpu0 is not None and cpu1 is not None else None
            rec["compute_note"] = "local provider: usd 0; cost is wall and CPU seconds of inference"
        if err:
            rec["error"] = err
        self.meter.record(rec)

    @staticmethod
    def _parse(shape, req, ctype, out, u, rec):
        if "event-stream" in ctype:
            s = SSEUsage(shape)
            s.feed(out + b"\n")
            u.update(s.u)
            rec["_model"] = s.model
            return
        try:
            obj = json.loads(out or b"{}")
        except ValueError:
            return
        if not isinstance(obj, dict):
            return
        rec["_model"] = obj.get("model")
        (usage_anthropic if shape == "anthropic" else usage_openai)(obj.get("usage"), u)


# ---------------------------------------------------------------- jail-side relay


def relay(port, sock_path, start=True):
    """127.0.0.1:port -> the gateway's Unix socket, byte for byte (runs in the arm's network namespace)."""
    ls = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    ls.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    ls.bind(("127.0.0.1", port))
    ls.listen(64)

    def pipe(a, b):
        try:
            while True:
                d = a.recv(65536)
                if not d:
                    break
                b.sendall(d)
        except OSError:
            pass
        finally:
            try:
                b.shutdown(socket.SHUT_WR)
            except OSError:
                pass

    def serve():
        while True:
            try:
                c, _ = ls.accept()
            except OSError:
                return
            u = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                u.connect(sock_path)
            except OSError:
                c.close()
                continue
            for a, b in ((c, u), (u, c)):
                threading.Thread(target=pipe, args=(a, b), daemon=True).start()

    t = threading.Thread(target=serve, daemon=True)
    if start:
        t.start()  # with start=False the caller starts t (e.g. after a fork); connections queue on ls until then
    return ls, t


def loopback_up():
    """Bring lo up in a fresh network namespace (ioctl; no iproute2 needed)."""
    import fcntl
    import struct
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        ifr = struct.pack("16sH14s", b"lo", 0, b"\0" * 14)
        flags = struct.unpack("16sH", fcntl.ioctl(s, 0x8913, ifr)[:18])[1]  # SIOCGIFFLAGS
        fcntl.ioctl(s, 0x8914, struct.pack("16sH14s", b"lo", flags | 1, b"\0" * 14))  # SIOCSIFFLAGS, IFF_UP
    finally:
        s.close()


# ---------------------------------------------------------------- self-test


def _http(port_or_sock, method, path, body=None, headers=None):
    if isinstance(port_or_sock, int):
        s = socket.create_connection(("127.0.0.1", port_or_sock))
    else:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(port_or_sock)
    b = json.dumps(body).encode() if body is not None else b""
    hd = "".join("%s: %s\r\n" % kv for kv in (headers or {}).items())
    s.sendall(("%s %s HTTP/1.1\r\nHost: x\r\nContent-Length: %d\r\n%s\r\n" % (method, path, len(b), hd)).encode() + b)
    data = b""
    while True:
        d = s.recv(65536)
        if not d:
            break
        data += d
    s.close()
    head, _, rest = data.partition(b"\r\n\r\n")
    return int(head.split()[1]), rest


class _FakeUpstream(http.server.BaseHTTPRequestHandler):
    """An OpenAI-compatible 'local server' for the self-test: echoes usage with cached tokens, streams on request."""
    protocol_version = "HTTP/1.0"

    def log_message(self, *a):
        pass

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.seen.append((self.path, dict(self.headers), req))
        usage = {"prompt_tokens": 100, "completion_tokens": 7, "prompt_tokens_details": {"cached_tokens": 40}}
        if req.get("stream"):
            out = (b"data: " + json.dumps({"model": "local-q4-2026", "choices": [{"delta": {"content": "hi"}}]}).encode()
                   + b"\n\ndata: " + json.dumps({"model": "local-q4-2026", "choices": [],
                                                  "usage": usage if (req.get("stream_options") or {}).get("include_usage")
                                                  else None}).encode() + b"\n\ndata: [DONE]\n\n")
            ctype = "text/event-stream"
        else:
            out = json.dumps({"model": "local-q4-2026", "choices": [{"message": {"content": "hi"}}],
                              "usage": usage}).encode()
            ctype = "application/json"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        for i in range(0, len(out), 17):  # in small pieces, as a stream would arrive
            self.wfile.write(out[i:i + 17])
            self.wfile.flush()
            if req.get("stream"):
                time.sleep(0.01)


def _identity_self_test(d):
    """A fake local server that maps its -m file: clean identity; a file swapped on disk, a restarted server and
    a wrong -m path each make the run invalid."""
    import subprocess
    import tempfile
    model = os.path.join(d, "model.gguf")
    with open(model, "wb") as f:
        f.write(b"GGUF" + b"\0" * 8188)
    # a fake llama-server: a tiny C program, so that its argv has llama-server's shape (python would add its own)
    src, fake = os.path.join(d, "fake.c"), os.path.join(d, "fake-llama-server")
    with open(src, "w") as f:
        f.write("#include <fcntl.h>\n#include <stdio.h>\n#include <sys/mman.h>\n#include <unistd.h>\n"
                "int main(int c,char**v){int fd=open(v[2],O_RDONLY);if(fd<0)return 1;"
                "void*m=mmap(0,8192,PROT_READ,MAP_PRIVATE,fd,0);if(m==MAP_FAILED)return 1;"
                "puts(\"up\");fflush(stdout);sleep(60);return 0;}\n")
    subprocess.run(["cc", "-O0", "-o", fake, src], check=True)
    pidf = os.path.join(d, "srv.pid")
    exe_pin = [_sha_path(fake)]
    libs_pin = [None]  # set from the first clean snapshot below

    def start(path, extra=(), env=None):
        pr = subprocess.Popen([fake, "-m", path, "--host", "127.0.0.1", "--jinja"] + list(extra), stdout=subprocess.PIPE,
                              env=dict({"PATH": "/usr/bin:/bin", "GGML_SCHED_DEBUG": "0"}, **(env or {})))
        assert pr.stdout.readline().strip() == b"up"
        with open(pidf, "w") as f:
            f.write(str(pr.pid))
        return pr

    def gwy(tag):
        cfg = {"providers": {"loc": {"kind": "openai", "local": True, "base": "http://127.0.0.1:9", "pid_file": pidf,
                                     "model_file": model, "models": {"x": {}}, "server_exe_sha256": exe_pin[0],
                                     "server_libs_sha256": libs_pin[0]}}}
        return Gateway(os.path.join(d, tag + ".sock"), cfg, {}, os.path.join(d, tag))

    pr = start(model)
    g = gwy("id-ok")
    g.close()
    libs_pin[0] = g.server_snaps["loc"][0]["libs_sha256"]
    assert any(p.endswith("libc.so.6") for p, _ in g.server_snaps["loc"][0]["libs"])
    assert g.local_server_problems() == ["local provider loc: no pinned server_libs_sha256"], g.local_server_problems()
    g = gwy("id-ok2")
    g.close()
    assert g.local_server_problems() == [], g.local_server_problems()
    snap = g.server_snaps["loc"][0]
    assert snap["model_arg_matches"] and snap["model_inode_mapped"] and snap["exe_sha256"] and snap["start_ticks"]
    assert os.path.exists(os.path.join(d, "id-ok", "local_servers.jsonl"))
    # the file on disk is swapped after the server loaded it: the hash at start is of the new file, the server maps the old
    g = gwy("id-swap")
    os.rename(model, model + ".old")
    with open(model, "wb") as f:
        f.write(b"GGUF" + b"\1" * 8188)
    g.close()
    assert any("does not map" in x for x in g.local_server_problems()), g.local_server_problems()
    pr.kill(); pr.wait()
    # a restart between start and end
    pr = start(model)
    g = gwy("id-restart")
    pr.kill(); pr.wait()
    pr = start(model)
    g.close()
    assert any("changed between start" in x for x in g.local_server_problems()), g.local_server_problems()
    pr.kill(); pr.wait()
    # the server was started on another file
    other = os.path.join(d, "other.gguf")
    with open(other, "wb") as f:
        f.write(b"GGUF" + b"\2" * 8188)
    pr = start(other)
    g = gwy("id-other")
    g.close()
    probs = g.local_server_problems()
    assert any("-m path" in x for x in probs) and any("does not map" in x for x in probs), probs
    pr.kill(); pr.wait()
    # residuals: an in-place overwrite (same inode), a disallowed flag, an unpinned executable
    pr = start(model)
    g = gwy("id-inplace")
    with open(model, "r+b") as f:
        f.seek(100)
        f.write(b"X")
    g.close()
    assert any("changed in place" in x for x in g.local_server_problems()), g.local_server_problems()
    pr.kill(); pr.wait()
    pr = start(model, ["--lora", model])
    g = gwy("id-lora")
    g.close()
    assert any("allowlist: --lora" in x for x in g.local_server_problems()), g.local_server_problems()
    pr.kill(); pr.wait()
    pr = start(model, ["--host", "0.0.0.0"])
    g = gwy("id-host")
    g.close()
    assert any("--host 0.0.0.0" in x for x in g.local_server_problems()), g.local_server_problems()
    pr.kill(); pr.wait()
    pr = start(model)
    exe_pin[0] = "0" * 64
    g = gwy("id-exe")
    g.close()
    assert any("not the pinned build" in x for x in g.local_server_problems()), g.local_server_problems()
    pr.kill(); pr.wait()
    # a model-altering flag passed through the environment, which the argv check cannot see
    exe_pin[0] = _sha_path(fake)
    pr = start(model, env={"LLAMA_ARG_LORA": model})
    g = gwy("id-env")
    g.close()
    assert any("environment sets LLAMA_ARG_LORA" in x for x in g.local_server_problems()), g.local_server_problems()
    assert g.server_snaps["loc"][0]["env"]["GGML_SCHED_DEBUG"] == "0"
    pr.kill(); pr.wait()
    # LD_PRELOAD of a library copied outside the allowed directories; a different library set
    libc = [p for p, _ in g.server_snaps["loc"][0]["libs"] if p.endswith("libc.so.6")][0]
    pre = os.path.join(tempfile.mkdtemp(prefix="gw-pre-"), "libpre.so")  # outside the fake's build dir d
    with open(libc, "rb") as a, open(pre, "wb") as b:
        b.write(a.read())
    pr = start(model, env={"LD_PRELOAD": pre})
    g = gwy("id-preload")
    g.close()
    probs = g.local_server_problems()
    assert any("environment sets LD_PRELOAD" in x for x in probs) and any("outside the build" in x for x in probs), probs
    pr.kill(); pr.wait()
    libs_pin[0] = "0" * 64
    pr = start(model)
    g = gwy("id-libs")
    g.close()
    assert any("not the pinned set" in x for x in g.local_server_problems()), g.local_server_problems()
    pr.kill(); pr.wait()
    # no pid file at all
    os.unlink(pidf)
    g = gwy("id-nopid")
    g.close()
    assert any("no server identity" in x for x in g.local_server_problems())


def self_test():
    import tempfile
    d = tempfile.mkdtemp(prefix="gw-test-")
    up = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _FakeUpstream)
    up.seen = []
    threading.Thread(target=up.serve_forever, daemon=True).start()
    with open(os.path.join(d, "pid"), "w") as f:
        f.write(str(os.getpid()))
    os.environ["GW_TEST_KEY"] = "secret-test-key"
    cfg = {"providers": {
        "stub-a": {"kind": "stub", "shape": "anthropic", "models": {"model-a": {"in_per_mtok": 3.0, "out_per_mtok": 15.0}}},
        "stub-o": {"kind": "stub", "shape": "openai", "models": {"model-o": {"in_per_mtok": 1.0, "out_per_mtok": 2.0}}},
        "local": {"kind": "openai", "local": True, "base": "http://127.0.0.1:%d" % up.server_address[1],
                  "key_env": "GW_TEST_KEY", "pid_file": os.path.join(d, "pid"), "models": {"llama-local": {}},
                  "model_file": os.path.join(d, "pid")}}}
    g = Gateway(os.path.join(d, "gw.sock"), cfg, {"tokens": 10 ** 9, "usd": 1.0}, d)
    # the relay on an ephemeral port
    rs = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    rs.bind(("127.0.0.1", 0))
    port = rs.getsockname()[1]
    rs.close()
    ls, _ = relay(port, g.sock_path)
    msg = {"model": "model-a", "max_tokens": 10, "messages": [{"role": "user", "content": "x"}],
           "tools": [{"name": "t", "input_schema": {"type": "object"}}]}
    st, out = _http(port, "POST", "/stub-a/v1/messages", msg, {"anthropic-version": ANTHROPIC_VERSION})
    assert st == 200 and json.loads(out)["usage"]["output_tokens"] == 8, (st, out)
    st, out = _http(port, "POST", "/stub-a/v1/messages", dict(msg, stream=True))
    assert st == 200 and b"message_delta" in out
    st, out = _http(port, "POST", "/stub-o/v1/chat/completions", {"model": "model-o", "stream": True, "messages": []})
    assert st == 200 and b'"usage"' in out, out  # include_usage injected
    st, out = _http(port, "POST", "/stub-o/v1/messages", {"model": "model-o"})
    assert st == 404  # wrong API for the provider
    st, out = _http(port, "POST", "/stub-a/v1/messages", {"model": "unpriced"})
    assert st == 400
    st, out = _http(port, "GET", "/stub-o/v1/models")
    assert st == 200 and json.loads(out)["data"][0]["id"] == "model-o"
    # local OpenAI-compatible server: key passed upstream, never to the arm; usage parsed in both modes
    st, out = _http(port, "POST", "/local/v1/chat/completions", {"model": "llama-local", "messages": []})
    assert st == 200 and b"secret" not in out
    st, out = _http(port, "POST", "/local/v1/chat/completions", {"model": "llama-local", "stream": True, "messages": []})
    assert st == 200 and b"[DONE]" in out, out
    assert up.seen[0][1].get("Authorization") == "Bearer secret-test-key"
    assert up.seen[1][2]["stream_options"]["include_usage"] is True
    recs = [json.loads(x) for x in open(os.path.join(d, "llm_calls.jsonl"))]
    counted = [r for r in recs if r["counted"]]
    assert len(counted) == 5 and len(recs) == 7, len(recs)
    a = counted[0]
    tin = int(math.ceil(len(json.dumps(msg).encode()) / 4.0))
    assert a["input_tokens"] == tin and a["output_tokens"] == 8 and a["model_returned"] == "model-a-stub-20261129"
    assert abs(a["usd"] - (tin * 3.0 + 8 * 15.0) * 1e-6) < 1e-12
    assert counted[1]["stream"] and counted[1]["output_tokens"] == 8 and counted[1]["input_tokens"] == counted[1]["input_tokens"]
    for loc in counted[3:]:
        assert loc["local"] and loc["usd"] == 0 and loc["input_tokens"] == 100 and loc["cached_input_tokens"] == 40
        assert loc["output_tokens"] == 7 and loc["model_returned"] == "local-q4-2026"
        assert loc["local_cpu_seconds"] is not None and loc["compute_note"]
        assert loc["model_file_sha256"] == _sha(str(os.getpid()).encode())
    for r in counted:
        body = open(os.path.join(d, "llm", "%06d.response" % r["n"]), "rb").read()
        assert _sha(body) == r["response_sha256"]
    assert b"secret-test-key" not in b"".join(open(os.path.join(d, "llm", f), "rb").read() for f in os.listdir(os.path.join(d, "llm")))
    # budget: a usd cap that is already reached refuses the next call with 429
    g.meter.budget["usd"] = 0.0
    st, out = _http(port, "POST", "/stub-a/v1/messages", msg)
    assert st == 429 and json.loads(out)["error"]["type"] == "budget_exhausted"
    s = g.meter.summary()
    assert s["calls"] == 5 and s["refused"] == 3 and s["by_provider"]["local"]["usd"] == 0, s
    g.meter.budget["usd"] = 1.0
    # G1: the arm hangs up after the first bytes of a stream; the gateway drains upstream and still meters the usage
    c = socket.create_connection(("127.0.0.1", port))
    b = json.dumps({"model": "llama-local", "stream": True, "messages": []}).encode()
    c.sendall(("POST /local/v1/chat/completions HTTP/1.1\r\nHost: x\r\nContent-Length: %d\r\n\r\n" % len(b)).encode() + b)
    c.recv(10)
    c.close()
    time.sleep(1.0)
    last = [json.loads(x) for x in open(os.path.join(d, "llm_calls.jsonl"))][-1]
    assert last["counted"] and last["output_tokens"] == 7 and last["input_tokens"] == 100, last
    # G3: provider-side tools, MCP connectors, unknown fields and n > 1 are refused before anything is sent
    for bad in ({"model": "model-a", "max_tokens": 5, "messages": [], "mcp_servers": [{"url": "https://x"}]},
                {"model": "model-a", "max_tokens": 5, "messages": [], "tools": [{"type": "web_search_20250305", "name": "w"}]},
                {"model": "model-a", "messages": []}):
        st, out = _http(port, "POST", "/stub-a/v1/messages", bad)
        assert st == 400, (bad, out)
    st, out = _http(port, "POST", "/stub-o/v1/chat/completions", {"model": "model-o", "messages": [], "n": 2})
    assert st == 400
    # G3, content: url and file_id sources make the provider fetch for the arm; only inline data passes
    url_img = {"type": "image", "source": {"type": "url", "url": "https://example.invalid/x.png"}}
    file_doc = {"type": "document", "source": {"type": "file", "file_id": "file_1"}}
    url_doc = {"type": "document", "source": {"type": "url", "url": "https://example.invalid/x.pdf"}}
    for blk in (url_img, file_doc, url_doc):
        st, out = _http(port, "POST", "/stub-a/v1/messages", {"model": "model-a", "max_tokens": 5,
                                                                 "messages": [{"role": "user", "content": [blk]}]})
        assert st == 400, (blk, out)
    st, out = _http(port, "POST", "/stub-a/v1/messages", {"model": "model-a", "max_tokens": 5, "messages": [
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t", "content": [url_img]}]}]})
    assert st == 400  # nested in a tool result
    st, out = _http(port, "POST", "/stub-o/v1/chat/completions", {"model": "model-o", "messages": [
        {"role": "user", "content": [{"type": "image_url", "image_url": {"url": "http://example.invalid/x.png"}}]}]})
    assert st == 400
    ok_img = {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "iVBORw0KGgo="}}
    st, out = _http(port, "POST", "/stub-a/v1/messages", {"model": "model-a", "max_tokens": 5,
                                                             "messages": [{"role": "user", "content": [ok_img, {"type": "text", "text": "x"}]}]})
    assert st == 200
    st, out = _http(port, "POST", "/stub-o/v1/chat/completions", {"model": "model-o", "messages": [
        {"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/png;base64,iVBORw0KGgo="}}]}]})
    assert st == 200
    assert check_request("openai", {"model": "m", "messages": [], "tools": [{"type": "function", "function": {}}]}, 100)[0] is None
    # oversized or malformed Content-Length
    s2 = socket.create_connection(("127.0.0.1", port))
    s2.sendall(b"POST /stub-a/v1/messages HTTP/1.1\r\nHost: x\r\nContent-Length: abc\r\n\r\n")
    assert b" 400 " in s2.recv(200)
    s2.close()
    # G2: admission reserves the worst case, so concurrent calls cannot jointly cross the cap
    m = Meter({"tokens": 1000}, d)
    assert m.reserve(600, 0) is None and m.reserve(600, 0) == "tokens"
    m.release(600, 0)
    assert m.reserve(600, 0) is None
    # G4: hosted models must be dated snapshot ids; a local provider must name its model file
    for bad_cfg in ({"providers": {"h": {"kind": "anthropic", "base": "https://x", "models": {"some-alias": {"in_per_mtok": 1, "out_per_mtok": 1}}}}},
                    {"providers": {"l": {"kind": "openai", "local": True, "base": "http://127.0.0.1:1", "models": {"m": {}}}}}):
        try:
            Gateway(os.path.join(d, "bad.sock"), bad_cfg, {}, d)
            raise AssertionError("accepted %r" % bad_cfg)
        except ValueError:
            pass
    ok = Gateway(os.path.join(d, "ok.sock"), {"frozen_models": ["m-20251001"], "providers": {"h": {"kind": "anthropic", "base": "https://x",
                 "models": {"m-20251001": {"in_per_mtok": 1, "out_per_mtok": 1}}}}}, {}, d)
    ok.close()
    ls.close()
    g.close()
    up.shutdown()
    _identity_self_test(d)
    print("llm gateway self-test: ok (metered calls on 3 providers, refusals, stream and non-stream, local provider, "
          "server identity, "
          "drained disconnect, request allowlist, reservations, dated ids)")
    return 0


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    if len(sys.argv) == 4 and sys.argv[1] == "--server-identity":  # PID_FILE MODEL_FILE: the values to pin
        with open(sys.argv[2]) as f:
            ident = server_identity(int(f.read().strip()), sys.argv[3])
        print(json.dumps({k: ident.get(k) for k in ("exe", "exe_sha256", "libs", "libs_sha256", "libs_disallowed",
                                                    "argv_disallowed", "env", "env_disallowed", "model_arg_matches",
                                                    "model_inode_mapped", "error")}, indent=1, sort_keys=True))
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
