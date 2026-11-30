# E-CUM accept log and K-builder (R&D, PREREG_E_CUM §3 and §4)

| File | Role |
|---|---|
| `accept_log.py` | The harness's log (MF1, MF2, E3a): one canonical JSON line per dev-verified accept, hash-chained and HMAC-keyed. `append()` is the only writer, and `verify()` stops at the first broken link |
| `k_builder.py` | The store at the start of cycle j, as a pure function of one arm's log prefix (cycles < j) (MF3), capped at 256 KiB by a frozen eviction rule. Also the SHUFFLED placebo store. It is self-contained, so the CF's audit can copy it alone into a clean jail and run it keyless with `--log LOG --out OUT` |
| `audit_input.py` | Writes `AUDIT_INPUT.json` (`ecum-audit-input/1`) for the CF's `ecum_audit_cf.py` (2a6d7cd9…): frozen hashes, arms, K-builder argv, stores per arm and cycle, and canaries |
| `K_SCHEMA.txt` | The sha256 of the K-builder's schema (`k_builder.py --schema`) |
| `kjoint_builder.py` | Representation 2, `kjoint/1`: a joint recipe table P(kind, vrule \| key) with an explicit applicability test per key (n_k ≥ 2 and coverage of the task's recipes ≥ 1/2), backing off to the factorised form otherwise (the #248 result). Self-contained like `k_builder.py`; its log checks are k_builder's verbatim, and its self-test fails on drift. Schema sha256 50e1077d… |
| `representations.py` | The interface every store representation meets (build, shuffle, marginals, store_order, n_entries, schema hash) and its conformance check `--check NAME`. Registered: `kentries/1`, `kjoint/1`, `plib/1` (the math lane's `plib.py`) |
| `null_store.py` | The null-store test per representation (PREREG_E_CUM §7): SELF with an empty store equals FRESH byte for byte on 30 dev tasks |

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

Self-tests: `python3 -B accept_log.py --self-test`, `python3 -B k_builder.py --self-test`, `python3 -B kjoint_builder.py --self-test`, `python3 -B representations.py --self-test` and `python3 -B null_store.py --self-test`.

**Dry run of the CF audit** (`ecum_audit_cf.py` 2a6d7cd9…, synthetic chain: 2 arms × 3 cycles × 3 accepts, 6 stores,
9 canaries):
- points 3, 4, 5, 8 and 9 all pass, `all_ok: true`;
- a store whose log copy was edited after the fact fails point 3, because the builder refuses the broken chain.

**Dry run of audit v2** (`ecum_audit_cf.py` 68f0b086…, synthetic chain: SELF and SHUFFLED × cycles 2 to 4, 6
stores, the SHUFFLED stores shuffled with their own seed): `all_ok: true`. On point 3, 6 stores were checked, with 0
mismatches, 0 prefix-inconsistent copies and 0 entry-cycle violations. On point 8, 6 stores were checked, with 0
mismatches. `add_store` takes the received sha as a required argument, writes `shuffle_seed` for SHUFFLED, and
refuses a log copy that does not extend the previous cycle's copy.

## The chain harness (`harness.py`, `solver.py`, `harm_stop.py`)

The key holder runs `harness.py --spec CHAIN.json --key KEY --out DIR` in its own container, once per chain. The
spec (`ecum-chain/1`) is the key holder's committed chain assembly: cycles of task ids, each task's public directory,
its engine family and `later_stage_files`, the cap Q, the arms, and the shuffle and harm-stop seeds. It may also give
the unrelated SELF log for IRRELEVANT, the ORACLE store files, and the arm trees, uids and `setpriv` prefixes.

- **The solver** (`solver.py`) is the same code for every arm. It holds the T-space candidates in COLD order, the
  store-first interleave (`interleave.arm_order`) and the public dev gate, which checks every training probe. The
  arm reads only the workspace and the store. **One query is one candidate position**, so cost_SELF ≤ 2 · cost_FRESH
  holds exactly. FRESH has empty store bytes, which gives COLD exactly.
- **The stores per cycle j**:
  - FRESH: empty.
  - SELF: `build(prefix of its own log, cycles < j)`.
  - SHUFFLED: `shuffle(SELF's store, "<seed>:c<j>")`.
  - IRRELEVANT: built from the unrelated log's prefix of cycles < j, truncated to SELF's entry count, so the copies
    stay byte prefixes of one another.
  - ORACLE: the key holder's file.
- **The hand-over sha** is measured on the bytes read back from the 0444 store file before the arm starts. That
  value goes into the rows, the run log and the audit input.
- **Each task** gets a fresh workspace holding only the public files. The harness records the start listing, writes
  the canary, runs the arm (with the arm's `setpriv` prefix), and then re-checks the result: the dev gate on the
  accept, and with `verify_cost` the cost is recomputed. A mismatch makes the run invalid.
- **The harm stop** (`harm_stop.py`) runs after all arms finish cycle j ≥ 2. It reads the uncharged costs of SELF and
  FRESH. Breaches are counted in integers (self > 2 · fresh), and when there is none the bit is False without a
  bootstrap. Otherwise it takes the family bootstrap with 10,000 resamples and fires at a plain-percentile lower
  bound > 1. When it fires, SELF's store is empty from cycle j + 1 on.
- **Outputs**:
  - `rows.jsonl` (the scorer's input);
  - `run_log.jsonl`, HMAC-chained: hand-over shas, K-builder CPU seconds, task results, harm-stop bits;
  - the SELF accept log;
  - `AUDIT_INPUT.json`;
  - `SEAL.json`: code hashes, spec hash, run-log head, the **HMAC verify record of each full accept log**, the harm
    stop, and the audit-input sha.
- **Dev only**: `--demo-spec` builds a spec from the public demo pool, with cycle j holding stage j of N of T's demo
  chains, family = T's chain id, and later_stage_files from the same chain's later stages.
