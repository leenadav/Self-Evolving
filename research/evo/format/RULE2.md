# FORMAT-2: an engine that composes its rules from small parts. Does it learn formats at which FORMAT-1 failed? RULE rev 1

29 Dec 2026. Lee's card, 14:39Z: "one small check, with a stop": only on the 20 formats already used, no cost, and **if fewer than 3 formats that failed are learned, we stop**. DEV ONLY, not counted. The 20 formats are not new, so this can show that a mechanism is worth a new test, never that it works on new formats.

**What is new** (`engine2.py`). FORMAT-1's engine picked from finished kinds of rule. This one has parts and puts them together, and keeps a combination only if the parser bears it out:
- *fold*: bytes become a number by acc = acc x base + (byte - shift, masked), in either order, for a fixed count or while a condition holds. The settings are **chosen from fixed menus** (below), not found freely. Binary numbers, varying-width numbers, numbers written as text, and sums are all folds;
- *relation*: number x m + c = something measured (a size, a sum over other bytes, the count of records); m and c are solved from the files;
- *jump and repeat*: go on by a number, rounded or not, until the end or until only zeros are left;
- *slope*: change a byte, measure how the shortest accepted length moves, and put the size formula together from that, products included;
- *inside*: do all this again in the body of a record, with the outside repaired after every change.
Supplied as in FORMAT-1: byte values, presence and order of records, the list of common checksums.

**Composition here is a choice from fixed menus and combinations of five parts that I chose.** The engine invents no new part. I chose the parts after seeing why FORMAT-1 failed on the 12 test formats (varying widths, text numbers, sums of several counts), so they lean towards wasm, tar and tzif. That is a use of the 12 results as development; it must be said with any result.

**The menus, all supplied knowledge (R)**, with the development format that needed each entry and the formats it fits:

| entry | needed by a development format | fits |
|---|---|---|
| number of 1, 2, 3, 4, 8 bytes, both orders (9 ways) | png (4, big), wav (4, little), bmp (2 and 4, little); 1, 3 and 8: **none** | flac (3), webp, pcap, midi, tiff, gif (1), bplist (8) |
| base 128 while the high bit is set, both orders (2 ways) | **none** | wasm (last byte highest), midi (first byte highest) |
| text digits (byte - 48), base 8 and base 10 (2 ways) | **none** | tar (base 8) |
| base 1: the sum of a record's fixed head, without the number itself, plus a solved constant | **none** | tar |
| head after or around the number: 0 to 32; also 64, 128, 256, 512 | png, wav (8, 12) up to 32; 64 and more: **none** | tar (512) |
| round a record up to 2, 4, 8, 16 | **none** (wav pads, its makers do not) | webp (2), xz (4), tiff |
| round up to 32, 64, 128, 256, 512 | **none** | tar (512) |
| the repeat may end where only zeros are left | **none** | tar |
| number at 0 to 12 in the record; further only where a changed byte is refused, up to 200 | png, wav; further: **none** | tar (124) |
| the repeat starts at byte 0 to 48 | png (8), wav (12) | pcap (24), midi, wasm (8), webp (12), flac (4) |
| number = count of records + constant | **none** | midi (tracks), tiff, wasm inside sections |
| the same again inside records, twice deep | **none** | wasm, midi, webp |
| size = sum of number x constant + one product, factors 1, 2, 3, 4, 1/8, 1/4, 1/2, rounding 1, 2, 4 | bmp | tzif (sums; factors are solved), npy no, qoi no |
| in that product, a third factor: a byte that is 1, 2, 4, 8, 16, 24, 32 or 64 in all files (the usual numbers of bits per item) | bmp (bits per pixel) | tiff, perhaps qoi, npy |
| in that sum, one 2-byte number that differs between files, anywhere in the first 62 bytes, with factor 1 | bmp (where the picture starts) | tiff, npy |
| numbers that move the shortest accepted length are looked for in the first 112 bytes; 2 bytes joined, both orders | bmp | tzif, tiff, npy |
| crc32, adler32, crc32c, crc16, sums, xor | png (crc32); the others: **none** | xz (crc32) |

So base 8 text, 512 heads and rounding, the zero end and the head sum are together the layout of one test format, **tar**; the base-128 numbers are how **wasm and midi** write numbers. If one of these is learned, that says the parts were well chosen for it, no more. `judge2.py` prints which entries each learned format rests on, and flags those with no development origin.

**Not done.** Engine 2 has not been run on any of the 12 formats of FORMAT-1's test. It was developed on the 8 development formats and on formats drawn at random by `invent.py` (records with nested entries, tables with counts, blocks with text numbers and sums).

**Run.** `run2.py OUT` once on all 20: the same seed files, test files, changes and 20,000 questions as FORMAT-1 (it stops if a test answer or the length of a stored list differs; FORMAT-1 did not store the test inputs, so the equality of about 1,000 parser answers and their file numbers per format is the only check that the files are the same), 3 builds. Then `judge2.py OUT`.
**LEARNED** and the second parser: FORMAT-1's bars, unchanged (mean >= 0.90, each build >= 0.85, ahead of the best rival by 0.05 or with at most half its error, interval above 0). Rivals: FORMAT-1's ten, their answers reused, plus FORMAT-1's engine and engine 2 without questions. Like every rival, FORMAT-1's engine is read at its best cut-off on the test, where FORMAT-1 itself read it at 0.5; that can only make the bar higher.

**GO ON if at least 3 of the 16 formats that FORMAT-1 did not learn are learned. Otherwise STOP.** GO ON means only: propose to Lee a test on formats that nobody here has looked at. The count under the first bar, and which of the 16 are development formats, are printed beside it. A format learned by the half-error clause alone is reported as such. 16 formats are tried, so 3 learned is a weak signal. Learned formats that rest on entries without a development origin are named beside the count. A crash of the engine counts as "accepts everything". A rival's crash is printed.

**Also printed, no bar:** `invented_run.py 1000 12`: 12 fresh draws of each of the 4 invented kinds, engine 2 against FORMAT-1's engine. The maker and the engine come from the same hand, so this shows that the search works where the parts suffice, nothing more.

**Development, disclosed** (`r2dev`, this code): png, bmp and wav are again above 0.90 (png 0.961, bmp 0.998, wav 0.992; but against FORMAT-1's engine as a rival only bmp counts as learned here, and that comparison decides nothing, since the 3 are counted among the 16); of the five development failures **none** is learned: gif 0.596, gzip 0.693, jpeg 0.658, lz4 0.547, bplist 0.722. The new engine was already seen to fail on these five, so the 3 would have to come from the 11 others, the spent test formats whose results informed the parts.
Invented formats during development: nearly all at 1.00 after repairs made while looking at them; farblocks seed 6 still fails (0.69).

**Prediction.** GO ON 20%. Likeliest: tar, wasm; then tzif.

No change of bar, method or data after the start; no second run. A crash of the runner may be fixed and disclosed. **Stop:** report to Lee, whatever the outcome.

**Rev 1**, before any run on the 12 test formats, from CF and the red team (RT-45): menus listed with their origin, "searched" replaced, entries flagged in the verdict, the length check, the cut-off sentence, the weak-signal sentence. engine2.py is unchanged. **Rev 2:** three rows of the table that were missing (red team), the first also named by judge2.py; no other change.
