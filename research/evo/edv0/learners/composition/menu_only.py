"""Arm 5, the MENU-ONLY rival (RULE A3 item 5, RT W6): the byte-rule learner's structure-free path. Hosted on byte_rules.py UNCHANGED: only guess() is overridden, to run the two
stages that use the SUPPLIED menu's per-position and size kinds alone (byte values per position probed with changed copies, then size rules) and none of the structure search
(jumps, checksums, records, inside). Declared reading of "the adapter's SUPPLIED kinds with a trivial fit at the same budget" (Engineer; the rule gives no more detail): the
rival the structure search has to beat. Same questions budget, same seeds, same menu and maker; K = 0 (the rival never fits on a confirmation set, RULE line 133)."""
from learners.composition.byte_rules import ByteRuleLearner


class MenuOnlyByteRule(ByteRuleLearner):
    def guess(self):
        self.chain = None
        self.stage('bytes'); self.probe_bytes()
        self.stage('sizes'); self.sizes()
