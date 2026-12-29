# FORMAT-1: can the engine write the rules of a format that is not named to it, by asking the program that reads it? RULE rev 1

29 Dec 2026. Lee's go, 13:17Z ("start"), to a small feasibility check. DEV ONLY, not counted. No spending, no protocol family, no change to any production project.
**The engine has not been run on any of the 12 test formats.**

**The question.** The engine gets 5 accepted files of a format and a program that answers only "accepted" or "refused". It may ask 20,000 questions. It must write explicit rules ("records from byte 8, 4-byte length, each ends with its crc32"),
and these must say, for new files and changed copies of them, whether the program will accept.

**What is supplied, what is acquired.** Supplied, the same for all formats (`engine.py`): the kinds of rule: a byte has one of these values; a number equals the file size less something; the file is records with a length field; some record must be there, be first, be single, have a fixed size;
a checksum from a short list of common ones (crc32, adler32, crc32c, crc16, sums, xor); size = header + rows x row. Acquired, per format: where, how wide, which byte order, which values, which checksum over what, which records, and what the program really enforces (a field that is right in all files but not checked gives no rule).
This engine is new code; from the earlier work it takes the way of working (guess from few files, ask, drop what is contradicted), not the learner of the FILETYPE series.
**The toolbox is supplied knowledge (R), not discovery (D).** Its author knows these formats in general, and had a list of candidate formats, the 12 among them, in mind when writing it. So the claim is about *a format not named to the engine, with a toolbox of rule kinds written by people who know formats*, never about "an unknown format".
There is no commit history: `engine.py` was first committed whole at 570c0bd. By the order of the work, all entries but two were in the first version, before the makers and parsers of the 12 were written; (*) marks the two added during development.

| entry | development format that needed it | test formats it could help |
|---|---|---|
| byte values at the start and end of a file | all | all |
| number = or <= file size (2, 3, 4, 8 bytes, both orders, times 1, 2, 4) | none enforced (wav, bmp have one that is not checked) | webp, tar no |
| records to the end; length of 1 to 4 bytes, both orders | png (4, big), wav (4, little) | midi (4, big), webp (4, little), pcap (4, little), wasm (1, while sections are short) |
| rounding a record up to 2 or 4 | none (wav pads, its makers do not) | webp |
| records up to a closing one (*) | jpeg | flac |
| 3-byte length | **none** | flac (big). Rev 0 had only the big order; now both, for 3 and 2 and 4 alike (red team) |
| record must be there, first, single, of fixed size, of known types | png, wav | midi, wasm, webp, flac |
| crc32 | png | xz (its header and index) |
| adler32, crc32c, crc16 (polynomial 0x1021), sums, xor | **none** | none that we know: flac's crc uses other polynomials, tar's sum is written as text |
| size = start + rows x row, or + a number (*) | bmp | tiff, tzif, qoi unlikely |

A result on flac must carry the note that the 3-byte length was in the toolbox without a development reason.

**Formats.** Development (used freely): png, gif, bmp, gzip, wav, jpeg, lz4, bplist. Test: midi, qoi, npy, flac, tzif, pcap, tar, zip, wasm, xz, webp, tiff: every one is run and counted, none was left out after a look.
Lee was told 2 to 3 programs; 12 cost nothing more and leave no choice of easy ones. First parser: a Go package (standard library or a public one); second: another implementation (Pillow, numpy, mido, libsndfile, node, Python's standard library...). Files come from ordinary encoders with random contents
(`finalfmt.py`; wasm is written by hand, tzif files are the system's), under 6,000 bytes. Only makers and parsers of the test formats were tried, never the engine or a rival.

**Test.** 80 new files per format, each with 12 changed copies (`common.py: mutate`: a byte, a bit, cut, added, removed, moved, zeroed bytes, numbers off by a few, splices), answers from the parser. The changes know nothing of formats and are the same ones that the rivals train on. Score: balanced accuracy, the mean of the share of accepted files called accepted
and refused files called refused; 0.5 is a coin. Three builds with other seed files.

**Rivals**, same seed files, 20,000 questions each: random forests taught by random changes, without and with number-against-size features; by a fuzzer's queue (accepted inputs are changed further); by Go's own coverage-guided fuzzer (five times as many tries; it also sees which code runs, which the engine does not);
what is the same in all files must stay (no questions); the engine's own tested byte rules without records, sizes and checksums; the nearest tried input; and *all rules, no questions*: the engine's whole rule search on the 5 files alone, every rule that all of them keep, nothing tested (three variants). This last one shows what asking adds to the toolbox. Every scoring rival gets its best level seen on the test, and the best rival of each format is chosen on the test. Both favour the rivals; the engine's level is fixed at 0.5.
The forests know number-against-size but no checksums and no records, so their losing on a format with checksums says little. *Tested bytes only* and *all rules, no questions* are parts of the engine, not independent methods. The coverage fuzzer's forest can see up to about 25,000 labelled inputs (20,000 and up to 5,000 accepted ones) against the engine's 20,000 questions;
if the fuzzer is stopped after 300 s, what it tried until then counts. A rival's crash or stop is printed per format and reported.

**LEARNED, per format:** mean score of the 3 builds at least 0.90, each build at least 0.85, at least 0.05 above the best rival or at most half its error (1 - score), and the 90% interval of the lead (test files resampled with their copies) above 0.
**CARRIED OVER:** the same rules, unchanged, judged by the second parser's answers: ahead of the best rival there by the same measure. Counted only for learned formats whose second parser agrees with the first at 0.85 or more; the two parsers of midi, qoi, pcap and tar agree less (0.62 to 0.74).

**FEASIBLE** if at least 4 of the 12 formats are learned, more than half of the measurable ones carry over, and the engine's mean over all 12 is above the mean of each format's best rival. Otherwise NOT FEASIBLE. The verdict under the first bar (0.05 above the best rival only) is printed beside it, and both are reported. `judge.py` stops unless all 12 formats have all 3 builds. A crash of the engine counts as "accepts everything".

**Development result, disclosed** (`dev2`, this code; the toolbox was shaped on these eight):

| format | engine | best rival | which | second parser: engine | best rival there | learned |
|---|---|---|---|---|---|---|
| bmp | 0.985 | 0.816 | all rules, no questions | 0.969 | 0.805 | yes |
| bplist | 0.721 | 0.721 | tested bytes only | 0.616 | 0.692 | no |
| gif | 0.608 | 0.660 | all rules, no questions | 0.628 | 0.676 | no |
| gzip | 0.587 | 0.668 | all rules, no questions | 0.587 | 0.668 | no |
| jpeg | 0.688 | 0.661 | all rules, no questions, closing record | 0.698 | 0.682 | no |
| lz4 | 0.565 | 0.585 | random changes + forest | 0.561 | 0.561 | no |
| png | 0.963 | 0.771 | all rules, no questions, any record type | 0.784 | 0.668 | yes |
| wav | 0.992 | 0.959 | tested bytes only | 0.986 | 0.951 | yes |

Three of eight, the share asked of the test formats (a third). The bar was first "0.05 above the best rival" alone; wav failed it (0.992 against 0.959) and **after seeing that** the words "or at most half its error" were added. By the first bar development gives two of eight and would be NOT FEASIBLE.
In one of 24 builds the coverage fuzzer was stopped after 300 s and counted as nothing; now what it tried until then is used (all three wav builds in `dev2`). In `dev2` one rival (all rules, no questions, closing record; bmp, build 0) crashed on a number too big or a record too short; both are guarded now, and 32 further development builds of the engine and of these rivals ran without a crash. The table is from before the guards; they change nothing where nothing crashed.
Asking is worth something beyond the toolbox where it learns: png 0.96 against 0.77 without questions, bmp 0.99 against 0.82. On gif and gzip the untested rules do better than the engine.

**What a pass would not show.** Not that the engine learns any format: a compressed body, tables of offsets, and lengths of variable width are outside its kinds of rule. Not that it learns new kinds of rule. Not that the files are varied as in the wild: test files and seed files come from the same makers.
Not that it finds accepted inputs better than a fuzzer; that is not measured. Rules are for small files (a length's high bytes may be called "always 0").

**Prediction.** FEASIBLE 45%. Likely learned: wasm, pcap, midi, npy; not learned: xz, flac, zip, tiff, tar.

**Rev 1**, before any run on the test formats, from the red team (RT-44) and CF: length widths made symmetric, the no-questions rivals, the toolbox table, the verdict under the first bar, the completeness stop, wording, one random state per format.

**Run.** `run.py final OUT` once, then `judge.py OUT` once. No change of bar, method, formats or data after it starts. A crash of the runner may be fixed and disclosed; a result is not re-run. After the run, the rules of the learned formats are checked by hand against the public descriptions and reported, wrong ones included. **Stop:** report to Lee, whatever the outcome.
