# T task source: key holder's commitments (hashes only)

Written 2026-11-29 by the protocol falsifier before any run on a sealed pool. No pool, salt, seed or claim is in the repository.

## Custody copy of the generator
Copied from the shared mount into the key holder's 0700 custody and checked against its manifest.
- MANIFEST.sha256: 1945f1bbe7af15555c3f65c7b7a106b0156a5c17dfc693c474f577539ae0b6b5
- taskgen.py: 66ad5c1c46e229d05fd35e38880469bd14ee265832ca89a555ce691c6f3dd54f
- check_pool.py: d9584df0f693ad96040afdeff42f73377ee3d1c9d4caab67e502cef3980c427f
- INTERFACE_PUBLIC.md: 2cd1456ece9f5e198e6dedbd8f3117a51a53b13100f9bbf14e0e1bfa50aa7007
- README.md: 6d2d258b8ad60a6807182f103a7fb4694518d67775cef4bd90d422867c0982e0

## Draw conditions
Python 3.13.18, `env -i`, no network namespace, `-I -B`; output on tmpfs, then moved to custody. `--self-test` ok. Every pool passed `check_pool.py`.

## Salt
sha256 of the 32 raw salt bytes: c6fd3bc020413118db3651f73dde4a17e8fd2f722b2f5d8637531d69831c1fa6. Seeds are "Tsealed-<k>-" followed by the salt hex; the salt stays in custody.

## Pools (sha256 of each pool's MANIFEST.sha256, 160 tasks, 40 chains each)
| Pool | Manifest sha256 | Use |
|---|---|---|
| public-demo | ab21d8bb28601824606a069d2f6f56f5c4999c5519fe6d16a6672334b11e9270 (matches the author's published value) | public dev split |
| sealed 1 | b17b8ac89a8d74ed94ee2d4dde3c8debdc51d5299f3cab3e502e40a74f3c883e | sealed, decisive |
| sealed 2 | 70070c382e63f5687d22d0639f4ce0304589cdac209be08fb31610563d221243 | sealed, decisive |

## Disjointness (counts)
Distinct engine hashes: demo 160, sealed 1 160, sealed 2 160. Overlap demo and sealed 1: 0; demo and sealed 2: 0; sealed 1 and sealed 2: 0.

## Not done yet
Level labels (MF9) are not yet assigned; the commitment list for E-CUM is not yet frozen.
