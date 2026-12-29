# Replay declaration: unified engine step 1 vs FORMAT-2 (declared BEFORE the replay run)

Engineer lane, 29 Dec 2026. Design rev 1.5 (462464d9), rev 1.2 point 5. **DEV ONLY, selected-on and dev-burned.** What the replay shows:
"unification: no regression on dev, no new capability claimed". Nothing here changes FORMAT-2's verdict (LEARNED 0, STOP).
A first replay of an earlier prototype (own core, 24 of 24 identical) was run before this declaration existed. It is not this replay and counts for nothing here.

## What is replayed
- The 8 development formats png gif bmp gzip wav jpeg lz4 bplist, 3 builds each: 24 builds. The spent test formats of FORMAT-1 and any fresh format are never used.
- Reference: FORMAT-2's own raw files `newhost/format2/final2/<format>_<build>.json` (60 files; the 24 dev ones are used).
- Engine under test: `research/evo/edv0/core` (the six original files byte-identical to main cb935d2c, plus the new files listed in CORE_FROZEN.txt),
  the `composition` plug-in (engine 2, `learners/composition/`, a behaviour-preserving move of engine2.py b077a933) and the format adapter (`adapter/format/`).
- Configuration (adapter/format/config.py): composition ON; **confirmation stage OFF (K = 0)**; N_max not set (the number of distinct rule texts is reported);
  combine rules_first (no fallback in this field, so combined = rules); check = engine 2's own `mostly_accepted`; budget 20,000 questions; fence empty.
- Same seeds, test files, changes and random streams as run2.py. The Go server is rebuilt from `newhost/format1/oracle` (source unchanged); its binary sha is recorded.

## What "matches" means (all must hold; checked by `replay/compare.py` and a judge2 re-run)
1. **Verdict per format:** `judge2.py` (sha f48ad076, unchanged copy) is re-run on the new raw files (8-format mode) and on FORMAT-2's 24 stored dev files. For every format the LEARNED / not-learned flag and the printed means, intervals, rival names, question counts and rule counts are identical. The overall `LEARNED n of 20` line is identical.
2. **Answers per judged input:** for each of the 24 builds, the engine's score for every judged test item is identical to the stored one (the judged items are the files and their 12 changed copies each, the same items as FORMAT-2; the engine never asks about them). The no-questions control's scores are identical too.
3. **Questions:** the number of charged questions per build is identical.
4. **Rule text and log:** the rule texts and the log lines are identical. **Declared noise: none.** FORMAT-2 names one possible noise source, a parser input near its 3 GB limit answered differently now and then (suspected on pcap, not a dev format), and the checker's 5-second per-input time limit. If either shows, the stored test answers differ ("TEST DIFFERED" is printed and the test is rebuilt up to 5 times as run2.py does). Any other difference in rule text or log is listed per build and the criterion is **not met** unless the difference is traced to a question the parser answered differently, which the replay then reports.
5. **Fence, charge and latency semantics unchanged:** engine 2 asks only through the budgeted checker; each distinct question is charged once, repeats are free, a parser that dies counts as a rejection, the budget guard raises RuntimeError('budget') and a crash counts as "accepts everything". The judged inputs are never asked (FORMAT-2 had no fence; the new fence is empty in this replay). The ledger, the question roles and the distinct-rule-text count are new outputs and are not compared with anything.
6. **Core and gates:** `tools/freeze.py --protected` prints that the EDv0 gate tree, the six original core files and `run/gate_client.py` are byte-identical to main cb935d2c; the combined sha of the whole core is in CORE_FROZEN.txt. The core is not changed after this declaration; a change voids the replay.

## Printed beside, no criterion
- Per build: question counts by role (propose / repair / confirm / fenced) and by phase; distinct rule texts emitted; candidates with proposers; the three-way report (rules / fallback / combined) with the share each decided (no fallback here, so `fallback` is None).
- U6 smoke: the same 8 formats with the adapter's rule kinds removed (`adapter.ablated()`), printed as an ADAPTER-ABLATED column beside the full score. This is a hook demonstration, not a result about learning.
- The confirmation stage is new behaviour and is tested separately (`tests/test_unified_core.py`); it is not exercised in this replay.

## Outcome rule
All of 1 to 6 hold: "no regression on dev". Anything else: reported as a difference, step 1 does not pass, and nothing moves in.
