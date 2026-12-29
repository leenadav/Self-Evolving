# LLM proof of concept: rule, written before any test format was run

29 Dec 2026. DEV ONLY, exploratory, not counted. Lee asked for a POC in a separate test version (branch only). One author wrote the formats, the language and this rule,
and there was no outside review before the run, so nothing here supports a claim beyond "worth or not worth a proper test".

**Question.** Does a small offline language model, writing rule shapes for the one engine (core v1 29df5b38, unchanged), find hidden rules that the engine misses,
and does it do better than a random writer in the same language?

**Set-up.** A writer states a shape (one Python expression with holes for positions and constants). The engine finds the numbers from 5 example files, demands
evidence against luck, and asks the checker. Same for every writer. 20,000 questions per format in every arm; the composition learner is on in every arm.

**Test formats.** `test_formats(100, 2)`: 24 formats, 48 hidden relations, each of 12 families 4 times. The families were written before any model output was seen;
the prompt, grammar and solver were tuned only on the 4 dev formats (families D1-D4). No real format, sealed or reserved data is involved.

**Arms.** `off` (LLM switched off); `random` (40 random shapes); `mini2` (MiniCPM5 2B, 4 bit, 1.6 GB file), at most 40 shapes;
`randomtime` (1000 random shapes: about the computer time one LLM arm needs for writing, all cores counted, or less).

**Choice of model, on the dev formats** (relations found of 8): off 0, random 3, Qwen3.5 0.8B 1, Qwen2.5-Coder 1.5B 1, MiniCPM5 2B 3. The lightest that finds as much as
`random` goes to the test: MiniCPM5 2B. Qwen3 0.6B wrote mostly empty rules and was dropped by eye. After this table one line of the solver changed (an unknown added constant
is now also tried next to an unknown factor), for all writers alike.

**Second change before any test result** (from the dev run of `randomtime`, where only 0.745 of valid files were accepted): the learner now also asks the checker about
copies with a single change, and drops a rule that an accepted copy breaks. For all writers alike. The test shapes were being written by the model at that time;
writing does not depend on this code, and no test score existed.

**Measure.** A relation is FOUND if the engine then rejects at least 90% of files that break only it, and still accepts at least 95% of valid files. Out of 48.

**Reading, fixed now.** Intervals: 90%, bootstrap over the 24 formats, of the paired difference in relations found.
1. The LLM adds to the engine: LLM arm minus `off` has its low end above 0.
2. The LLM is worth more than chance: LLM arm minus `random` has its low end above 0.
3. The LLM is worth its cost: LLM arm minus `randomtime` has its low end above 0. If it does not, say so plainly: a random writer given the same time does as well or better.
Mean share of valid files accepted is printed for each arm; below 0.95 the arm is called unsafe.
All arms and all families are reported. One run; no re-run after seeing results, except a crash, disclosed.

**Prediction.** 1: yes, 90%. 2: yes, 75%. 3: no, 80%.

**Stage 2, ranker** (jevos-v4, a local open yes/no model): over one fixed pool of 1000 random shapes and the same 24 formats, it is useful if the mean number of shapes tried
until a relation is caught is below the lowest 5% of 200 random orders, AND below "shortest first". Prediction: 35%. In this engine trying a shape costs time, not
questions, so this measures saved computing, not saved questions.
