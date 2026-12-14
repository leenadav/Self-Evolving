# LEDGER-1: ledger index summary (counts only)

**Label.** Dev, counts only. No ledger contents appear here. The store is internal: it lives at `/mnt/project-files/edv0/ledger_store/` (project folder only) and never goes into the repository.

**Tool.** `research/edv0/tools/ledger_index.py` (#455, merged at main 77c71f8a). The store's `verify` reports 17 entries and 0 problems. Machine-readable counts are in `ledger_index_counts.json`.

## Citations: ledger shas cited by the records
Folders scanned: `edv0/triage_plan/step10`, `edv0/triage_plan/step8`, `edv0/build_sprint1` (project folder) and `research/edv0/triage_records` (repo). void_* folders and holdout files were skipped.

| distinct cited strings | distinct ledgers | present | missing | sha-mismatch |
|---|---|---|---|---|
| 10 | 7 | 7 | 0 | 0 |

A ledger cited both by its full sha256 and by its first 8 hex digits counts as two strings but one ledger.

Two cited wrappers have grown since they were cited. For each, the store holds a byte prefix of the current file: the first 3 lines and the first 10 lines respectively. Each prefix hashes exactly to its cited sha, and each is marked as a byte prefix in INDEX.

## Store
| entries | run | wrapper | added against a cited sha | added by label only |
|---|---|---|---|---|
| 17 | 13 | 4 | 7 | 10 |

- A label-only entry means no record cites its sha. INDEX records it as "cited by label, sha taken at add time; not matched to any cited sha", and it is never counted as present for a citation.
- Of the 10 label-only entries:
  - 8 are the dk2 and dk4 harness arms;
  - 2 are the prB A/B arm runs named by the cited wrapper.

## TALLY_REV6 source runs (4 harness arms each: supplied, supplied_dev, withheld, withheld_dev)
| set (run) | stored | missing |
|---|---|---|
| set1 (dry run 4) | 1 | 3 |
| dk3 (run 2) | 1 | 3 |
| DK5 (run 6) | 1 | 3 |
| dk2 (first harness run) | 4 | 0 |
| dk4 (head 81e043b8) | 4 | 0 |

- The dk2 and dk4 arms are stored label-only. They were matched to the TALLY_REV6 rows by set, tree and arm in their harness path, not by a cited sha.
- For set1, dk3 and DK5, the three arms other than supplied_dev were not found in any lane, so they are recorded as missing. No reruns were made to fill the gaps.
