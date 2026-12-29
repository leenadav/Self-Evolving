> **WITHDRAWN (29 Dec): superseded by UNI-FT (PR #551, DECLARATION_FT.md rev 1), which governs FILETYPE-10 through the one engine. Do not use this file as a declaration; kept for the record.**

# Dated addendum to REPLAY_FILETYPE.md rev 2.1: deviation of the FILETYPE-10 unified path (29 Dec 2026, Engineer; CF condition 1, 20:35Z)

REPLAY_FILETYPE.md rev 2.1 says the unified path runs "through the one engine with the FILETYPE adapter (combine mode b, the logistic half as its ordinary learner), flag on".
**That is NOT what this replay builds.** What it builds (DECLARATION_REPLAY_FILETYPE10.md): the pinned FILETYPE-10 run, unchanged, hosted as a flagged plug-in (`filetype10`) in a wrapper process by the one engine,
with a sample adapter that only reads and hashes rows.json. The old run scores itself; the engine's loop, ledger and admission check are not exercised (questions 0, candidates empty); combine mode b and the logistic
half as an ordinary learner are not built.
What the replay can show: the pinned run reproduces on re-drawn data and an inferred environment, and the wrapper adds nothing. It shows nothing about a FILETYPE adapter or about combine mode b.
The only claim allowed: "The FILETYPE-10 run is hosted unchanged behind a flag in the one engine, in a wrapper process, and the wrapper reproduces the old result; the engine's loop, ledger and admission check are not
exercised; K>0 and every other learner are untested." "FILETYPE unified" is not claimed. The Baselines lane owns REPLAY_FILETYPE.md; this file is the Engineer's addendum, to be linked from it.
