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
| adapter.format.menu / adapter.format.adapter / adapter.format.config | the field's own modules (config holds data only) |

Refused anywhere in an adapter: any other import; `getattr`, `setattr`, `delattr`, `globals`, `locals`, `vars`, `__builtins__`, `__dict__`, `__class__`, `__subclasses__`; `open()` anywhere except inside `read_item` with mode 'rb' (the checker binary is started with subprocess.Popen, never opened); any function or class whose name contains search, fit, score, threshold, retry, learn, guess, propose, prune or tune; `exec`, `eval`, `compile`, `__import__`, `importlib`; zipfile, tarfile, wave, mimetypes, email, plistlib, gzip, lzma, bz2, json, pickle, struct (it parses fields); sklearn, numpy; sklearn text. The test plants 15 bad adapters (imports, getattr tricks, open outside read_item, builtins lookups, banned function names) and requires each to fail.
The adapter may not import a learner or any other core module. `adapter/protocol` predates the unified engine and joins this test in step 2.
`mutate` (12 generic byte changes, SUPPLIED, for byte items) stays in the adapter (CF ruling, 18:42Z: moving it would change the core sha and the replay needs the same function for training and test copies). **Obligation for any new-field test of a byte field: the test-copy maker is separate, fixed in that field's prereg or owned by another lane, and shares no code with the training makers.**
