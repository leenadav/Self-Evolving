# MF3 statement: what the integration engineer saw of T

Date: 2026-11-30, written 07:57 UTC. Author: the integration engineer thread (E-CUM components).
Its sha256 is in `MF3_STATEMENT.sha256`.

## What I saw

1. **The public demo pool**, `/mnt/project-files/t_public/`: `engine.py`, the training and holdout probes,
   `INTERFACE_PUBLIC.md` and its MANIFEST (`1e598536…`). I used it for grammar rev 1.
2. **The M3 dev tasks** (public, development only).
3. **Aggregate in-space counts of the sealed pools, as published in PREREG_E_CUM rev 4 (PR #214).** I read them at
   about 07:50 UTC on 30 Nov, after the K-builder's schema existed. The counts are 65, 63 and 60 (23/23/14),
   62 (28/22/12), L4 0, and 250/640.

## What I did not see

- No task, task id, probe, engine file or per-task figure from any sealed pool.
- Nothing in `task_source_sealed_7c3e/`, `m5_selection_sealed_2b9d/` or `baseline_prompts_fadbd58b34ae/`. I never
  read any of them.
- No `oracle.py`, `claims.json` or `INDEX.json` of T, no `*.hidden` file, no verifier or scoring code and no key.

## The schema is independent of the pool counts

No key, field or limit of the E-CUM log schema (`ecum-accept/1`), of the store schema (`ecum-kstore/2`) or of the
interleave exists because of a pool count. There is no L4 or stage field. The limits are fixed constants that do
not depend on any pool: `S_MAX` = 256 KiB with the oldest entries evicted first, and `W` = 1/2.

## Hashes

| Item | Hash |
|---|---|
| K-builder schema (`k_builder.py --schema`) | `2ed0ba9cb9b5c95849a902a6fc7fa9322b94537c24ab24072a215a3c4ea4c0bc` |
| `k_builder.py` | `3e6b0a65e666ba39712af9483c89656bb88454ff2adfd3b26a981a43fe8b1ec6` (amended; see below) |
| `interleave.py` | `6a0f711cd97516b6edfa32e59816c5f30cf86af1859dd1903f9c6bc77bf381df` (amended; see below) |

The schema hash `2ed0ba9c…` supersedes `28d07907…`. Only the input description and the schema label changed, to
match the contract falsifier's audit interface (`ecum_audit_cf.py`, schema `ecum-audit-input/1`). No rule for
counting or keeping entries changed. The two canonical SCHEMA lines, as `k_builder.py --schema` prints them, are
below. The first is from commit `d4a5289` (the first E-CUM commit, `k_builder.py` there run beside its
`accept_log.py`). The only differences are the `"input"` key, which is new, and the label `ecum-kstore/1` →
`ecum-kstore/2`.

```
28d079076aded97ee54c9377c7844d54002368d3cd5731b4939b578bf2b234cb
{"alpha":1.0,"entry_fields":["seq","cycle","key","kind","vrule","off"],"eviction":"drop the lowest seq first until the canonical bytes fit","factorisation":"P(template) * P(vrule | shape) * P(off)","log_schema":"ecum-accept/1","representation":"kentries/1","s_max_bytes":262144,"schema":"ecum-kstore/1"}

2ed0ba9cb9b5c95849a902a6fc7fa9322b94537c24ab24072a215a3c4ea4c0bc
{"alpha":1.0,"entry_fields":["seq","cycle","key","kind","vrule","off"],"eviction":"drop the lowest seq first until the canonical bytes fit","factorisation":"P(template) * P(vrule | shape) * P(off)","input":"one arm's log prefix","log_schema":"ecum-accept/1","representation":"kentries/1","s_max_bytes":262144,"schema":"ecum-kstore/2"}
```

28d07907 was never used for any run or store.

## Amendment, 30 Nov 08:50 UTC: the interleave hash

The interleave changed after this statement was written, and nothing in it touched T. The first change came from the
baselines author's guard audit (#261) on public M3 dev tasks: an empty store did not give exactly the COLD order
(#272, which gave `70447cb0…`). The second came from the CF's wording: FRESH now short-circuits to the COLD order
without entering the store path. The chain of hashes is `7ebb6882…` → `70447cb0…` → `6a0f711c`. Neither change used any
T content or pool count. What this thread saw of T is unchanged.

## Amendment, 30 Nov 09:20 UTC: the k_builder.py file hash

The CF's condition 4 for the store representations asks every builder to print, with `--claims`, the marginals
SHUFFLED preserves and the joints it permutes. `k_builder.py` gained `CLAIMS`, `claims_sha256()`, `marginals()`, `joints()`,
`moved_fraction()`, the `--claims` flag and the CF's `--marginals --in STORE --out JSON` step. These are read-outs only. The schema hash is unchanged (`2ed0ba9c…`), and
`build` and `shuffle` give byte-identical output to the previous file on 50 random logs. The file hash chain is
`18efcf94…` → `3e6b0a65…`. Nothing in this change used T content or a pool count.

**Note (CF, via the baselines author's SHUFFLED decomposition, #281): the emptiness test.** `interleave.scores` (kentries/1)
decides that a store is empty from the template counts alone (`n_all == 0`). A store whose template counts are empty
while its vrule or offset counts are not would therefore be ordered as COLD. `k_builder.py` cannot produce one, because
all three count tables come from the same entries. `representations.check()` now asserts, for every representation,
that entry count == 0 if and only if the order is COLD: an empty log gives COLD on random spaces, and every store
built from a non-empty log puts a logged candidate before an unseen twin of the same key (kind, vrule and offset
never logged), where the empty store keeps the COLD order. `interleave.py` is unchanged
(`6a0f711c…`).
