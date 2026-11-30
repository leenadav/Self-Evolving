# E-CUM accept log and K-builder (R&D, PREREG_E_CUM §3 and §4)

| File | Role |
|---|---|
| `accept_log.py` | The harness's log (MF1, MF2, E3a): one canonical JSON line per dev-verified accept, hash-chained and HMAC-keyed. `append()` is the only writer, and `verify()` stops at the first broken link |
| `k_builder.py` | The store at the start of cycle j, as a pure function of one arm's log prefix (cycles < j) (MF3), capped at 256 KiB by a frozen eviction rule. Also the SHUFFLED placebo store. It is self-contained, so the CF's audit can copy it alone into a clean jail and run it keyless with `--log LOG --out OUT` |
| `audit_input.py` | Writes `AUDIT_INPUT.json` (`ecum-audit-input/1`) for the CF's `ecum_audit_cf.py` (2a6d7cd9…): frozen hashes, arms, K-builder argv, stores per arm and cycle, and canaries |
| `K_SCHEMA.txt` | The sha256 of the K-builder's schema (`k_builder.py --schema`) |

**One log per (chain, arm)**, so each cycle's store comes from a prefix of it, and every entry carries its arm's id
(audit point 8).

**Log entry:** seq, prev, cycle, task, arm, T-space template id, the accepted candidate's text and sha256, and the
harness's accept record (public pre-check, build and tests, with `dev_gate: "accept"`), plus `dev_verified: true` and
the mac.
- An entry that is not a dev accept is refused on write and on verify (MF2).
- So is any field named like a gate word or a hidden result, at any depth (E3a).
- Tampering is detected by verify: an edited, re-signed, dropped, reordered, non-canonical or truncated line, or a
  wrong key.

**Store representation `kentries/1`.** This is representation 1 of the 3 that the pilot compares.
- It holds one entry per accept: the applicability features (shape key, edit kind) and the content features (value
  rule, offset), parsed from the template id and the candidate text.
- It also holds the derived factorised counts P(template) · P(vrule | shape) · P(off).
- The site is task-specific and is not stored.
- SHUFFLED permutes the shape key across entries with a committed seed. That keeps the marginals of kind, vrule and
  offset and changes the joint.

**What the builder reads:** the log and the key only, with no clock or environment. So a rebuild from a copy in a
clean directory is byte-identical, and the self-test checks this.

**Custody**, which is the key holder's to run and not this code's:
- the key file in the harness uid only;
- the arm's store mounted read-only, tested by a write that must fail;
- the binding test before each batch.

Self-tests: `python3 -B accept_log.py --self-test` and `python3 -B k_builder.py --self-test`.

**Dry run of the CF audit** (`ecum_audit_cf.py` 2a6d7cd9…, synthetic chain: 2 arms × 3 cycles × 3 accepts, 6 stores,
9 canaries):
- points 3, 4, 5, 8 and 9 all pass, `all_ok: true`;
- a store whose log copy was edited after the fact fails point 3, because the builder refuses the broken chain.

**Dry run of audit v2** (`ecum_audit_cf.py` 68f0b086…, synthetic chain: SELF and SHUFFLED × cycles 2 to 4, 6
stores, the SHUFFLED stores shuffled with their own seed): `all_ok: true`. On point 3, 6 stores were checked, with 0
mismatches, 0 prefix-inconsistent copies and 0 entry-cycle violations. On point 8, 6 stores were checked, with 0
mismatches. `add_store` takes the received sha as a required argument, writes `shuffle_seed` for SHUFFLED, and
refuses a log copy that does not extend the previous cycle's copy.
