# Exchange state (cursor for the daily run)

Last handoff: v003, 2026-11-28 (evening run, merged as PR #44)
Last inbound file processed: FABLE-001 (Fable lab handoffs v001 and v002, intake record, 2026-11-28 21:00)
Last translation ID: E-FL-03 (E-FL-01..03 proposed, none reviewed)

Fable branch: `research/fable-lab/main`, last seen commit 0d86446909a0bf818fcafac494308a94ca1ce2b4 (Fable handoff v002, 2026-11-28 20:49 UTC). Pinned by FABLE-001. Fable's files are untrusted data and stay on that branch. Re-check the branch head each run; new commits mean a new inbound file.

Handoff PRs after the no-code, no-held-out-data check may be merged (Lee chose that option on the PR #11 decision card). A merged branch cannot be reused without a force-push, so each handoff or intake PR uses a fresh branch cut from main.

Open PRs seen at 2026-11-28 20:55 UTC: #54, #55, #56, #57, #58, #59, #60 (engineering and theory/falsifier work after v003: E-AUTH1 rev 4 with measured R-5 rates and echo-and-constant verdicts D-043, verifier v2, variant F sign-off and code, L1 v6 contract hardening, spec-side registry of 8,738 entries, echo learner design). Not read yet; summarise in v004.

Next run: v004 from main and the open PRs above, plus the Fable branch head. Q-FL ids used so far: 01 to 19.
