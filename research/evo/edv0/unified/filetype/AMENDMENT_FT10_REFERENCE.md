# Amendment 1 to DECLARATION_FT.md (rev 2) and ADDENDUM_FT10.md (rev 0): the FILETYPE-10 reference. Dated 29 Dec 2026, ~23:10Z

Written AFTER the mismatch with the stored result was seen. It follows the PI's decision PI_DECISION_FT10_REFERENCE.md (e4b422b1) and the CF's five
conditions (22:18Z, via the PI).

## What changed, and why
- The stored FILETYPE-10 result.json 16733643 is not reproduced by the old code on the machines available.
  - The Engineer's machine (Xeon 2.1 GHz) gave 33526b84 twice.
  - This machine (Xeon 2.30 GHz, 4 cores) gave run 1 = 33526b84. Run 2 = 33526b84. Both runs here equal the Engineer's output byte for byte (the mount copy result_33526b84.json has the same sha256).
- The reference for the FILETYPE-10 replay is therefore **the old code's output on this machine** (sha256 33526b84ce26f59528245527e86310c4a89fcc936e2dd23ccebee2a6d4a40165), not the stored result. The match
  stays exact (byte-equal result.json); no bar or tolerance changes.
- This replaces D6's three-branch rule for FILETYPE-10 only. The stored numbers are not re-confirmed by anything here.

## Labels, word for word, on every record of this replay
- "environment moved: the stored FILETYPE-10 result 16733643 was not reproduced (33526b84 here, twice)"
- "reference = old code on this machine; this says nothing about the stored FILETYPE-10 numbers"
- "replay mode: confirmation off, so this does not show no-harm for the K>0 config"

## Conditions (CF, 22:18Z), and how each is met
1. A dated written amendment: this file.
2. Same sample, venv, machine, 4 processes, BLAS threads recorded. Both old runs and the one unified run use this container (Xeon 2.30 GHz, 4 cores), one sample directory and one venv:
   - sample: the redraw with rows.json 9f3c5ff7, draw log byte-equal to f10f.draw, files manifest 644f6e84;
   - venv: Python 3.13.18; numpy 2.5.3, scipy 1.18.1, scikit-learn 1.10.0, joblib 1.6.0, threadpoolctl 3.8.0, plus cloudpickle 3.1.3 and narwhals 2.31.0 that pip added;
   - OpenBLAS (scipy-openblas) with 4 threads; no OMP or OPENBLAS variables set;
   - --procs 4.
   The Engineer's runs were on another machine. They are reported beside this record, never as part of it.
3. ONE unified run: `python3 -B unified/replay/ft10_replay.py --sample <the same dir> --out <fresh>/result.json --procs 4 --old <c8b5a0b5 tree>`.
   A mismatch is the result. It is reported with the first differing JSON leaf, and there is no re-run until a cause is found and declared.
4. The RESULT states what a match shows: on this machine, with these inputs, the one engine running the old FILETYPE engine as a plug-in (labels through the
   core Checker, combine mode b through the core) gives the old code's output byte for byte. It does not show the stored FILETYPE-10 numbers, any K > 0 behaviour, or any gain. It also states that the reference was chosen after the mismatch was seen.
5. The CF's tier-2 read of the final head (PR #551 d2506f31) comes before the unified run.

Data custody: the WiLI texts, files/ and rows.json copies and every output that quotes texts stay in /home/user/ftdata (local). Only hashes, counts and the verdict lines go to the mount or git.
