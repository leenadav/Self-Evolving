Learning explicit rules of a file format from a parser's accept/reject answers. FORMAT-1: RULE.md, RESULT.md (1 of 12). FORMAT-2: RULE2.md, RESULT2.md (0 of 16). All 20 formats are used up: development data only.

**Set-up** (Go and Python 3): `python3 -m venv venv && venv/bin/pip install -r requirements.txt`; `cd oracle && go build -o oracle . && go test -c -fuzz=FuzzOne -o fuzz.test .`
**Stored scores**, needed by run2.py: `out/dev2/` (8 formats) and `out/final/` (12 formats) beside `py/`. They are in the project's folder: `newhost/format1/dev2`, `newhost/format1/final`.
**Run** from `py/`, always with `OMP_NUM_THREADS=1` (otherwise the processes slow each other down a lot):
- one format while developing: `../venv/bin/python run2.py ../out/NAME gif bmp`. Builds already in the folder are kept, so use a new folder after changing the engine.
- all 20: `run2.py ../out/NAME`, then `judge2.py ../out/NAME`, which wants all 60 files (or the 8 formats of dev2). About 20 minutes on 4 cores with engine 2.
- another engine: replace `Engine2` in run2.py by a class made as `E(oracle, seeds, random, say)` with `.predict(bytes)` and `.rules` (each with `.text`). The rivals' scores are reused, not run again.
- FORMAT-1's own runner, rivals included: `run.py dev OUT`, then `judge.py OUT`. OUT must not exist.
- invented formats: `invented_run.py FIRST_SEED N`. They come from the same hand as engine 2, so they show only that a search works.

**Known traps**
- run2.py stops if a test answer differs from the stored one. It rebuilds such a test up to 5 times, because an input near the parser's 3 GB limit can be answered differently now and then (suspected on pcap, not reproduced).
- A parser that dies counts as a rejection. Asking beyond 20,000 questions raises an error, which counts as "accepts everything".
- judge2.py leaves out png, bmp, wav and pcap from the count and prints "of 20" where the count is of 16. The flags for menu entries fit engine 2's rule texts only.
- The seed files, test files and makers are in `run.py`, `devfmt.py` and `finalfmt.py`; an engine must not read them.
