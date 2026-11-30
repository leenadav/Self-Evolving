# Prereg: two library edits in sequence (M12)

**FROZEN rev 1** (30 Nov 2026, math lane). This file and `lib_lib.py` are hashed in `PREREG_LIB_LIB.sha256` and
committed before the run. Public demo pool only.

## 1. Question
The 51 demo tasks still open after library-then-rev-1: do they need **two** borrowed primitives? Step 1 is the clean
library partials (the same as `lib_compose.py`, 22 of the 51 have one). Step 2 is a full library fix of the edited
engine, for the best 3 partials, in the same frequency order.

## 2. Predictions
- P1: at least **2** of the 51 become covered (train and holdout).
- P2: the holdout pass rate is at least 0.8, if at least 3 fixes pass training.
- P3: step-2 checks total under 400,000.

## 3. What it would mean
P1: some gaps need several borrowed primitives, and the library operator composes with itself. Search depth is then
a lever for M2. A miss: what remains on demo is outside every source tried (rev 1, cross-chain primitives and their
pairs), so the next step is a new primitive source, not more search.
