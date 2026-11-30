# Prereg: a library partial, then a grammar rev-1 edit (M12)

**FROZEN rev 1** (30 Nov 2026, math lane). This file and `lib_compose.py` are hashed in `PREREG_LIB_COMPOSE.sha256`
and committed before the run. Public demo pool only.

## 1. Question
#257 showed that clean partials compose greedily within rev 1, and `RESULTS_LIBRARY.md` showed that cross-chain
primitives reach gaps outside rev 1. Do the two compose? This would mean a gap that needs a borrowed primitive
**and** a local repair, for example a borrowed checksum atom with a wrong offset or constant. Targets: the 55 open
tasks the library does not cover. Step 1 keeps clean library partials. Step 2 runs the rev-1 single-edit space on
the best 3 of them.

## 2. Predictions
- P1: at least **4** of the 55 become covered (train and holdout).
- P2: at least **15** of the 55 have a clean library partial.
- P3: the holdout pass rate of training passes is at least 0.8.

## 3. What it would mean
P1: operators compose across sources (host grammar and harvested primitives), and M2's space constructor should
chain them. A miss on P1 with P2 holding: library partials exist, but the remainder lies outside rev 1 too.
A miss on P2: library primitives act whole or not at all.
