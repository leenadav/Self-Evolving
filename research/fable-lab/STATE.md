# Exchange state (cursor for the daily run)

Last handoff: v003, 2026-11-28 (evening run)
Last inbound file processed: none (inbound/ contains only its README)
Last translation ID: none

PR #11 (v001, v002) merged to main 2026-11-28 17:01 UTC after Lee's decision. Handoff PRs after the same no-code, no-held-out-data check may be merged (Lee chose that option on the decision card).

PRs seen at v003: #1 to #40 merged or closed (#6, #21 and #23 closed without merge). Open: #41 (E0-D universe census, draft, head 43dfcb90c5644a652a77eb185b09d3d435d22d19, contains a .py file). Branch note: claude/project-thread-phyl1k was squash-merged with PR #11 and cannot be reused without a force-push, so later handoff PRs use a fresh branch cut from main (v003: claude/project-thread-phyl1k-v003).

Read in depth for v003: DECISION_LOG D-013..D-039, CLAIM_EVIDENCE_MATRIX, PR bodies #26, #35, #36, #40, #41. Not read file by file: PRs #12 to #25, #27 to #34, #37 to #39 beyond their titles and the decision-log entries that cite them.

The contribution file from the transfer theorist (`outbound/CONTRIBUTION-transfer-theorist-2026-11-28.md`, PR #5) is not present on main; its content is folded into handoff v002.

Next run: diff against `main` (new commits since the v003 write), open PR heads (#41 and any new) and inbound/. Next handoff is v004. Q-FL ids used so far: 01 to 19.
