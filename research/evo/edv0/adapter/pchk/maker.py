"""The protocol field's confirmation-draw maker (RULE rev 0.39, A1 "confirmation draw rule"). Pure function of the engine's rng, which core v1.1 seeds from the adapter's
label alone (adapter.pchk.config.confirm_label); it holds no learning code and never sees a test item.
One draw: with probability 1/3 the base is a train-half original of another SEL-DESIGN family (on the same transport as X: the checker sends every question on one
fixed transport), else a train-half original of X (seeds included); then half of the draws use the base as is and half apply the core's generic changed-copy maker
(adapter.format.adapter.mutate). Declared reading: the "half as is, half changed" split applies to the other-family third as well. Draws that repeat an earlier question are
skipped by the engine (disjointness from every propose and repair question) and counted there."""
from adapter.format.adapter import mutate


class ConfirmMaker(object):
    def __init__(self, own, other):
        """own: train-half originals of X on X's transport (bytes, distinct, in order); other: train-half originals of the other families on that transport (bytes, in token order)."""
        if not own:
            raise ValueError("no train-half original of X to draw confirmation items from")
        self.own, self.other = list(own), list(other)

    def __call__(self, seed, seeds, rng):
        # the engine's own choice of `seed` is ignored: it came from the seeds only, and the draw must range over X's whole train half and the other families' (RULE)
        third = self.other and rng.random() < 1.0 / 3
        base = rng.choice(self.other if third else self.own)
        if rng.random() < 0.5:
            return base
        return mutate(base, self.own, rng)
