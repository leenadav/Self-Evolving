"""Protocol checker adapter: one family's items on ONE transport, as plain byte strings (the item type the byte-rule learner reads).
Pure functions and a thin wrapper; it holds no learning code. The family's primary transport is the one on which most of its train-half originals sit
(ties: the order of config.TRANSPORTS); items of the other transport are not given to a learner on this view and are counted by the caller."""
from adapter.pchk.config import TRANSPORTS


def primary_transport(items):
    """items: [(transport, bytes)] -> the transport with most items (ties: tcp before udp). None for an empty list."""
    n = {t: 0 for t in TRANSPORTS}
    for t, _ in items:
        n[t] += 1
    best = max(TRANSPORTS, key=lambda t: (n[t], -TRANSPORTS.index(t)))
    return best if n[best] else None


def on_transport(items, transport):
    """The bytes of the items on `transport`, in order, distinct."""
    out, seen = [], set()
    for t, b in items:
        if t == transport and b not in seen:
            seen.add(b); out.append(b)
    return out


class FixedTransport(object):
    """Raw checker for the core's Checker: answer(list of bytes) -> list of bool, every message sent on one fixed transport."""
    def __init__(self, oracle, transport):
        self.oracle, self.transport = oracle, transport

    def answer(self, items):
        return self.oracle.answer([(self.transport, x) for x in items])

    def close(self):
        self.oracle.close()
