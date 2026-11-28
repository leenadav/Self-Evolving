# Provenance (independently agent-authored baseline, not human-authored)

Started 2026-11-28 by a fresh agent context.

## Sources consulted
| When (UTC) | Source | Use |
|---|---|---|
| 2026-11-28 ~15:05 | leenadav/Self-Evolving `research/falsification/STAGE2_BASELINES.md` (read from branch claude/project-thread-qjlrt2; not on main) | B-HUM procedure |
| 2026-11-28 ~15:05 | Listing of leenadav/Self-Evolving PRs (titles/bodies shown by the API; not used for content) | locating the file above |
| 2026-11-28 ~15:07 | protocol-detector `SIGNATURES.md` | DSL limits |
| 2026-11-28 ~15:08 | protocol-detector directory listing, `migration/fixtures/` names, shape of `cases.json` (frozen answers; not used) | locating fixtures |
| 2026-11-28 ~15:20 | `/mnt/project-files/heldout_training/B-HUM/{H03,H05,H06,H08,H09,H12,H13}.jsonl` (training pools only) | B-AGENT rules |
| 2026-11-28 ~15:25 | Go engine `internal/signatures` (library, run on a scratch copy) | compile and fit check of the rules |
| ongoing | General protocol knowledge (author's own, no documents retrieved) | primitive library |

Not read: research/theory, research/experiments, research/engineering, other falsification files, learner code, held-out data.

## Time per protocol
Draw H03 H05 H06 H08 H09 H12 H13 handled in one batch of about 15 minutes total; not timed per protocol (see rules/README.md). Primitive library: about 10 minutes.

## Descriptions task (2026-11-28 ~17:00 UTC)
Sources: RUNNER_README.md from the PR #2 branch (format only); public specifications from memory (no retrieval). Not read: research/falsification H4 files, research/theory, engine detectors, capture files. Time: one batch of roughly 25 minutes.
