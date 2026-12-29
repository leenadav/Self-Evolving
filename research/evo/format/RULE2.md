# FORMAT-2: an engine that composes its rules from small parts. Does it learn formats at which FORMAT-1 failed? RULE rev 0

29 Dec 2026. Lee's card, 14:39Z: "one small check, with a stop": only on the 20 formats already used, no cost, and **if fewer than 3 formats that failed are learned, we stop**. DEV ONLY, not counted. The 20 formats are not new, so this can show that a mechanism is worth a new test, never that it works on new formats.

**What is new** (`engine2.py`). FORMAT-1's engine picked from finished kinds of rule. This one has parts and puts them together, and keeps a combination only if the parser bears it out:
- *fold*: bytes become a number by acc = acc x base + (byte - shift, masked), in either order, for a fixed count or while a condition holds. The settings are searched. Binary numbers, varying-width numbers, numbers written as text, and sums are all folds;
- *relation*: number x m + c = something measured (a size, a sum over other bytes, the count of records); m and c are solved from the files;
- *jump and repeat*: go on by a number, rounded or not, until the end or until only zeros are left;
- *slope*: change a byte, measure how the shortest accepted length moves, and put the size formula together from that, products included;
- *inside*: do all this again in the body of a record, with the outside repaired after every change.
Supplied as in FORMAT-1: byte values, presence and order of records, the list of common checksums.

**Composition here is a search over settings and combinations of five parts that I chose.** The engine invents no new part. I chose the parts after seeing why FORMAT-1 failed on the 12 test formats (varying widths, text numbers, sums of several counts), so they lean towards wasm, tar and tzif. That is a use of the 12 results as development; it must be said with any result.

**Not done.** Engine 2 has not been run on any of the 12 formats of FORMAT-1's test. It was developed on the 8 development formats and on formats drawn at random by `invent.py` (records with nested entries, tables with counts, blocks with text numbers and sums).

**Run.** `run2.py OUT` once on all 20: the same seed files, test files, changes and 20,000 questions as FORMAT-1 (it stops if a test answer differs), 3 builds. Then `judge2.py OUT`.
**LEARNED** and the second parser: FORMAT-1's bars, unchanged (mean >= 0.90, each build >= 0.85, ahead of the best rival by 0.05 or with at most half its error, interval above 0). Rivals: FORMAT-1's ten, their answers reused, plus FORMAT-1's engine and engine 2 without questions.

**GO ON if at least 3 of the 16 formats that FORMAT-1 did not learn are learned. Otherwise STOP.** GO ON means only: propose to Lee a test on formats that nobody here has looked at. The count under the first bar, and which of the 16 are development formats, are printed beside it. A crash of the engine counts as "accepts everything". A rival's crash is printed.

**Also printed, no bar:** `invented_run.py 1000 12`: 12 fresh draws of each of the 4 invented kinds, engine 2 against FORMAT-1's engine. The maker and the engine come from the same hand, so this shows that the search works where the parts suffice, nothing more.

**Development, disclosed** (`r2dev`, this code): png, bmp and wav are again above 0.90 (png 0.961, bmp 0.998, wav 0.992; but against FORMAT-1's engine as a rival only bmp counts as learned here, and that comparison decides nothing, since the 3 are counted among the 16); of the five development failures **none** is learned: gif 0.596, gzip 0.693, jpeg 0.658, lz4 0.547, bplist 0.722. So the 3 would have to come from the 11 others.
Invented formats during development: nearly all at 1.00 after repairs made while looking at them; farblocks seed 6 still fails (0.69).

**Prediction.** GO ON 20%. Likeliest: tar, wasm; then tzif.

No change of bar, method or data after the start; no second run. A crash of the runner may be fixed and disclosed. **Stop:** report to Lee, whatever the outcome.
