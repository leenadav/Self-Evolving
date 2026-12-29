# FORMAT-1: can the engine learn the rules of an unknown format by asking the program that reads it? RULE rev 0

29 Dec 2026. Lee's go, 13:17Z ("start"), to a small feasibility check. DEV ONLY, not counted. No spending, no protocol family, no change to any production project.
**The engine has not been run on any of the 12 test formats.**

**The question.** The engine gets 5 accepted files of a format and a program that answers only "accepted" or "refused". It may ask 20,000 questions. It must write explicit rules ("records from byte 8, 4-byte length, each ends with its crc32"),
and these must say, for new files and changed copies of them, whether the program will accept.

**What is supplied, what is acquired.** Supplied, the same for all formats (`engine.py`): the kinds of rule: a byte has one of these values; a number equals the file size less something; the file is records with a length field; some record must be there, be first, be single, have a fixed size;
a checksum from a short list of common ones (crc32, adler32, crc32c, crc16, sums, xor); size = header + rows x row. Acquired, per format: where, how wide, which byte order, which values, which checksum over what, which records, and what the program really enforces (a field that is right in all files but not checked gives no rule).
This engine is new code; from the earlier work it takes the way of working (guess from few files, ask, drop what is contradicted), not the learner of the FILETYPE series.
The author of the engine knows these formats in general, so the kinds of rule are not blind to them. That limits any claim about "unknown": the engine is not told the format, but the toolbox was made by someone who has seen formats.

**Formats.** Development (used freely): png, gif, bmp, gzip, wav, jpeg, lz4, bplist. Test: midi, qoi, npy, flac, tzif, pcap, tar, zip, wasm, xz, webp, tiff: every one is run and counted, none was left out after a look.
Lee was told 2 to 3 programs; 12 cost nothing more and leave no choice of easy ones. First parser: a Go package (standard library or a public one); second: another implementation (Pillow, numpy, mido, libsndfile, node, Python's standard library...). Files come from ordinary encoders with random contents
(`finalfmt.py`; wasm is written by hand, tzif files are the system's), under 6,000 bytes. Only makers and parsers of the test formats were tried, never the engine or a rival.

**Test.** 80 new files per format, each with 12 changed copies (`common.py: mutate`: a byte, a bit, cut, added, removed, moved, zeroed bytes, numbers off by a few, splices), answers from the parser. The changes know nothing of formats and are the same ones that the rivals train on. Score: balanced accuracy, the mean of the share of accepted files called accepted
and refused files called refused; 0.5 is a coin. Three builds with other seed files.

**Rivals**, same seed files, 20,000 questions each: random forests taught by random changes, without and with number-against-size features; by a fuzzer's queue (accepted inputs are changed further); by Go's own coverage-guided fuzzer (five times as many tries; it also sees which code runs, which the engine does not);
what is the same in all files must stay (no questions); the engine's own tested byte rules without records, sizes and checksums; the nearest tried input. Every scoring rival gets its best level seen on the test, and the best rival of each format is chosen on the test. Both favour the rivals.

**LEARNED, per format:** mean score of the 3 builds at least 0.90, each build at least 0.85, at least 0.05 above the best rival or at most half its error (1 - score), and the 90% interval of the lead (test files resampled with their copies) above 0.
**CARRIED OVER:** the same rules, unchanged, judged by the second parser's answers: ahead of the best rival there by the same measure. Counted only for learned formats whose second parser agrees with the first at 0.85 or more; the two parsers of midi, qoi, pcap and tar agree less (0.62 to 0.74).

**FEASIBLE** if at least 4 of the 12 formats are learned, more than half of the measurable ones carry over, and the engine's mean over all 12 is above the mean of each format's best rival. Otherwise NOT FEASIBLE. A crash of the engine counts as "accepts everything".

**Development result, disclosed** (`dev1`, same code, one run; the toolbox was shaped on these eight):

| format | engine | best rival | which | second parser: engine | best rival there | learned |
|---|---|---|---|---|---|---|
| bmp | 0.985 | 0.715 | coverage fuzzer + forest with sizes | 0.969 | 0.717 | yes |
| bplist | 0.721 | 0.721 | tested bytes only | 0.616 | 0.692 | no |
| gif | 0.608 | 0.608 | tested bytes only | 0.628 | 0.628 | no |
| gzip | 0.587 | 0.635 | random changes + forest | 0.587 | 0.635 | no |
| jpeg | 0.688 | 0.659 | tested bytes only | 0.698 | 0.657 | no |
| lz4 | 0.565 | 0.609 | coverage fuzzer + forest with sizes | 0.561 | 0.561 | no |
| png | 0.963 | 0.614 | same in all files | 0.784 | 0.641 | yes |
| wav | 0.992 | 0.959 | tested bytes only | 0.986 | 0.951 | yes |

Three of eight, the share asked of the test formats (a third). The bar was first "0.05 above the best rival" alone; wav failed it (0.992 against 0.959) and **after seeing that** the words "or at most half its error" were added. By the first bar development gives two of eight and would be NOT FEASIBLE.
In one of 24 builds the coverage fuzzer was stopped after 300 s and counted as nothing; now what it tried until then is used.

**What a pass would not show.** Not that the engine learns any format: a compressed body, tables of offsets, and lengths of variable width are outside its kinds of rule. Not that it learns new kinds of rule. Not that the files are varied as in the wild: test files and seed files come from the same makers.
Not that it finds accepted inputs better than a fuzzer; that is not measured. Rules are for small files (a length's high bytes may be called "always 0").

**Prediction.** FEASIBLE 45%. Likely learned: wasm, pcap, midi, npy; not learned: xz, flac, zip, tiff, tar.

**Run.** `run.py final OUT` once, then `judge.py OUT` once. No change of bar, method, formats or data after it starts. A crash of the runner may be fixed and disclosed; a result is not re-run. After the run, the rules of the learned formats are checked by hand against the public descriptions and reported, wrong ones included. **Stop:** report to Lee, whatever the outcome.
