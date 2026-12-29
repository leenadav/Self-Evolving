# Adapter import allowlist (rev 1.2 point 2, rev 1.4 U5)

Enforced by `tests/test_unified_adapter.py` (AST check on every file under `adapter/<field>/` for the fields in UNIFIED_FIELDS; the CF runs it).
An adapter holds only: reading an item, checker calls, copy makers, and rule-kind definitions as pure functions with an origin line. Not allowed: search, fitting, scoring, thresholds chosen from data, retries.

| module | allowed use |
|---|---|
| hashlib | sha256 |
| os | environ |
| resource | setrlimit, RLIMIT_AS |
| subprocess | Popen, PIPE, DEVNULL (to start the checker binary) |
| zlib | crc32, adler32 (rule-kind functions only; no decompression) |
| core.questions | Checker, SilentChecker |
| adapter.format.menu / adapter.format.adapter | the field's own modules |

Refused anywhere in an adapter: any other import; `exec`, `eval`, `compile`, `__import__`, `importlib`; zipfile, tarfile, wave, mimetypes, email, plistlib, gzip, lzma, bz2, json, pickle, struct (it parses fields); sklearn, numpy; names such as `def fit`, `def guess`, `def propose`, `def learn`, `def prune`.
The adapter may not import a learner or any other core module. `adapter/protocol` predates the unified engine and joins this test in step 2.
Known gap, for the PI: the copy maker `mutate` (12 generic byte changes) lives in the adapter as allowed item (c). Rev 1.4 U2 says generic makers live in the core; a byte-level maker is generic only for byte fields. I left it in the adapter; it can move to a core module `copymakers` if the CF rules that U2 requires it.
