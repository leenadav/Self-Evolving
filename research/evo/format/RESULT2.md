# FORMAT-2 result: STOP. The engine that composes its rules learned 0 of the 16 formats at which FORMAT-1 failed

29 Dec 2026. DEV ONLY, not counted. Rule: RULE2.md rev 2 (58541edc) at d787d1e, CF and red team OK before the run. Engine b077a933, judge f48ad076. The bar was 3 of 16; below it we stop, as Lee's card says.

**Verdict of `judge2.py`: LEARNED 0 (needed 3), STOP.** None of the 5 development formats, none of the 11 others, none under the first bar either. Mean over the 20 formats: engine 0.728, best rival of each format 0.766. (The judge prints "0 of 20"; the 3 are counted among 16.)

| format | engine 2 | FORMAT-1's engine then | best rival now | which |
|---|---|---|---|---|
| flac | 0.592 | 0.677 | 0.677 | FORMAT-1's engine |
| midi | 0.701 | 0.708 | 0.846 | random changes + forest with sizes |
| npy | 0.755 | 0.755 | 0.755 | tested bytes only |
| qoi | 0.837 | 0.837 | 0.924 | random changes + forest |
| tar | **0.762** | 0.527 | 0.784 | engine 2 without questions |
| tiff | 0.582 | 0.582 | 0.635 | random changes + forest with sizes |
| tzif | 0.647 | 0.648 | 0.665 | tested bytes only |
| wasm | 0.575 | 0.689 | 0.728 | engine 2 without questions |
| webp | 0.678 | 0.725 | 0.733 | random changes + forest with sizes |
| xz | 0.675 | 0.603 | 0.711 | all rules, no questions |
| zip | 0.597 | 0.597 | 0.602 | random changes + forest |
| bplist (dev) | 0.722 | 0.721 | 0.721 | tested bytes only |
| gif (dev) | 0.596 | 0.608 | 0.660 | all rules, no questions |
| gzip (dev) | 0.693 | 0.587 | 0.668 | all rules, no questions |
| jpeg (dev) | 0.658 | 0.688 | 0.688 | FORMAT-1's engine |
| lz4 (dev) | 0.547 | 0.565 | 0.585 | random changes + forest |

The four formats FORMAT-1 had learned stay above 0.90: png 0.961, bmp 0.998, wav 0.992, pcap 0.992. That is no gain, except a small one on bmp (0.998 against 0.985).

**What moved.** tar rose from 0.527 to 0.762 and xz and gzip rose by 0.07 and 0.11. wasm fell by 0.11, flac by 0.09, webp by 0.05. On tar one rule reproduces the checksum written as text, in all three builds. But the jump takes its number from base-10 digits at byte 6 and not from the size field at byte 124 (in our files byte 6 lies in the file's name, `dir/f<number>.txt`), so tar was not learned. The checksum part was put in the menu with tar in view, so it is no discovery. **On tar and wasm the best rival is engine 2 without questions** (0.784 against 0.762, and 0.728 against 0.575): there, asking the parser did not help. So the gain on tar comes from the parts and not from the questions.

**On invented formats the same engine is at 0.90 or more on 36 of 39 usable draws** (`invented_run.py 1000 12`, 48 drawn, 9 unusable, no bar). The seeds are fresh, but the makers and the engine were adjusted on earlier draws. Records 3 of 3 (9 unusable because the maker draws ambiguous numbers), tables 12 of 12, blocks 12 of 12, far blocks 9 of 12; one of those 3 misses is a crash of engine 2 (seed 1001, questions used up), counted as 0.5. Here FORMAT-1's engine manages 3 of 39. The maker and the engine come from the same hand, so this measures only that the search works when the parts fit.

**Reading (ours, not tested).** The combination step works where the parts fit exactly. On tar the menu offers 187 ways to jump that fit all five files, and the engine settled on a wrong one. Our guess for the others: they need parts that are not in the menu, or meet the same problem. Also a guess: adding parts by hand might raise the score one format at a time, but the knowledge would then be ours, not the engine's.

**The run, disclosed.**
- It stopped once at 37 of 60 builds (15:28Z), on the runner's own check that the test answers equal FORMAT-1's. It was resumed at 15:32Z after CF and the red team agreed, with a runner that rebuilds such a test (c4abb40). The 37 files (all of png, gif, bmp, gzip, wav, jpeg, lz4, bplist, midi, qoi, npy, flac, and tzif build 0; combined sha 7abbede9) come from run2.py 0d7cbac9, the other 23 from 3643ffcb. No finished build was run again and no score was looked at in between. In the resumed part no test differed.
- The cause is a guess and was not reproduced: pcap's parser reaches its 3 GB limit during the test, and an input near the limit may now and then be answered differently. The same could reach the engine's own questions on pcap. pcap is not among the 16.
- No engine or rival crash is recorded on the 20 formats (one on an invented format, above). Whether the system killed a process for memory was not logged.
- The origin of each menu entry in RULE2.md is the author's own statement. The judge's entry names are matches on rule text and only indicative; here none was needed, as nothing was learned.
- My prediction was 20% for going on.

**Limits.** 20 formats already used, one author, five files each. This says that this engine with this menu does not do it. It does not show that no engine could.

Files: `final2.verdict.txt` (59b8ab00), `final2.log.txt` (c1eae357), `invented.log.txt` (0f14ad3e); the 60 raw files (combined sha ca57cf84) are in the project's folder `newhost/format2/final2/`.
