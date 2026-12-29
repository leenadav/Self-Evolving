"""The protocol checker field's settings (PROTOCOL_CHECKER_RULE rev 0.18). SUPPLIED knobs, fixed by sha in the FREEZE_SET before the first scored run;
none is chosen from this field's dev scores."""
BATCH = 64                    # questions per round trip to the isolated matcher (the core Checker sends at most this many at once)
BUDGET = 20000                # questions per family per build, all roles (rule A1)
TOLERANCE = 0.0               # deterministic checker: contradiction tolerance t = 0 (rule A1)
TRANSPORTS = ("tcp", "udp")
MAP_ENV = "PCHK_FAMILY_MAP"   # path of the local token-to-family file (tokens, tab, detector name; never in git); read at run time
BIN_ENV = "PCHK_XMATCH"       # path of the isolated-matcher binary; handed to the oracle only, never to an arm

# The token lists of SPLIT.md rev 2.1 (aa441ff2), as in adapter/traffic/config.py (origin: fable_b0.py 772bf462). Opaque sha8 tokens of the family labels; no name is stored here.
SEL_FINAL = ("0fb4af4a", "31e14d41", "f718933d", "1f744acf", "30bc3e44", "a478b456", "d3793acf")
SEL_DESIGN = ("0a12656f", "14df4932", "27db8e2f", "5804d612", "5a7b3d41", "6609654b", "878b041a", "9a881b9b", "a0680e7d",
              "ba7bfb15", "cbe2275d", "d6f84577", "dcc94faf", "f07ca109", "fa10610a")
TRAFFIC_SHA256 = "a2e4836492fda525a33bb181e9f7a0b304e1cae35ae52d41b8d483821e45351f"   # the registered dev traffic file (full sha256)
SPLIT_SHA8 = "4fcb1aa5"                                                              # split.json (Baselines, unit to half, message sha to unit)


def confirm_label(token, build):
    """The label of the core's confirmation draw rng (core v1.1, RT55): field, family token and build, so two builds never share a draw. The rule's rng label."""
    return "protocol-checker confirm %s %d" % (token, build)
