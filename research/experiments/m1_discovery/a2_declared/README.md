# D0 declared set for the E0 rule (prereg rev 7, section 8.3)

Extracted read-only from protocol-detector commit 352b00cce317ec513494ce4ce0e93fc25643ba63 (D0) with `git grep` and
`git show`; nothing was checked out or run.

- `unsupported_sites.jsonl`: every `parsing.Unsupported(...)` call in non-test, non-vendor, non-testdata Go source
  (209 sites), one `{site, file, line, literal, expr}` per line, sorted by file and line. `literal` is the reason
  string when the argument is a string literal (208 sites); otherwise `literal` is null and `expr` holds the
  argument expression (1 site, `framed/ics.go:381`).
- `no_dispatch_reasons.json`: the two no-dispatch reason strings of `go/internal/appid/unknown.go:14` (status `unknown`).
- `requires_hint_flags.json`: the `family` and `requires_hint` flag of all 88 entries of
  `go/internal/serve/catalog.json` (9 with `requires_hint: true`).

These are the declared set of D0. For a knocked-out tree, the declared set is this set minus what the protocol
falsifier's scrub removed. The scrub never adds a site or a flag.
