# LLM proof of concept: result. The model works offline inside the engine, but adds no more than a random writer

30 Dec 2026. DEV ONLY, exploratory, not counted. Rule: RULE.md (44e0c9e, changed once in c1ac396 before any test format was solved). Core v1 unchanged (29df5b38).
One author made the formats, the language, the solver and the rule; nobody outside reviewed them before the run. No crash, no re-run. No network call in a run, no spend.

| arm (24 invented formats, 48 hidden relations) | found | valid files accepted | formats below 0.95 | computer time per format |
|---|---|---|---|---|
| `off`, engine alone | 0 | 1.000 | 0 | 1 s |
| `mini2`, MiniCPM5 2B, up to 40 shapes (861 in all) | 9 | 1.000 | 0 | writing: median 105 s on 4 cores; solving 5 s |
| `random`, 40 shapes (960 in all) | 9 | 0.979 | 2 | 9 s |
| `randomtime`, 1000 shapes | 12 | 0.803, unsafe | 10 | 312 s on 1 core |

By the rule (90% interval of the paired difference, bootstrap over formats):
1. LLM minus `off`: +9, 5 to 14. **Yes, the added part finds relations the engine alone misses.**
2. LLM minus `random`: 0, -5 to 5. **No sign that the model is better than chance.** The gain in 1 belongs to the new language and solver, which we supplied, not to the model.
3. LLM minus `randomtime`: -3, -11 to 5. **Not worth its cost here.**

Predictions: 1 and 3 held, 2 (75% for yes) did not.

**What else the numbers show (not in the rule).** `randomtime` catches 28 of 48 relations if one ignores the wrong rules it also lets in; those wrong rules refuse valid files
in 10 formats. So with many ideas the limit is telling a right rule from a nearly right one, not a lack of ideas. The LLM let in no harmful rule on these formats; it also
had far fewer tries, so this is no evidence that it is more careful. Neither the model nor the 40-shape control found the relations about the body (largest byte, spread, number of different values,
number above 127), though the model wrote shapes with `max` and `min`.

**Stage 2, ranker** (jevos-v4 8 bit, 0.9 GB, 41 ms per shape). 27 of the 48 relations are caught by some shape of the fixed pool of 1000. Mean number of shapes tried until caught:
ranked 175, random order 216 (5% to 95% of 200 orders: 117 to 328), shortest first 372, reversed ranking 411. **Not useful by the rule:** 175 is inside the range of random orders.
It leans the right way (the reversed order is worse than chance), but 27 cases cannot settle it. Prediction was 35% for useful.

**Limits.** One small model, one prompt, one draw per format, 4 relations per family. The model's answers were held to a grammar; without it, the smallest models wrote mostly unusable lines.
A bigger model was not tried in the test. The shapes the model writes hardly depend on the example files.
The `randomtime` comparison uses one core for the solver and four for the model, so the model had about as much computer time or more.

**Choice of model, on 4 development formats (8 relations):** Qwen3.5 0.8B found 1, Qwen2.5-Coder 1.5B 1, MiniCPM5 2B 3, random 3, random 1000 8.

Weights (sha256): MiniCPM5-2B-Q4_K_M.gguf ec2d5801640099e97d8d7e8003ad4d81f336e757811f03a26173dddf386602fd (openbmb, Apache-2.0);
jevos-v4-q8_0.gguf 7fbb74c20533447d9d01a6642315badf112229551eb48192ff7047e64e5cc76c (feder-cr, MIT). Runtime: llama-cpp-python 0.3.38. The model's shapes: `written_test_mini2.json`.
