"""The protocol checker field's settings (PROTOCOL_CHECKER_RULE rev 0.18). SUPPLIED knobs, fixed by sha in the FREEZE_SET before the first scored run;
none is chosen from this field's dev scores."""
BATCH = 64                    # questions per round trip to the isolated matcher (the core Checker sends at most this many at once)
BUDGET = 20000                # questions per family per build, all roles (rule A1)
TOLERANCE = 0.0               # deterministic checker: contradiction tolerance t = 0 (rule A1)
TRANSPORTS = ("tcp", "udp")
MAP_ENV = "PCHK_FAMILY_MAP"   # path of the local token-to-family file (tokens, tab, detector name; never in git); read at run time
BIN_ENV = "PCHK_XMATCH"       # path of the isolated-matcher binary; handed to the oracle only, never to an arm
