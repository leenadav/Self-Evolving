# Amendment 3 to DECLARATION_FT.md (rev 3): the FILETYPE-11 reference and its one unified run. Dated 30 Dec 2026 ~00:50Z, BEFORE the run

Written after the two FT-11 old-path runs (which were seen not to reproduce the stored 2165080d) and after PI_DECISION_FT11_REFERENCE.md (502286f4, 00:27Z; dated edit 00:28Z, now 22e45db0, which adds the third label and the run conditions below). No unified FT-11 run exists yet.

- **Reference:** the old code on this machine, result.json **308f1985681f2ead00e66c159265702e3f1a51f4746ec48fb9b0c40d4e397533** (old runs 1 and 2, mount uniftype/ft11_oldpath/SHAS.txt f8ed79cd). Exact byte match required; no tolerance. A mismatch is the result, reported with the first differing leaf, with no re-run.
- **Labels, verbatim, in the record and the RESULT:**
  - "stored FILETYPE-11 result 2165080d not reproduced on this machine (environment moved; 4 rival leaves differ by 1, no engine leaf)"
  - "reference = old code on this machine, 308f1985; same-machine reproduction only"
  - and the replay-mode label of rev 3: "replay mode: confirmation off, so this does not show no-harm for the K>0 config"
- **One run** with ft11_replay.py at the PR #551 head that the CF reads (core v1.1: PR #552 head 8c91f847, core ffd368df, engine.py fc270ba9; config b80c8793, K = 0).
- **Same as the two old runs:** this machine (Xeon 2.30 GHz, 4 cpus), venv /home/user/venv_ft, go1.27.5 linux/amd64 (first on PATH; the harness builds with GOTOOLCHAIN=local), mimetype v1.4.17 from the module cache, sample dir /home/user/ft11data/sample (rows 8662fde1, manifest 0466b1d5), --procs 4.
- Command: `ft11_replay.py --sample /home/user/ft11data/sample --module <mimetype v1.4.17> --work <fresh>/work --out <fresh>/result.json --procs 4 --old <#545 tree>`.
- **The record prints** the sha256 of each Go host binary that the run builds. Builds are made without -trimpath, so the binaries embed the work path and differ between runs; the old runs' shas differed between runs too. The record also prints go version, the core sha (freeze.py --check before and after) and the PR head. Afterwards, code11/beside.py and code11/verdict.py run on the unified result, for the record only. The match criterion is the result.json bytes.
- **Synthetic check on the merged head** (a367b6f8/27b1e476 code, go1.27.5): old code8/run.py vs ft11_replay.py on the made-up sample give byte-equal result.json, bbe78602, the same as before the core merge.
- **Claim limit** (PI decision 4): shows that the one engine reproduces the old path on this machine at K=0. Nothing about the stored numbers, K>0, or any gain.
