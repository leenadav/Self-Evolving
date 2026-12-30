# Addendum to REPLAY_FILETYPE.md rev 2.1 for FILETYPE-10 through the one engine (UNI-FT), rev 1, dated 29 Dec 2026 ~23:20Z (rev 0 kept as ADDENDUM_FT10_rev0_36875479.md)

29 Dec 2026, Synthesis lane. This is the dated addendum that rev 2 (CF 1) asks for before any run. **No run has happened.**

## Core, adapter, flags
- Core: step-1 core, combined sha 29df5b38 (`unified/tools/freeze.py --check unified/CORE_FROZEN.txt`: identical). No core file changed.
- Adapter: adapter/filetype_uni/adapter.py d0059991; config.py 9a544411. Config sha b80c8793 (sha256 of the sorted JSON of CONFIG).
- Plug-in: learners/filetype/plugin.py 8c59dc04. Harness: unified/replay/ft10_replay.py fece6e85. Old tree: PR #545 c8b5a0b5, 35 files in OLD_FILES.txt 7f195a29.
- Full flag set:
  - learners: filetype_loop ON; every other learner OFF (composition, repair, synthesis, I1, fallback none wired);
  - K = 0 (no confirmation set); N_max None; tolerance 0.0, min_fire 1, check "mostly_accepted" (all unused at K = 0);
  - combine "averaging" with weights (rules 0.5, guesser 1.0); budget 800 questions per arm and build (100 per cycle, 8 cycles).
- Label on every result: "replay mode: confirmation off, so this does not show no-harm for the K>0 config".

## Deviation from rev 2.1's wording of the unified path
Rev 2.1, step 2, says: "the one engine with the FILETYPE adapter (combine mode b, the logistic half as its ordinary learner), flag on". What is built
differs in two ways:
1. The logistic half is not a separate engine learner. The whole old engine (logistic guesser, string rules, the "I don't know" memory, and the
   choice of questions) is ONE ordinary plug-in, and its string rules are never offered to the engine's admission check (D2). The reason is that the
   halves feed each other inside a cycle: the rules learn from the guesser's sure names, and the questions depend on both. Splitting them would change the old loop.
2. Combine mode b IS the core's: the two halves' scores are averaged per file by core scoring.combine(AVERAGING, weights 0.5/1.0), in place of
   the old engine.together. They are equal bit for bit (tests/test_filetype_plugin.py).
The engine therefore exercises its run, its budgeted, ledgered Checker (every label heard) and its combine. It does NOT exercise admission or confirmation
(K = 0, nothing offered). The Engineer's ADDENDUM_FILETYPE10_DEVIATION (uni4) described a different build, one that hosts the pinned run unchanged in a wrapper. It is withdrawn
with that declaration (see DECLARATION_FT.md, "Which declaration governs").

## Procedure (rev 2.1, unchanged), with the rev 1.5.1 rule
1. Redraw (shared): `python3 -B code10/draw.py --wili <wili> --known <whatlanggo v1.0.1 list, 7b17cbde> --set final --out <fresh>`. It counts only with rows.json 9f3c5ff7 and the draw log equal to f10f.draw. The data stays off the mount and out of git.
2. Old path twice: `python3 -B code10/run.py --sample <dir> --out <fresh>/result.json --procs 4` (cwd = the c8b5a0b5 tree).
3. If allowed by step 2 (DECLARATION_FT.md D6 rule): `python3 -B unified/replay/ft10_replay.py --sample <dir> --out <fresh>/result.json --procs 4 --old <tree>`.
4. Match per rev 2.1: verdict lines word for word, bar outcomes per build, intervals, counts (equal, or within the old-path spread).
Versions are recorded before the first command (python3 -V, pip freeze of the venv). Manifests of every output's sha256 are kept with the raw outputs, locally (licence).

## Rev 1 (before the run)
- Step 2 is DONE: the old path ran twice here and gave 33526b84 both times, not 16733643. Step 4's match is therefore **byte-equality with
  33526b84** (DECLARATION_FT rev 3, AMENDMENT_FT10_REFERENCE.md), not the stored numbers and not a band. The reference was fixed after the mismatch was seen.
- Core: the run uses core **v1.1** (PR #552, the confirm-rng fix) once frozen; its combined sha and every core file sha are added here before the run.
  The core sha 29df5b38 above is replaced by it for the run. Flag full_labels (core v2) is OFF.
- The labels of DECLARATION_FT rev 3 go on every record.
