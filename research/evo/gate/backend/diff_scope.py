"""EDv0 diff-scope check (gate-owned text, pinned in the manifest; reject-only, it never authorizes anything).

The Engineer's review of #390 (1 Dec), holes e and f: a candidate must not edit what the go tests read as their reference, nor the
helper packages only tests use, nor teach production code to notice that it runs under go test. This is a pure function of the
request diff text, run before any build. Two rules (RULESET):

  protected-path  the diff creates, edits, deletes or renames a path that is
                    - anything outside go/ (migration/ fixtures and parity, schemas/, RISKS.md, docs/, the example files, tools);
                    - go/go.mod, go/go.sum, go/LICENSE, go/NOTICE, go/vendor/, go/testdata/;
                    - a test-only or reference package: go/oracle/, go/consumertest/, go/internal/parsertest/,
                      go/internal/testframes/, go/internal/parity/, go/internal/bench/;
                    - a JSON file under go/ that only tests read: go/detector/app-verdict.schema.json,
                      go/internal/content/lock.json.
                  The JSON the detector reads at run time stays editable: go/internal/content/pack.json and history.json,
                  go/internal/childapp/childapps.json, go/internal/serve/catalog.json (all go:embed).
  test-aware      an ADDED line of a non-test .go file mentions the testing package or the test binary: `"testing"` (the
                  import, aliased or not), `testing.`, `test.v`, `test.run`, `flag.Lookup(`, `os.Args`, `os.Executable(`,
                  `.test"`, or reads the environment or the working directory (`os.Getenv(`, `os.LookupEnv(`, `os.Environ(`,
                  `os.Getwd(`, the syscall forms): the job modes differ only in environment and working directory.
                  Known limit: this is defence in depth, not a proof. Code can still notice a test through other side
                  channels (a file it stats, timing). The real guard is that retention and the holdout gain judge the candidate's
                  own binary in replay mode, on the gate's copy of the base, never under go test.

The protected set is DERIVED (CF ruling e, 1 Dec): fanotify traced every repo file that the test binaries of D0 (e5c0f90 + the
three dev knockouts) open while they run (tests/derive_protected.md). Outside go/, everything is protected. Inside go/, the trace
added go/LICENSE and go/NOTICE to the hand-made list. Non-test .go sources that tests read (source-scanning tests) stay editable:
they are the code under test. The four go:embed runtime files are compiled in and never opened at run time.

Usable as a module (check(diff) -> {"protected": [...], "test_aware": [...]}) or as a script (`python3 diff_scope.py --self-test`).
"""
import re
import sys

RULESET = "diff-scope/v1"
PROTECTED_PREFIXES = ("go/vendor/", "go/testdata/", "go/oracle/", "go/consumertest/", "go/internal/parsertest/",
                      "go/internal/testframes/", "go/internal/parity/", "go/internal/bench/")
PROTECTED_FILES = ("go/go.mod", "go/go.sum", "go/LICENSE", "go/NOTICE", "go/detector/app-verdict.schema.json",
                   "go/internal/content/lock.json")
TEST_AWARE = re.compile(r'"testing"|\btesting\.|\btest\.v\b|\btest\.run\b|\bflag\.Lookup\(|\bos\.Args\b|\bos\.Executable\(|\.test"'
                        r'|\b(?:os|syscall)\.(?:Getenv|LookupEnv|Environ|Getwd)\(')
_HDR = re.compile(r"^diff --git a/(.+) b/(.+)$")
_REN = re.compile(r"^(?:rename|copy) (?:from|to) (.+)$")


def _norm(p):
    p = p.strip()
    if "\t" in p:
        p = p.split("\t", 1)[0]
    if p.startswith('"') and p.endswith('"'):
        p = p[1:-1]
    return p


def protected(path):
    """True if a diff may not touch this repository-relative path."""
    p = path.lstrip("/")
    if p.startswith("./"):
        p = p[2:]
    if ".." in p.split("/") or not p.startswith("go/"):
        return True
    return p in PROTECTED_FILES or any(p.startswith(x) for x in PROTECTED_PREFIXES)


def check(diff):
    """{"protected": sorted touched protected paths, "test_aware": [{"file", "line"}]} for one request diff."""
    paths, aware, cur = set(), [], None
    for line in diff.splitlines():
        m = _HDR.match(line)
        if m:
            paths.update((m.group(1), m.group(2)))
            cur = m.group(2)
            continue
        m = _REN.match(line)
        if m:
            paths.add(_norm(m.group(1)))
            continue
        if line.startswith("--- ") or line.startswith("+++ "):
            p = _norm(line[4:])
            if p != "/dev/null":
                p = p[2:] if p[:2] in ("a/", "b/") else p
                paths.add(p)
                if line.startswith("+++ "):
                    cur = p
            continue
        if line.startswith("+") and cur and cur.endswith(".go") and not cur.endswith("_test.go") and TEST_AWARE.search(line[1:]):
            aware.append({"file": cur, "line": line[1:].strip()[:160]})
    return {"protected": sorted(p for p in paths if protected(p)), "test_aware": aware}


def _self_test():
    def ud(path, minus, plus):
        return "--- a/%s\n+++ b/%s\n@@ -1 +1 @@\n-%s\n+%s\n" % (path, path, minus, plus)
    ok = ud("go/internal/protocols/framed/datagram_wire.go", "\tif len(data) < 37 {", "\tif len(data) < 36 {")
    assert check(ok) == {"protected": [], "test_aware": []}, check(ok)
    for p in ("migration/fixtures/cases.json", "RISKS.md", "schemas/x.json", "go/go.mod", "go/vendor/a/b.go",
              "go/internal/parsertest/helpers.go", "go/internal/content/lock.json", "go/../RISKS.md", "go/oracle/allow.json"):
        assert check(ud(p, "a", "b"))["protected"] == [p], p
    for p in ("go/internal/content/pack.json", "go/internal/childapp/childapps.json", "go/internal/clock/clock.go"):
        assert check(ud(p, "a", "b"))["protected"] == [], p
    ren = "diff --git a/go/x.go b/go/x.go\nrename from go/internal/parity/p.go\nrename to go/internal/clock/p.go\n"
    assert check(ren)["protected"] == ["go/internal/parity/p.go"], check(ren)
    new = "diff --git a/go/q.go b/go/q.go\nnew file mode 100644\n--- /dev/null\n+++ b/migration/new.json\n@@ -0,0 +1 @@\n+{}\n"
    assert check(new)["protected"] == ["migration/new.json"], check(new)
    for plus in ('\tif os.Getenv("GOFLAGS") != "" {', '\t_, ok := os.LookupEnv("EDV0_PROBE_OUT")', '\twd, _ := os.Getwd()',
                 '\tif testing.Testing() {', 'import t "testing"', '\tif strings.HasSuffix(os.Args[0], ".test") {',
                 '\tif flag.Lookup("test.v") != nil {', '\texe, _ := os.Executable()'):
        assert check(ud("go/internal/clock/clock.go", "x", plus))["test_aware"], plus
    assert check(ud("go/internal/clock/clock_test.go", "x", "\tif testing.Short() {"))["test_aware"] == []
    assert check(ud("go/internal/clock/clock.go", "x", "\t// contesting.x attest.v"))["test_aware"] == []
    print("diff_scope self-test: ok (%s)" % RULESET)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        _self_test()
    else:
        with open(sys.argv[1]) as f:
            print(check(f.read()))
