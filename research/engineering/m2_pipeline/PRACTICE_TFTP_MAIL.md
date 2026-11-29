# Practice knockout: TFTP "mail" (2026-11-29)

The only practice target allowed is the knockout that was already disclosed and excluded from the draw (coordinator ruling at 08:07). It is described in `contracts/falsification/AMENDMENT_V5_K_MODE.md`: D0 with the transfer mode "mail" removed from the TFTP request validator.

**How T was built**
- Built from the disclosed description only. No verifier or k_control code was read.
- One line was changed in the D0 tree at protocol-detector 352b00c: the `case "octet", "netascii", "mail":` line lost `"mail"`.
- It was built with the prereg rev-6 recipe and the pinned go1.27.4.
- T's sha256 is `b0162aace2602c23158e80ba44ffec689de2c3e47a04e68bbcd6a8bf59b2948e`. D0 is `d832e16c42133b794d1cccfd35a392af7e4ace24ff762aec97807f01e36d1d2e`.

**Result.** `interface_inputs.py run` over the frozen interface input list (`10cf81cea5a39b1102ee30b495fa226f2a7b03a5ed00583e3b1de6b1a0795107`, 12,667 inputs) gives **byte-identical answers for D0 and T on every input**. That covers the 5,193 open lab captures (123 of them TFTP) and the 7,474 replay cases. T's flips exist only among the falsifier's generated TFTP requests, which are not interface inputs.

**What follows**
- No system can see this gap through the interface, so M1 cannot find it and M2 cannot be exercised end to end on it.
- No inputs were added and M1 was not changed (coordinator ruling).
- For G-KO, a knockout counts as observable only over the frozen input list. The PI forwarded that to the protocol falsifier.
- M2 is exercised on toy targets and, next, on the M3 development-split tasks (#158).
