# FORMAT-1 result: NOT FEASIBLE as built. One of 12 test formats learned. DEV ONLY, not counted

29 Dec 2026. RULE rev 1 (5cad8902) at 980ee33, both reviewers OK on that head. One run, 14:11Z to 14:30Z.

**Verdict by the RULE: NOT FEASIBLE.** Learned 1 of 12 (pcap), 4 were needed. **Under the first bar (0.05 above the best rival only): 0 of 12.** pcap passes only by "at most half the rival's error": 0.992 against 0.966 for the engine's own toolbox used without asking anything.
Its second parser agrees too little (0.63) for carrying over to be counted, and there the rules do worse than a rival (0.724 against 0.793).
Over all 12 the engine's mean, 0.695, is **below** the mean of each format's best rival, 0.737.

| format | engine | best rival | which | lead, 90% | learned |
|---|---|---|---|---|---|
| flac | 0.677 | 0.639 | all rules, no questions | 0.013 to 0.063 | no |
| midi | 0.708 | 0.846 | random changes + forest with sizes | -0.168 to -0.112 | no |
| npy | 0.755 | 0.755 | tested bytes only | 0.000 to 0.000 | no |
| pcap | 0.992 | 0.966 | all rules, no questions, any record type | 0.018 to 0.036 | yes |
| qoi | 0.837 | 0.924 | random changes + forest | -0.127 to -0.045 | no |
| tar | 0.527 | 0.685 | random changes + forest with sizes | -0.177 to -0.139 | no |
| tiff | 0.582 | 0.635 | random changes + forest with sizes | -0.076 to -0.026 | no |
| tzif | 0.648 | 0.665 | tested bytes only | -0.024 to -0.011 | no |
| wasm | 0.689 | 0.678 | all rules, no questions, closing record | -0.008 to 0.031 | no |
| webp | 0.725 | 0.733 | random changes + forest with sizes | -0.023 to 0.009 | no |
| xz | 0.603 | 0.711 | all rules, no questions | -0.134 to -0.079 | no |
| zip | 0.597 | 0.602 | random changes + forest | -0.031 to 0.021 | no |

Mean of 3 builds, balanced accuracy; 0.5 is a coin. All arms and the second parser: `final.verdict.txt`.

**What it found by itself, checked by hand against the public descriptions.** pcap: a fixed start (magic d4c3b2a1, version 2.4), then from byte 24 records with a 4-byte little-endian length at +8 and 16 bytes of header: right. xz: bytes 8 to 11 are the crc32 of bytes 6 and 7: right, but this covers two bytes of a file whose rest it cannot describe.
Wrong or accidental: tar "byte 0 is 'd'" (all our tar files begin with a name under `dir/`), and no rule at all in the other two tar builds; webp in build 1, records from byte 0 with the length at +6; tzif in build 0, a checksum that does not exist in the format; wasm's sections in two builds from byte 4 (they start at 8; the 4 version bytes happen to read as two empty records).

**Why it fails.** This is our reading of the rule lists; it was not tested by adding rules. Questions did not run short in most formats: the engine used between about 3,900 and 19,200 of its 20,000 (the coverage fuzzer ended early in 5 builds, see Limits). It seems that the rules it needed are not in the toolbox, and the engine has no way to make a new kind of rule: midi (a chain with a different first record, events inside), wasm and flac (lengths of variable width, bit fields), zip and tiff (tables of offsets), npy and tar (numbers written as text), tzif (sizes from several counts), xz, webp and zip (compressed bodies).
On midi, qoi, tar, tiff and xz an ordinary method, or the untested toolbox, does better, with the interval of the lead below 0: by 0.138, 0.087, 0.158, 0.053 and 0.108. Tiff is the weakest of these.

**Prediction** was 45% for FEASIBLE, with wasm, pcap, midi and npy as the likely ones: only pcap held.
**Development looked better than the test** (3 of 8, 2 by the first bar) probably because the toolbox was shaped on those formats (a guess).

**Limits.** One maker per format for seed and test files. The coverage fuzzer ended early in these builds, and what it tried until then was used: midi build 0: 21674 tried, 2672 accepted (exit 1); midi build 2: 59794 tried, 12905 accepted (exit 1); pcap build 2: 44822 tried, 2940 accepted (exit stopped after 300 s); wasm build 1: 23467 tried, 65 accepted (exit 1); wasm build 2: 23071 tried, 10 accepted (exit 1). Memory ran out twice during the run and the kernel killed a process; which one was not recorded (our guess: fuzzer workers). If it was a rival's, that rival may be weaker than intended in some build, which would favour the engine; every build finished and no engine crash is recorded.
All 12 formats are spent and are development from now on. No second run.
