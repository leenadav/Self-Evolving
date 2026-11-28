# expvariant: black-box runner for the frozen variants

One static binary (`build/expvariant-linux-amd64`, sha256 in `FREEZE_MANIFEST.json`), offline, deterministic, single pass. It reads messages, never labels, and does not echo message bytes.

```
expvariant specc --desc description.json --train negatives.jsonl --out compiled.json     # prints desc, training and compiled sha256
expvariant run --variant C-W320 --compiled compiled.json --in messages.jsonl --out results.jsonl --seg whole
```
Variants: `A`, `B-T0..B-T4`, `B-U0..B-U2`, `C-W64`, `C-W128`, `C-W320`, `C-W1000`, `D`, `NEG` (negative control). Segmentation: `whole` (primary: one Feed then End; UDP is one datagram), `1`, `7`, `rand:<seed>`.

**Input** (jsonl): `{"id","unit","transport":"tcp|udp","direction","hex"}`; ids and units are opaque. Training negatives: `{"unit","transport","direction","hex"}`; units split into S (nulls) and V (empirical gate) by the frozen partition.

**Description** (json, see `dev_example/desc.json`, a dev example I wrote myself, not a falsifier description): `protocols[].messages[].fields[]` with kinds `const`, `any` (gap), `mask`, `range`, `enum` (at most 16 values), `length_of` (field + c = message length), `window` (3 to 6 byte literal in [a,b], b-a at most 256). `width` is 1, 2 or 4, `endian` is `be` or `le`, offsets default to the end of the previous field, `from_end` counts from the end, `message_length` is an int or [lo,hi], enforced only when `length_is_observable` is true. Anything outside this is refused (`unsupported`), never guessed.

**Output** (jsonl): a header (build sha256, specc version, description, training and compiled hashes, variant, segmentation, flag state, and what the gate loaded or refused per rule with theta), one line per message (`auth` = the authoritative verdict; `exp` = result match, no_match or abstain, matches with rule_id, protocol_id, bits_robust, theta, abstain_reason, decision_offset, work_used), and a summary line (CPU total, ExpRetainedBytes p50, p99 and max, peak shadow bytes).

Exit code 2 and a message on stderr on any bad input; nothing is written to stdout except the specc hashes.
