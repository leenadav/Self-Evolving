"""The contradiction check (UNI-1). A rule says 'violated' on an item (viol(item, view) is True); the checker says 'accepted'.
A rule violated mostly on accepted items is contradicted. Rule objects need .viol, .n, .bad (counters the check fills).

`CHECKS` is a registry so that another check can be plugged in under its own CF gate (probe-and-prune, M1's note): a rule is dropped when a change
that breaks it is accepted. Only 'mostly_accepted' (engine 2's own check) is implemented; 'probe_and_prune' is a declared hook that raises."""


def mostly_accepted(rules, items, answers, view, tolerance):
    """Counts n (rule fired) and bad (fired but the checker accepted) on each rule; returns the rules to drop:
    those with bad/n > min(tolerance[0], tolerance[1] * base), base being the share of items the checker accepted.
    The tolerance is the field's, given by its adapter config (a noisy checker needs a different one); the core holds no default."""
    for k in rules:
        k.n = k.bad = 0
    for x, ok in zip(items, answers):
        V = view(x)
        for k in rules:
            if k.viol(x, V):
                k.n += 1; k.bad += ok
    base = sum(answers) / len(answers)
    return [k for k in rules if k.n and k.bad / k.n > min(tolerance[0], tolerance[1] * base)]


def probe_and_prune(rules, items, answers, view, tolerance):
    raise NotImplementedError("hook only: probe-and-prune becomes the core check in a separate change with its own CF gate")


CHECKS = {"mostly_accepted": mostly_accepted, "probe_and_prune": probe_and_prune}


def contradicted(rules, items, answers, view, tolerance, check="mostly_accepted"):
    return CHECKS[check](rules, items, answers, view, tolerance)


def prune(rules, sample, ask, view, tolerance, say=lambda *a: None, indent="", rounds=2, check="mostly_accepted"):
    """`tolerance` is the field's (required). Up to `rounds` passes: draw changed items with sample(pass_no), ask the checker, drop what it contradicts. Returns the rules that stand."""
    for it in range(rounds):
        xs = sample(it); y = ask(xs)
        if not xs:
            return rules
        out = contradicted(rules, xs, y, view, tolerance, check)
        for k in out:
            say(indent + "dropped, contradicted %d of %d times: %s" % (k.bad, k.n, k.text[:160]))
        rules = [k for k in rules if k not in out]
        if not out:
            break
    return rules
