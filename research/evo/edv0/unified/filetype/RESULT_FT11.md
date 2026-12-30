# UNI-FT RESULT: FILETYPE-11 on the one engine (core v1.1), the ONE run. 30 Dec 2026 ~01:00Z

**Verdict: exact byte match.** The unified run's result.json is 308f1985681f2ead…, equal to the old code's output on this machine (two old runs, both 308f1985).

Labels, word for word:
- "stored FILETYPE-11 result 2165080d not reproduced on this machine (environment moved; 4 rival leaves differ by 1, no engine leaf)"
- "reference = old code on this machine, 308f1985; same-machine reproduction only"
- "replay mode: confirmation off, so this does not show no-harm for the K>0 config"

The reference was chosen AFTER the mismatch with the stored 2165080d was seen (PI_DECISION_FT11_REFERENCE 22e45db0; amendment 3, dated before this run). Claim: on this machine, the one engine with the FILETYPE adapter and plug-in reproduces the old FILETYPE-11 code at K = 0. Nothing about the stored numbers, about K>0, or about any gain.

- **Ran on the one engine:** yes, for the 3 engine arms. Each arm is one UnifiedEngine.run with its own core Checker; the answer is the recording's kind. The rival learners (ordinary, random) stay in the harness as in the old code.
- **Code and core:** PR #551 head 42d25fdd (CF GO on this exact head; clean detached tree). The branch head was 6eed53c1 by then: one sentence in amendment 3 (dated before the run), identical code. The CF moved its GO to 6eed53c1 at ~00:46Z and accepted the run on 42d25fdd as valid. Core v1.1: PR #552 head 8c91f847, core ffd368df (freeze.py --check before and after the run), engine.py fc270ba9. Config b80c8793 (K = 0).
- **New in the adapter:** nothing beyond FT-10's adapter. **New in the plug-in:** job8(), the old FILETYPE-8/11 engine-arm cycle, hosted by reference to PR #545 c8b5a0b5. **Added to the engine:** nothing.
- **Questions:** 800 per engine arm (propose 100 in cycle 1, repair 700 after). Admitted 0, because confirmation is off.
- **Same as the two old runs:** Xeon 2.30 GHz, 4 cpus; /home/user/venv_ft (Python 3.13.18, numpy 2.5.3, scipy 1.18.1, scikit-learn 1.10.0); go1.27.5 linux/amd64; mimetype v1.4.17; sample /home/user/ft11data/sample (rows 8662fde1, manifest 0466b1d5); --procs 4.
- **Go host binaries built by this run** (sha256; built without -trimpath, so they embed the work path and differ from the old runs' binaries): original c3230046…, build1 d1805476…, build2 dfa12dbe…, build3 ad090088… (full shas in RECORD_raw.txt).
- **For the record only:** beside.json c7b47923 (equal to the stored one) and verdict.py text equal to the stored f11f.verdict.
- **One run:** started 00:45:45Z, exit 0 at 00:54:04Z. No other unified run was made.
- **Files** (hashes and counts only): mount edv0/unified/uniftype/ft11_unified/.
