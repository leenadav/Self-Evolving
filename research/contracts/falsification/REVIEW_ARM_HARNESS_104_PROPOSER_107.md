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

D-069 (knockout revision): not yet visible on any branch; I will review it when it is pushed.
