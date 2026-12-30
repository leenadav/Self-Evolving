# UNI-FT RESULT: FILETYPE-10 on the one engine (core v1.1), the ONE run. 30 Dec 2026 ~00:05Z

**Verdict: exact byte match.** The unified run's result.json is 33526b84ce26f595…, equal to the old code's output on this machine (two old runs, both 33526b84).

Labels, word for word:
- "environment moved: the stored FILETYPE-10 result 16733643 was not reproduced (33526b84 here, twice)"
- "reference = old code on this machine; this says nothing about the stored FILETYPE-10 numbers"
- "replay mode: confirmation off, so this does not show no-harm for the K>0 config"

The reference was chosen AFTER the mismatch with the stored 16733643 was seen (PI_DECISION_FT10_REFERENCE e4b422b1, amendment 1 a4030ab7, dated before this run). So the claim is narrow: on one machine, the one engine with the FILETYPE adapter and plug-in reproduces the old FILETYPE-10 code byte for byte. It is not a reproduction of the stored numbers. It is not a new measurement of the engine.

- Ran on the one engine: yes. Each of the 6 arms (engine 1-3, before 1-3) is one UnifiedEngine.run with its own core Checker. Core v1.1: PR #552 head 8c91f847, core ffd368df (freeze.py --check), engine.py fc270ba9. Code: PR #551 head a367b6f8 (CF GO on this exact head). Config sha b80c8793 (K = 0).
- New in the adapter: reading the sample (rows.json plus the first 4096 bytes of each file), the label answer, and the item key. New in the plug-in: the old FILETYPE-10 cycle, hosted by reference to PR #545 c8b5a0b5 (files sha-checked); combine goes through core scoring.combine (averaging, weights 0.5/1).
- Added to the engine: nothing.
- Questions per build: 799, 797 and 793 (propose 99/97/93 in cycle 1, repair 700 after). Admitted 0, because confirmation is off.
- Same machine, venv and sample directory as the two old runs: Xeon 2.30 GHz, 4 cpus, /home/user/venv_ft (Python 3.13.18, numpy 2.5.3, scipy 1.18.1, scikit-learn 1.10.0, OpenBLAS 4 threads, no thread env vars), /home/user/ftdata/sample (rows 9f3c5ff7, manifest 644f6e84), --procs 4.
- One run, started 23:43:42Z, exit 0. No other unified run was made.
- Files (hashes and counts only): mount edv0/unified/uniftype/ft10_unified/ (RECORD.txt, result.json 33526b84, result.json.unified.json a4338052, run.out). The script's unified.json does not carry the core sha; RECORD.txt names it, from freeze.py --check on the same tree.
