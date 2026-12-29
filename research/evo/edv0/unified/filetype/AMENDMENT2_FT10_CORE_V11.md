# Amendment 2 to DECLARATION_FT.md (rev 3) and ADDENDUM_FT10.md (rev 1): the one FILETYPE-10 run is made on core v1.1. Dated 29 Dec 2026 ~23:35Z, BEFORE the run

The PI (23:11Z, 23:25Z) asked for this so that one run counts both as the UNI-FT replay and as the v1.1 re-run (CORE_V2 rev 0.14+: every replay re-run on core v1.1 at K = 0).
- Core v1.1: Engineer PR #552, CF-cleared at the exact head 8c91f84737043f0f05505baeb8c3d8c5713a2f9b, merged into #551 as is (merge commit, no edit).
  `unified/tools/freeze.py --check unified/CORE_FROZEN.txt` prints "core identical to the freeze, sha ffd368df92db47a8…". core/engine.py fc270ba9.
- What v1.1 changes: Config gains confirm_label, which is absent from as_dict when unset, so the K = 0 config sha stays b80c8793. The confirmation draw gets its own rng (used only when K > 0). At K = 0 the run path is unchanged.
- Nothing else changed in the FT files: the diff from 267f3ddd is the merge of 8c91f847 only (9 files, all from #552).
- Unit tests on the merged head pass: test_filetype_adapter 3, test_filetype_plugin 5, test_unified_adapter 3, test_unified_core, test_unified_labels, test_waf_adapter 5.
- The record (`<out>.unified.json`, and the RESULT) names core ffd368df and PR #552 head 8c91f847. The labels of rev 3 stay word for word. It is still ONE run, on the same machine, venv and sample directory (/home/user/ftdata/sample) as the two old runs.
