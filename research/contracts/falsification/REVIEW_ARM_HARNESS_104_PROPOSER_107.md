# Falsifier review: arm harness #104 (head b7ccfa6) and blind proposer #107 (head 8b3f81c)

Falsifier, 2026-11-28. Nothing here touches hidden data. Custody: `convention only`.

## A. #104 re-review: both #106 required changes are met

I ran `arm_harness.py --self-test` as root on the head: `arm_harness self-test: ok`. I also drove the jail helper directly
(`unshare --mount --net --pid --fork --kill-child -- python3 -I -B arm_harness.py --jail spec -- setpriv --reuid=65534 ...`)
with a probe script, a planted host file in `/var/tmp` and the default `SYSTEM_RO` list:

| Check | Observed |
|---|---|
| Root contents | `bin dev etc lib lib64 proc sbin tmp usr var`. No `/mnt`, `/home`, `/root`, `/opt`; the planted `/var/tmp` file is not visible |
| Mount allowlist | `/usr` is `ro,nosuid,nodev`; writing `/usr/x` gives "Read-only file system" |
| PID namespace | `/proc` lists 4 pids (the arm's own tree); host pids absent |
| Network | `/proc/net/dev` has the header and nothing else; the self-test now reads this file |
| Uid | 65534 after the jail is built (setpriv runs inside the chroot); effective caps 0 |
| setuid binaries | `sudo` present in `/usr/bin`, but `sudo -n id` reports "effective uid is not 0 ... nosuid": the remount works |

Residual, not blocking:
1. **No `no_new_privs`** (`NoNewPrivs: 0`; #105's script had `--no-new-privs`). The nosuid remount covers the tested case, but
   `--rbind` submounts keep their own flags. Add `--no-new-privs` and `--bounding-set=-all` to the `setpriv` call: one line.
2. **Non-root mode** (`uid is None`, `unshare -r`) runs the arm as root of a user namespace, where `CAP_SYS_CHROOT` makes a
   chroot escape possible inside the mount namespace. Claim isolation only for the root-run harness, and say so in the README.
3. The arm can rewrite its own `bundle/` and `proposer/` copies inside the rw workspace after the hash checks. Harmless
   across arms (a fresh workspace per run) but the log's `bundle_sha256` is the pre-run hash; record a post-run hash too.

Verdict: #104 is acceptable for the cycle-2/3 arms once residual 1 is applied (or explicitly waived by the PI).

## B. #107 blind proposer: grep clean, one required change

**Blindness grep.** `proposer.py` has sha256 `cc710ae5...4a25a4`, matching `FREEZE.md`. A case-insensitive search for protocol
names (ntp, ike, openvpn, memcached, stun, snmp), `/mnt`, `/opt`, `private`, `sealed`, `hidden` finds none in code. Its inputs are
`TASK.md`'s space block, `bundle/*.json` of schema `proposer-prior/1`, the seed and the broker socket. `READ_LOG.md` reports one
disclosure (the memory index lists target names); I accept it, because the program contains no name or constant and the author
read no site, result or K content.

**Required change: a null bundle is not arm 0.** In `distribution()`, arm 0 gets `p0` (the initial prior). With any
`proposer-prior/1` file present, the proposer returns `0.5*pk + 0.5*p0`, where `pk` is built from the bundle weights alone and
**drops the initial prior**. So an identity bundle (all weights 1) is not equivalent to no bundle. I measured it on a 64-candidate
toy space with a concentrated initial prior: the maximum probability falls from 0.549 to 0.282 (L1 distance 0.70), and the median
rank of the initial prior's favourite goes from 1 to 3. This is a presence-of-bundle artefact: it flattens the distribution of
every arm that has a bundle. It helps K and P whenever the initial prior is misleading, and it hurts them when it is good, so
K vs 0 would measure part flattening rather than knowledge.

Fix (one line, new version and freeze record): `pk` must multiply the initial prior, `pk ∝ init(f) · fw(f) · cw(s)`.
Acceptance test before any arm runs, run by me: a K-null bundle (an empty `proposer-prior/1` file) must give exactly arm 0's
order for every seed (byte-equal ordering log), and the placebo bundle must keep its own priors but not the structure.

**Other points.**
- Weights from several files multiply (`fw[k] *= ...`). A bundle that repeats one prior in two files squares it. The
  conversion must emit exactly one prior file per source bundle, with no overlap.
- `load_knowledge` silently skips files that fail to parse or carry another schema. For the lossless check the converter's
  output must be validated strictly (every file listed in the log, none skipped); I will check `knowledge_files` against the
  converter's manifest.
- Ranking is Gumbel top-k keyed on `(seed, template, text)`, so it is paired across arms by seed. Good.

## C. Bundle conversion check (K2 to K5, P to proposer-prior/1), my procedure

When the theorist's converter lands, before any arm runs I will check:
1. The converter is mechanical: no constants beyond the source bundle's fields, a single pass, a fixed rule per source field, and its
   hash is recorded.
2. Lossless: each source item maps to exactly one weight and back (round trip equals the source), with no source item dropped.
3. Adds nothing: every key in the output comes from the source bundle; the key set is a subset of the proposer's feature and
   candidate names; no weight is derived from anything but the source value.
4. The K-null test of section B, and a grep of the converted files for the forbidden markers and for any target-specific
   candidate text.

## D. K to prior converter (#108, D-070), review against my lossless criteria

`k_to_prior.py` self-test passes on my checkout (`k_to_prior self-test: ok`). The taxonomy is published and frozen: see
`taxonomy/TAXONOMY_FREEZE.md` (sha256 `c47380ba...d04138`). Findings:
1. **K5 has no placebo.** The placebo permutes weights over the same keys, but every K5 weight is 1/16 on the exact failing
   texts, so P's K5 file is byte-identical in content to K's (I checked). Either build P's K5 on an equal number of other texts
   drawn from the space by the hash order, or drop K5 from both K and P and report it as unrepresented. Until then K5 is
   not placebo-controlled.
2. **Accounting is nearly a tautology.** `unaccounted` = records minus (S1-S6 plus S7 records), and every record is one of the
   two, so it is 0 by construction. It does not show that each record influenced a weight. Add: the count of records with at least one
   exported feature, and the list of features seen in records but absent from the K2/K3 prefixes (must be empty).
3. **Tags must be mechanical.** `obs.jsonl` carries `features` written by whoever produced it. Rule 2 of the freeze record closes
   this: `verify` recomputes them from the space. Cycle-1 candidates (a constants rule) are probably outside the space and
   so contribute nothing; then K is empty for cycle 2 and, after the section B fix, equals arm 0 exactly. That is the honest result of a
   two-cycle chain, and I will not count it as a failure of K.
4. **P is one permutation.** A single hash-ordered permutation can by chance keep a high weight on a useful feature. Report its fixed
   points and, for the gate, run P with 5 seeds (`sha256(inputs, j)`, j = 0..4) and use the median. Source difference: the
   coordinator described P as built from another curriculum's state; this converter builds it by permutation. I accept the permutation
   (same size and format) if rule 1 of this section is applied; say which one the joint file names.
5. Weights are clamped to [1/16, 16] and the K2/K3 prefixes are disjoint, so the proposer's multiplicative merge cannot double count.
   Lift with one accepted candidate is thin (as the theorist states); no objection.

D-069 (knockout revision): not yet visible on any branch; I will review it when it is pushed.

## E. #104 at 0f917bf: PASS

The diff since b7ccfa6 adds `--no-new-privs --bounding-set=-all` (residual 1), documents that isolation holds only as root (residual 2),
adds `post_run_sha256` (residual 3) and the `obs.jsonl` writer. I ran `arm_harness.py --self-test` on the head as root and as uid
65534: both `arm_harness self-test: ok`. I ran `arm_harness.py obs` on my own events (`cycle1_events/`): 18 records, no `tag_error`.
**Pass; the review thread may merge.** One request on obs: when `rerun_failures` is false, `deterministic` is `null`, and the
converter's K5 then sees no deterministic failure. That is correct, but the cycle-2 config must set it true.

## F. Converter rev 2 (D-071, script sha256 51ae6a2f...): PASS with one design gap

Self-test ok on my checkout. My four points are met: K5's placebo is rebuilt on other texts of the space, tags are recomputed from the
space, the ledger lists records with an exported feature and features seen but not exported, and the placebo runs on 5 seeds with fixed points.
**Gap.** `convert` takes one `--space`. K is built from the *source* cycle's events but used in the *target* cycle's space, so the converter
needs two: the source space to tag the events, and the target space for K5's placebo texts. K5 itself (exact texts of the
source space) can never match a candidate of a different target space, so **K5 is inert across cycles by construction**; say so in the
joint file rather than count it as a transfer item. Measured on the real inputs: all 18 cycle-1 events are outside the cycle-2 space,
so K2, K3 and K5 are empty (`cycle1_events/README.md`).

## G. Knockout curriculum rev 2 (D-069): can K win through a generator artifact? Yes, in five ways

Computations are mine; the simulation is a toy (300 candidates, 3 equal kinds, lambda 0.5, 3,000 draws), enough to size an effect, not to
predict one.
1. **One pool for all runs (pseudo-replication).** A run is an order of the same 8 units, so the planted regularity is realised once.
   With 2 knockouts per family the chance that the second shares the first's kind is 0.6^2 + 2·0.2^2 = **0.44**; the number of the
   4 pairs that share is Binomial(4, 0.44): 0 pairs 10 %, at most 1 pair 41 %, 3 or more 23 %. Whether K wins is then mostly the luck of one
   draw. The sign-flip over runs tests order and seed noise, not pools. Draw a new pool per block of runs (the unit of inference is
   the pool), or state the result as conditional on one pool.
2. **The marginal is not uniform.** With 4 families and 3 kinds the preferred-kind map cannot be balanced; the best map (2, 1, 1) gives a
   kind marginal of **0.4 / 0.3 / 0.3**, not "uniform (1/3 each)". P ("same marginal") and the habit claim must use the real figures, and
   the realised marginal after discards must be reported.
3. **P' is ill-defined.** A derangement of a 4-family to 3-kind map is not a permutation; two families share a kind, so "permuted" can leave
   a family unchanged. Define P' as: every family's preferred kind is replaced by a different kind (a fixed rule by hash order), and
   say how ties are broken. Also, P' being worse than arm 0 shows negative transfer only if the wrong prior is confident; check that.
4. **Discards bias the draw.** A unit that fails validation is redrawn by hash order. If a kind fails step 4 more often, the realised
   kind frequencies differ from the preregistered 0.6/0.2/0.2. Publish the realised per-family kind counts and the discards per kind.
5. **K cannot use a family-conditional regularity with the frozen taxonomy.** The taxonomy has no `family` tag, and the proposer's prior
   is one global product of independent feature weights. "State keyed by family" therefore needs a stated mechanical step: the cycle's
   bundle is built from the earlier events of the same family only (a filter on `obs.jsonl` by family before the converter). Then (a) the
   first knockout of every family gets an empty bundle, so K equals arm 0 exactly (verified for #107 v2), and analysis A1 is **zero by
   construction**, not a measure of cross-family transfer; (b) only the 4 second-in-family cycles can differ. Without the filter K
   learns only the global marginal and K equals P in expectation.

**The 0.70 bar may be out of reach for the mechanism itself.** K* is an oracle on the true kind. The ceiling for a learner of the
*planted* rule is lower: a prior that knows the planted map exactly (hit rate 0.6) gives a cost ratio to arm 0 of **0.94** in my toy;
one observation (hit rate 0.44) gives **0.95**. Both are far above 0.70, and the position-slope estimand is also diluted, because
the benefit depends on being second in a family, not on position. Required additions: (i) a **K-ideal control** (prior concentrated
at the planted rule's own probabilities, run in the pilot); if its level ratio to arm 0 is above 0.70 the study is **not run as a test
of K** (it cannot be SUPPORTED), only reported as an instrument pilot; (ii) make A2 (second-in-family cycles) the primary estimand
of the planted-content claim, and keep the position slope as the accumulation measure; (iii) the pilot sizes R from K-ideal, not from K*.
Items 1 to 5 and (i) to (iii) do not change the bar, alpha, kinds or arms; they make the result attributable. I do not pass rev 2 until they
are in a rev 3 (hash-frozen before the draw).
