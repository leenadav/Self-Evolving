# Tagger v2: freeze record (falsifier, follow-up to #111)

| Item | sha256 |
|---|---|
| `tagger_v2.py` | `fb8a0f171103f28eafe8c2c3b505130af6bc0ccb1b6d1aa4b02606cf256c27f8` |
| `space.json` (unchanged, checked by the tagger) | `1e6bee8068baf3d064455ffcc770bf094cdf1543576fc0efbb5c4f7b8c35731a` |
| `tagger.py` (v1) | `a20160e4...e801`: **superseded**; it tags a non-canonical in-space text to `[]`, a silent drop |

**Decision: exact bytes are canonical.** The proposer sends text without a newline, the harness stores it exactly as sent, and
`space.json` holds no whitespace variants, so the one form is the exact member. The tagger does not repair the text (repairing would
make two texts one candidate and the gate, the log and the hash would no longer agree on what was proposed). Instead:
- exact member: its tags, exit 0;
- not a member and not a near-miss: `[]`, exit 0 (outside the space: the cycle-1 events all land here);
- equal to a member after strip and whitespace collapsing (trailing newline, CRLF, leading or doubled space): **exit 3**, nothing on
  stdout. The harness records it as `tag_error` (it already does for any non-zero exit), never as an untagged in-space candidate.

`python3 -B -I tagger_v2.py --self-test` gives `tagger_v2 self-test: ok (2613 candidates)`.

**Two follow-ups outside my lane, both needed for "an in-space candidate that gets no tag is an error":**
1. **Converter.** `k_to_prior.check_records` ignores `tag_error`: I fed it a record with `tag_error: "tagger failed"` and a trailing-newline
   in-space text, and it counted the record as outside the space and went on. It must refuse any record whose `tag_error` is not null, and
   independently compare `strip()`-normalised texts against the space (an in-space text that is not byte-equal is an error).
2. **Harness (optional, stronger).** A run in which any record has a `tag_error` should be flagged in `summary.json`, and the config should
   point `tagger_file` and `tagger_cmd` at `tagger_v2.py` with sha256 `fb8a0f17...c27f8`.
Never edited after this record: a change is a new version and a new record. Custody: `convention only`.
