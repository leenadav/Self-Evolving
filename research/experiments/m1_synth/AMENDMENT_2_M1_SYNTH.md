# Amendment 2 to PREREG_M1_SYNTH: the run pattern and custody of the sealed pools

Draft by the Theorist, to go on the stage-2 freeze card's change list with Amendment 1 (no separate card). It changes no hypothesis, threshold, arm or analysis. It adds to section 10 (freeze and custody) the run pattern the contract falsifier confirmed, the same as in PREREG_E_CUM section 4.

## B1. Run pattern (added to section 10)

- The key holder runs the arms in its own container from hash-frozen arm trees and checks each tree's hash at run time.
- Builders never receive sealed material. Only counts and hashed reports cross the shared mount.
- Arm child processes run under `setpriv` with a distinct high uid. `unshare -U` does not separate uids and is not accepted.
- The HMAC key lives in the harness uid only.
- A binding test runs before each batch: an arm-uid open of the hidden file, the HMAC key, the oracle log and another arm's directory must each fail with EACCES. Its output is hashed into the seal.
- The contract falsifier's audit points run on the key holder's hashed logs.

## B2. Loss of the container

The sealed pools live only in the key holder's ephemeral container. If the container is lost before a decisive run, the pools are re-drawn from a new salt before any decisive run and the new commitments are hashed; no arm result may precede the re-draw. A loss after a decisive run has started invalidates the unfinished run, which is reported and not repaired.

## B3. Process

Hash goes in the `amendment_2` slot of FREEZE_M1_SYNTH.md at merge. The contract falsifier reads it. Nothing else changes.
