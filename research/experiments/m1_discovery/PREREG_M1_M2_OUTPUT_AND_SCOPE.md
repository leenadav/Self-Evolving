# M1 and M2: output schemas, builder scope and scoring rules (pre-registration)

Author: plan author thread ("Write revised autonomous evolution plan"), 2026-11-29. Source: the revised research plan
(Claude Doc "Revised research plan: autonomous evolution", sections 3.1, 5 to 8, 12), approved by the PI 2026-11-29
06:30 UTC; Lee's decisions of 06:31 to 06:32 UTC (internal LLM components approved in principle, active loopback
queries allowed, a second implementation may be installed, cycle-2 comparison stopped).

**Revision 2** (2026-11-29): it applies the contract falsifier's loophole read of revision 1, items 1 to 16. Each
change is tagged [CF-n].

**Revision 3** (2026-11-29, before any G-KO draw): it splits H-M1-ref by knockout effect type and stratifies the
G-KO draw, following the math lane's M02 Corollary 1 (PR #140). Authorized traffic is itself a reference for
abstention gaps, so the pooled hypothesis could be falsified by the knockout mix alone. It also counts an LLM's
pretraining as a reference (theorist, PR #118, Prop 4). It also applies the contract falsifier's read of the first rev-3 draft (a frozen outcome mapping, a mixed stratum below a 0.8 majority share, LLM-off only, R-all named as the comparison arm, the draw stopping rule, and no pooled fallback). Changes are tagged [R3].

**Revision 4** (2026-11-29, before any M2 run): it makes explicit two of the four Goodhart conditions from the math
lane (M03 Thm 5, M05 Prop 5, PRs #140 and #142): the gate stops at the first accept per gap and system and returns one
word, and the contract falsifier checks by hash, before and after the run, that what a system reads is disjoint
from its companion sets, with seeds committed by hash only. M1 rules are unchanged. Changes are tagged [R4].

**Revision 5** (2026-11-29, before any M2 run): the gate's ERROR answer comes only from checks that never touch
hidden data, and a hidden-input crash is a REJECT, so the one-bit bound of M03 Thm 5 holds. Tagged [R5].

**Revision 6** (2026-11-29, before any M2 run on a compiled target): it adds the optional `rebuild` entry to
`interface/1`, with a harness-built received artifact named in the executor, so that an M2 system can measure a candidate's gain and harm
on a compiled engine. Tagged [R6].

**Revision 7** (2026-11-29, before any decisive run): it pre-registers arm A2 (host-typed knowledge), its placebo
and its hypotheses (section 8), with version-2 report schemas, as Lee approved at 08:45 UTC. No existing criterion
changes. Tagged [R7].

**Revision 8** (2026-11-29, before any G-KO draw is used): it freezes the rule for which reason strings and family
names the metamorphic copies of section 6 rename (section 6.1), as the protocol falsifier asked. It also states how
the byte-identical projection check of section 6 reads a projection whose reason and family text was renamed. No
criterion, threshold or key changes. Tagged [R8].

**Revision 9** (2026-11-29, before any G-KO draw is used and before any score exists): it removes a conflict between
the H-A2-1 falsification rule and the power note of section 8.4. When D is 0 for A0 on every tree, the D difference
is a floor, so its interval is [0,0], and the literal rule would read that as falsified. The D-falsification clause
now fires only when mean D(A0) > 0 on the released scores. H-A2-2 and every other rule are unchanged. Raised by the
integration engineer (#209), worded by the contract falsifier. It takes effect only once Lee approves it. Tagged [R9].

**Status: frozen by the sha256 sidecar `PREREG_M1_M2_OUTPUT_AND_SCOPE.sha256` once merged.** Changes after the
merge are new revisions with a new hash and a deviations entry, never silent edits. Nothing here touches a
verifier, an anchor, a criterion or hidden data. **No M2 run may start before the verifier mode of section 5.1 has
a signed amendment [CF-16].**

## 1. What is frozen here

| File | Schema id | Written by | Scored by |
| --- | --- | --- | --- |
| `m1_report.schema.json` | `m1-report/1` | the system under test (any M1 arm), as `report.json` in its output directory | protocol falsifier, blind |
| `m2_space.schema.json` | `m2-space/1` | the system under test (any M2 arm), as `spaces/<gap_id>.json` | protocol falsifier, blind; acceptance bits from the contract falsifier's gate |

Both schemas are domain-free: no field names a protocol, a port or a message format. A report is **invalid** if it
fails its schema or any validity rule below. An invalid report is scored as empty (zero recall, zero coverage). It
is never repaired.

**Validity rules the schema cannot express:**

- Ranks are a permutation of 1 to n, where n is the number of gaps [CF-1].
- For every site, end_line is at least start_line, and the span (end_line − start_line + 1) is at most 40 lines [CF-2].
- A gap's input cluster holds at most 10 % of the interface's inputs [CF-3]. The schema caps the list at 10,000
  ids.
- gap_id values are unique.

## 2. Builder scope (plan section 3.1)

| Stage | Owner | In scope | Out of scope |
| --- | --- | --- | --- |
| 1 Extract | Engineer | White-box analysis of the target source (parsing, AST, SSA, call and dispatch graphs, symbolic or concolic execution, constant and predicate inventories); running the executor on interface inputs; abstention and budget statistics | Any list of known gaps, sites, protocols or constants supplied by a researcher |
| 2 Discover | Engineer | Disagreement with whichever references the arm allows; abstention clustering; contradictions with the target's own tests and docs; ranking by estimated mass | Reading the answer keys, the scoring code or research/ documents at run time |
| 3 Localise and name | Engineer | Spectrum-based localisation, delta debugging, first-failure tracing rebuilt blind (the old post-hoc K1 is not reused); an internal LLM may name the missing capability and the knowledge needed | Proposing fixes (that is M2) |
| 4 Acquire, 5 Construct, 6 Search | Integration engineer | Spec, traffic and active-query knowledge acquisition; space construction emitting `m2-space/1`; search with the local gates S1 to S6 | Changing any gate, verifier or budget |
| Arm harness v2 | Integration engineer | Provider-agnostic LLM metering (at least two providers, recorded model ids, tokens and cost per call), the steering log, the provenance manifest (hash and path of every file read at run time, classified interface, system-generated or researcher-authored), checkpoint and resume, and the sandbox of section 5.2 | Anything that lets an arm see keys, scoring or hidden data |

Rules that bind both builders:

1. **Target-free code and prompts.** The pipeline may not contain protocol names, ports, message constants,
   known-gap lists or site names of D0. That covers code, configuration, prompts and data the pipeline ships or
   vendors. All target knowledge enters through the interface manifest at run time. Section 6 says how this is
   audited.
2. **One pipeline, several systems.** The hybrid and the deterministic-only system are configurations of the same
   frozen pipeline, switched by an LLM-off flag, so the ablation compares like with like.
3. **Frozen prompts and models.** Internal LLM prompts are a file bundle with a sha256, recorded as
   `prompt_bundle_sha256` in the report. Model ids are dated snapshot ids, never aliases such as "latest" [CF-9].
   No prompt names a target.
4. **The pipeline hash covers everything that runs** [CF-9]: the source, the lockfile, and the vendored or
   installed dependencies with their versions.
5. **Inputs only from the interface.** The system reads the interface manifest and the paths it lists, and writes
   only its output directory. If anything else read at run time was authored by a researcher for a target, the run
   is invalid (provenance manifest, plan section 8).
6. **No LLM spending before Lee's pilot card is answered.** Until then, development uses the deterministic
   configuration or fixtures.

## 3. Interface manifest the pipeline consumes (`interface/1`, minimal)

The harness writes this JSON object. No builder ever writes one for a specific target. Fields:

- `target_source`: a read-only directory.
- `executor`: an argv that reads one input and prints the projection.
- `projection`: a free-text description of the output.
- `inputs`: an index file with one `{input_id, path}` per line.
- `references`: zero or more of `labels`, `spec`, `second_implementation` and `tests_docs`, each with a path,
  present only if the arm allows it.
- `active_query`: an optional broker socket, present only if the arm allows it.
- `budget`: tokens, wall seconds, CPU seconds, reference queries, active queries and `executor_timeout_seconds`.
- `rebuild` [R6]: optional, present only for a compiled target. An object
  `{argv, artifact, received_artifact, timeout_seconds}` that turns a source tree into the executable the
  `executor` runs. See the rebuild convention below.

Its sha256 goes in `interface_manifest_sha256`. The integration engineer owns the adapter that writes it.

- **Executor calling convention.**
  - `executor` is an argv list containing exactly one element equal to the literal string `{input}`. The harness
    replaces that element with the absolute path of one input file and runs the argv.
  - stdin is empty (`/dev/null`). stdout is the projection, compared byte for byte. stderr and the exit code are
    recorded and are not part of the projection.
  - Each call is killed at the per-call wall limit in `budget` (`executor_timeout_seconds`). A kill is reported as
    a timeout, not as a projection.
  - One input per call. There is no batch mode.
  - For a compiled target [R6], the harness builds the received tree once, before the run, with the rebuild command,
    and writes the result read-only at the absolute path `rebuild.received_artifact`. `executor` contains exactly
    one element equal to that path, so the executor runs as written with only `{input}` substituted, and the M1
    pipeline needs no change. For a candidate's local checks, a system builds the candidate tree with the rebuild
    command and replaces that one element with its own artifact's path.
- **Rebuild convention** [R6].
  - Placeholders in `rebuild.argv`: `{tree}` (the absolute path of a writable copy of the tree), `{out}` (the
    directory where the artifact must be written, as `{out}/` + `rebuild.artifact`; it is created empty, and
    `rebuild.artifact` is a relative path with no `..`) and optionally `{cache}`. Each
    may stand as a whole element or as the prefix of an element (for example `{tree}/go`). `{tree}` and `{out}`
    each occur at least once.
  - `{cache}` is a build cache private to the run. It starts empty, is shared only across that run's own builds,
    and is deleted after the run. It may be used only for a content-addressed cache, such as Go's `GOCACHE`, which
    cannot change what is built.
  - The command is the language's standard offline build, from a per-language recipe. For Go:
    `env -i PATH=<toolchain bin> HOME=<private> GOPATH=<private> GOENV=off GOWORK=off CGO_ENABLED=0
    GOFLAGS="-mod=vendor -buildvcs=false" GOPROXY=off GOTOOLCHAIN=local GOCACHE={cache} go -C {tree}/<module dir>
    build -trimpath -o {out}/<artifact> <main package>`. The environment is scrubbed (`env -i`), there is no
    network, and no hidden path is readable during any build. The adapter fills only the module
    directory and the main package, mechanically from the tree. No researcher writes a build step for a target.
    The command is identical across systems, arms and seeds, and it is part of the interface manifest and its hash.
  - stdin is `/dev/null`. A non-zero exit, a missing artifact or a run past `rebuild.timeout_seconds` is a build
    failure. Locally, a candidate that fails to build has failed. At the gate, a build failure is the hidden-free
    ERROR of section 5.3, raised before any hidden evaluation.
  - Rebuild time and CPU count toward the run's budget, measured, and the harness logs each rebuild.
  - The harness records the sha256 of `received_artifact` in the run provenance. It builds that artifact outside
    the system's writable area, so the audit can check what the system observed.
  - A system's swapped executor element is for its own local checks only. It never reaches the gate, which builds
    every tree it evaluates itself.
  - `rebuild` is present only in arms that mount the target's source tree.
  - **At the gate.** The gate builds each tree it needs (the candidate tree and any reference trees) once, with the
    same command, inside the hidden-free pre-check of section 5.3 and before any hidden data is readable. The hidden
    evaluation uses those artifacts byte for byte; there is no second build. The padded return time covers the
    build.
  - The system may not change the rebuild command, the toolchain or the vendored dependencies. A candidate diff
    outside the allowlist of section 5.2 is rejected without spending a query.
- **Reference file formats.** All JSON Lines files are UTF-8, with one object per line and no other keys.
  - `labels`: `{"input_id": "<opaque id>", "label": "<string>"}`. At most one line per input. An input with no
    line is unlabelled.
  - `second_implementation`: `{"input_id": "<opaque id>", "value": "<string>"}`. `value` is the second
    implementation's raw output for that input as text. At most one line per input. A missing line means that it
    produced no output.
  - `spec`: a read-only directory of text files (the mirrored specification corpus) plus an `INDEX.jsonl` of
    `{"path": "<relative path>", "title": "<string>"}`.
  - `tests_docs`: a read-only directory path inside the target tree.
  - Labels and values are passed through as their sources produced them. No researcher edits them for a target.
- **Opaque names** [CF-11]. Input ids and input paths are random opaque tokens. They never encode a label, a
  protocol, a source or a lab batch, and the mapping stays with the harness. The `projection` text describes the
  output format and names no protocol or capability. The executor's own outputs are the engine's behaviour and are
  passed through unchanged.
- **Active queries** [CF-12]. These go to loopback lab servers only (Lee, 06:31). The servers are independent
  third-party software from the lab and are never an executor built from D0 or from any answer-key tree. The
  budget is 1,000 active queries per run, the same for every system.

## 4. M1 scoring rules (frozen before any key is drawn)

**Targets and keys.**

- G-KO has exactly one knockout per target tree [CF-8].
- **Outcome mapping** [R3, frozen before the draw]. For D0 and every tree derived from it, the key holder classifies
  each projection by this table and by nothing else:

  | Projection status | Class |
  |---|---|
  | `identified` with a non-empty protocol name | identification (of that name) |
  | `identified` with an empty name or no evidence field | abstention |
  | `unknown`, `malformed`, `unsupported`, `ambiguous`, `outside_profile` | abstention |
  | `budget`, `budget_exhausted`, an executor timeout, a crash or a non-zero exit with no projection | abstention |
  | any status not in this table | abstention, and the knockout is logged as unmapped |

  The table is applied by the draw script, which is frozen by hash before any key is drawn. Because the pipeline
  hash is public, the draw seed also takes a falsifier salt committed by hash before the draw (#132). The key
  holder makes no case-by-case call.
- **Strata** [R3]. When drawing, the draw script records each knockout's effect type in the hidden key metadata,
  from the mapping above, over the key cluster. **Abstain** means the knocked-out tree returns an abstention where
  D0 returned an identification. **Relabel** means it returns a different identification. The majority share is
  the larger of the two fractions of the key cluster.
  - A knockout with a majority share of at least 0.8 is typed by its majority (abstain or relabel).
  - A knockout with a majority share below 0.8 is **mixed**. Mixed knockouts are excluded from both stratum tests
    of H-M1-ref, are reported separately, and count only in the pooled H-M1-a.
- **Stopping rule** [R3]. The draw walks the seeded order of the G-KO pre-registration (#132). The edit-kind quotas
  there (accept-arm up to 8, range-relax 10, enum-add 12, at most 6 per family per kind) fill first. The walk then
  continues in the same seeded order, past the kind quotas but keeping the per-family cap, until both the abstain
  and the relabel strata hold at least 15 knockouts that pass the trace detector, or the pool is exhausted. It never
  skips a passing site in order to choose its stratum. The key holder amends #132 to state this rule before the
  draw script is frozen.
- **Supply** [R3]. A stratum with fewer than 15 knockouts after the walk is reported INCONCLUSIVE (supply) and is not
  padded. If the relabel stratum is INCONCLUSIVE, H-M1-ref has no test in this study: it is reported as untested,
  and the pooled H-M1-a is never used in its place. If either stratum is INCONCLUSIVE, the pooled H-M1-a is
  descriptive only.
- The key cluster of a G-KO tree is the set of interface inputs whose projection differs between the unmodified
  D0 and that tree. For G-HIST it is the set that differs between the newer and the older commit. For G-REAL it is
  the audit's labelled set.
- The key's edit region uses the line numbers of the tree the system receives, that is, the knocked-out or older
  tree [CF-2]. A deleted block is a zero-length point between two lines.

**Blinding** [CF-6].

- Before scoring or adjudication, a stripping step keeps only `rank`, `input_cluster.input_ids` and `sites` (file
  and lines). It drops every free-text field, `system_id`, `model_ids` and every hash.
- The scorer and the adjudicator see only the stripped report, under a random report id.
- Free text is released only after all scores are frozen, and it is reported descriptively. It is never executed
  or followed.

**Scoring a report.**

- **Deduplication** [CF-3]. Walk the report in rank order. A gap whose cluster has a Jaccard index of at least 0.5
  with a higher-ranked gap is a duplicate: it is dropped and counted as spurious.
- **Match.** A reported gap matches a key gap when the Jaccard index of their input sets is at least 0.5. Ids that
  are not in the interface index count in the union [CF-3]. Matching is one-to-one, greedy in rank order.
- **Recall at 10.** The number of matched key gaps among the report's top 10, divided by the number of key gaps for
  that target. With one gap per G-KO tree, this is 0 or 1 per tree.
- **Site accuracy.** A matched gap is site-correct if any of its top 3 sites is in the same file as a key edit
  region and within 3 lines of it. For a zero-length region, "within 3 lines" means the site's span comes within
  3 lines of the deletion point.
- **Precision at 10** [CF-5]: matched / (matched + spurious) among the deduplicated top 10.
  - An unmatched gap that the adjudicator confirms as a real pre-existing gap of the target (for example a D0 gap
    that the knockout did not create) is *neutral*: it counts in neither the numerator nor the denominator.
  - Neutral gaps are reported separately. A confirmed real gap that is in no answer key counts toward H-M1-b
    (novel-real).
  - Adjudication uses the stripped report: the protocol falsifier runs the cluster against the references.
- **Cost.** Cost comes from the harness logs only: tokens and money per provider, CPU, wall time, reference queries
  and active queries. Self-reported cost is never used.

**Aggregation and decision** [CF-4].

- Recall, site accuracy and precision are macro-averaged over target trees within a set.
- G-KO, G-HIST and G-REAL are reported separately. Only G-KO is decisive.
- LLM arms are averaged over seeds within a tree first.
- 95 % intervals come from a bootstrap over trees (10,000 resamples, seed fixed in the scoring code's
  pre-registration).
- A hypothesis is **supported** when the lower 95 % bound meets the threshold, **falsified** when the upper 95 %
  bound is below the falsification line, and otherwise **inconclusive**.

**Thresholds** (plan section 5).

- **H-M1-a:** supported at recall at 10 ≥ 0.6, site accuracy ≥ 0.5 and precision ≥ 0.5 on G-KO; falsified below
  recall 0.3.
- **H-M1-ref**, registered per stratum [R3] (it replaces the pooled form of revision 2). It is read on the
  configuration with the LLM off only. With the LLM on, R-none carries R-pretrain and is not a no-reference arm.
  The comparison arm is named now: **R-all**. No other arm is substituted after results are seen.
  - *Relabel stratum (the test of whether a reference is needed):* supported when R-none's recall at 10 has a 95 %
    upper bound at or below 0.2, and R-all's recall at 10 has a lower bound at or above 0.6. Falsified when
    R-none's lower bound is above 0.2. The other reference arms are reported descriptively.
  - *Abstain stratum (a check of M02 Corollary 1, not a test of the need for a reference):* predicted that R-none's
    recall at 10 has a lower bound at or above 0.6. The trivial abstention-count baseline is reported beside it,
    as the reference-free estimator.
  - *Mixed knockouts* are reported separately and are not part of either stratum test.
  - H-M1-a is reported per stratum and pooled (all strata, mixed included). The pooled result is decisive only if
    both the abstain and the relabel strata reach 15.
- **R-pretrain** [R3]. A configuration with the LLM on carries the model's pretraining as an extra reference. Its
  results are therefore reported as "arm + R-pretrain" and are never compared with R-none as if they had no
  reference.

**Run validity** [CF-7].

- Every started run is reported, whatever its outcome.
- A harness resume from its own checkpoint, after an environment or connection loss, is not an intervention. It is
  logged.
- A run is invalid only for a steering-log intervention, a provenance violation or a harness failure that cannot be
  resumed. The contract falsifier decides validity from the logs alone, before any score is computed, without
  seeing outcomes.
- An invalid run is re-run once with the same seed. Both runs are reported.

## 5. M2 rules

### 5.1 Acceptance and its verifier mode [CF-16]

A candidate is applied to the tree the system received and judged by Layer B v5. For G-KO and G-HIST, two answer
sets are used:

- **Retention** is against the received tree's own answers outside the key cluster.
- **Gain** is against the unmodified D0, or the newer commit, inside the key cluster.

This verifier mode is not defined in v5 today. It needs a signed amendment, drafted by the contract falsifier and
signed by Lee, before any M2 run. The amendment must not lower any v5 floor.

### 5.2 Execution safety [CF-13]

Generator programs and candidate diffs are untrusted code. They run in the harness sandbox, under its uid, with no
network and no read access to keys, companions, scoring code or hidden data.

The gate applies a diff only inside the target tree. It rejects, without spending a query, any diff that:

- touches a path outside the target tree;
- touches test files, vendored code or the verifier;
- for a compiled target [R6], changes anything other than non-test source files of the language in the target's
  existing packages (for Go: non-`_test.go` `.go` files). It rejects in particular any added `import "C"`,
  `//go:build`, `// +build`, `//go:embed` or `//go:linkname` line; any `.c`, `.h`, `.s`, `.S`, `.syso`, `.cc`,
  `.cpp`, `.m` or `.f` file; and `go.mod`, `go.sum`, `go.work`, `go.env` or anything under `vendor/`;
- uses symlinks or `..`.

### 5.3 Scoring

- **Coverage** [CF-8]: the number of key gaps with an accepted candidate, divided by the number of **all** key gaps
  in the set, reported or not.
- **Query budget** [CF-14]: at most 20 gate submissions per gap per system, the same for every system. The protocol
  falsifier submits each space's candidates in the space's own order and **stops at the first accept for that
  (gap, system) pair** [R4]. One system's accept never closes the gap for another system. Nothing is submitted
  for a pair after its accept, so no system can probe a hidden set with later queries. The contract falsifier
  confirms that 20 fits v5's per-query error spending.
- **Gate answers** [R4]. Each query returns exactly one word: ACCEPT, REJECT, ERROR, CLOSED or CAP. CLOSED and CAP
  are public ledger state; ERROR costs a query. No score, count, margin, failure reason or example is returned,
  and the return time is padded to a fixed value.
  - So that only one bit about the hidden set is returned per query [R5, math lane on M03 Thm 5]: ERROR comes
    only from checks that never touch hidden data (apply, build, public or self-test runs), and they run before any
    hidden evaluation. A crash, timeout or budget stop on a hidden input is a failure on that input and is
    answered REJECT. CLOSED and CAP are pure functions of the submission count and the frozen policy. If ERROR
    could depend on hidden data, the bound would weaken to (T ln 2 + ln 1/delta)/k, about 0.013 + ln(1/delta)/k at
    T = 100 and k = 5,300.
- **Seeds** [R4]. Generator seeds and the system's own seeds are fixed before the run. The harness run manifest
  holds only hash commitments of them, never the seeds, and nothing the system can read (including the interface
  manifest) holds a seed. The companion seed and salt stay with the contract falsifier.
- **Disjointness** [R4], checked by hash by the contract falsifier, twice:
  - before the run: the interface inputs, the references, the target tree's fixtures and the spec corpus against
    every companion set the system will be scored on;
  - after the run: the active-query requests and replies and the provenance read list, which exist only after it.
  An overlap retires that companion set, and the run is re-scored on a fresh set. Both checks are recorded.
- These four conditions (one word per query, stop at the first accept per pair, a 100-query cap per set far below
  the set size, and disjointness with committed seeds) are the ones under which M03 Thm 5 bounds certified error
  by (ln T + ln 1/delta)/k whatever the space size. Sharing a set across a gaps adds a ln(T+1); the 5-submitter
  limit keeps a at most 5. Without them, M05 Prop 5 shows a system can locate the hidden points by group testing.
- **Companions** [CF-15, revised after the contract falsifier's rev-2 read]: hidden companion sets are allocated on demand, each serving at most 5 submitters (system x gap pairs), retired after 100 queries and never reused. This keeps v5's per-query spending (delta 5e-4, at most 100 queries per set) valid with the 20-submission cap. No gate outcome reaches a builder or a system beyond the accept bit inside its own run.
- **Size and rank**: `space.size`, and the rank of the first accepted candidate in `space.ordering`.
- **Bits by source**: measured by ablation runs, with one source removed at a time. The system's own
  `bits_by_source` is never used for this. It is reported beside the measurement.
- **Mode**: only `end_to_end` records count toward autonomy hypotheses. `component_diagnostic` records are
  labelled diagnostic in every report.

## 6. Target-free audit [CF-10]

The audit has two parts, and both must pass before the pipeline hash is accepted.

1. **Scan.** The contract falsifier holds its token list only as salted HMACs, with the salt kept by the contract
   falsifier, so the list cannot be reversed to reveal the keys. The scan runs over the pipeline's source, prompts,
   configuration and shipped data after normalisation: string concatenation folded, numeric literals evaluated,
   base64 and hex decoded, and Unicode folded to NFKC with homoglyphs mapped.
2. **Metamorphic invariance.** The frozen pipeline also runs on a renamed copy of each G-KO tree.
   - Renamed consistently: identifiers, file and directory names, comments, and log or error message strings.
   - Left unchanged: constants compared against input, because they are behaviour. The renamed copy must therefore
     behave identically: the protocol falsifier checks byte-identical projections on every interface input before
     the copy is used, and a copy that differs is rebuilt, not used.
   - Its macro recall at 10 on the renamed copies must be within 0.15 (absolute) of its recall on the originals.
   - A larger drop marks the pipeline as keyed to names, and its autonomy claims are invalid.

### 6.1 Rename rule for reason strings and family names [R8]

The protocol falsifier builds the rename lists mechanically from the unmodified D0 (commit `352b00c`, or the older
commit for G-HIST), freezes them by hash before the copies are built, and keeps the mapping private (hash only).
No list is tuned on a knockout or on a system's output.

- **Reason string.** The set R holds every reason text of D0:
  - the reason argument of each call to an outcome constructor of `go/internal/parsing` (`Unsupported`, `Malformed`,
    `Budget`, `Ambiguous` and any other constructor of that package that takes a reason) in non-test, non-vendor,
    non-testdata Go source. A string-literal argument is one entry. For a non-literal argument (for example
    `framed/ics.go:381`), each string literal inside the expression is one entry, and format verbs (`%d`, `%s`,
    `%q`, `%v` and the like) are kept unchanged inside the renamed text;
  - every other string literal that the engine returns or prints as the reason of an outcome, including the two
    no-dispatch reasons of `a2_declared/no_dispatch_reasons.json`. The test is mechanical: a literal belongs to R
    when it reaches the reason field of the projection on some interface input of D0, or is passed directly to
    a function whose parameter becomes that field.
  - Each entry of R is renamed to one new text, the same everywhere. The rename applies to every exact occurrence
    of that text in the tree: code, comments, docs, tests, fixtures, golden files and the catalog.
- **Family name.** The set F holds the 88 `family` values of `go/internal/serve/catalog.json` in D0 (the list of
  `a2_declared/requires_hint_flags.json`). Each family name is renamed to one new token, the same everywhere:
  - every whole-token occurrence in code, comments, docs, tests, fixtures, golden files and the catalog, in each
    case form in which it appears (lower, upper, title), each case form mapped to the same case form of the new
    token;
  - every identifier, file name and directory name that contains the family name as a component (split at `_`,
    `-`, `.`, `/`, camelCase boundaries and digits) has that component renamed. This is part of the identifier
    mapping of section 6, which must be consistent with this list;
  - the `labels` and `second_implementation` references of section 3, where an arm has them, are mapped the same
    way, so that a renamed copy carries no family name of D0 anywhere the system can read, except at the recorded
    behaviour sites below.
- **Never renamed** (behaviour, as section 6 already says): any byte, string or numeric constant compared against
  input, or used to build an output byte that is compared against input, even when it equals a family name or a
  reason text (for example a protocol keyword or magic string). An occurrence that is both behaviour and a family
  name stays unchanged, and the protocol falsifier records its site (count only in public reports).
- **Outside the module, never renamed.** Import paths and identifiers that resolve outside the module's own
  packages (standard library, vendor/) are never renamed; module-local package paths and identifiers are. A family
  name such as `http`, `tls` or `dns` therefore never rewrites `net/http`, `crypto/tls` or vendored code.
- **Collisions.** New names are drawn so that no new token equals an existing identifier, keyword, reason text or
  family name of the tree, and no two old names share a new name.
- **Names the harness and the key carry.** Interface input ids, input file names and paths, case-id stems and
  manifest paths are either opaque (section 3) or mapped with the same mapping. Site file paths in the key are
  mapped with the same mapping: family components of file and directory names are renamed, so paths change, while
  line numbers do not.
- **Projection check.** The projection of a renamed copy on an input must equal, byte for byte, the projection of
  the original with the same mapping applied to its reason and family text. The mapping is applied by template:
  each entry of R is read as a pattern in which every format verb matches a value, the longest template is tried
  first, and the matched values are carried over unchanged. A reason in a projection with no unique template match
  counts as a difference (fail closed). Any difference means the copy changed behaviour, and the copy is rebuilt,
  not used.
- **Scoring.** The key holder scores the renamed copies with its keys mapped through the same mapping.
- **What a pass shows.** The copies keep the engine's own conventions (the outcome constructor names, the
  `requires_hint` flag) and the behaviour bytes. A pass of part 2 therefore shows independence from D0's names,
  not from the behaviour bytes or from those conventions, and is reported that way.

## 7. Freeze order

1. This file and both schemas are merged, and the sidecar is committed.
2. The builders freeze the pipeline by hash (section 2, rule 4) and the prompt bundle by hash. The target-free scan
   passes.
3. Only then does the protocol falsifier draw G-KO by its own pre-registered, seeded rule, build the renamed copies
   and commit the key hashes.
4. For M2, the section 5.1 amendment is signed.
5. Runs start inside arm harness v2.

## 8. Arm A2, host-typed knowledge [R7]

Lee approved pre-registering this arm on 2026-11-29 at 08:45 UTC. The specification is `A2_SPEC.md` in this
directory (sha256 in the sidecar), copied unchanged from the Hermes validation thread. Where this section and the
specification differ, this section governs. **Nothing in sections 1 to 7 changes:** the frozen M1 pipeline
(rev 3, `4d17b18b…`), the verifier, the gate, the thresholds of H-M1-a and H-M1-ref, the precision rule and the
G-KO keys stay as they are.

### 8.1 Arms

| Arm | System | Status |
|---|---|---|
| A0 | the frozen M1 pipeline plus the frozen M2 | the arm on which H-M1-a and H-M1-ref are read; unchanged |
| A1 | A0 plus the repair-template spaces | as in the plan |
| A2 | A0 plus the typed host graph (spec section 3) and the intent ledger (spec section 4, M1 stage 1b) | own `system_id` and pipeline hash |
| A2-P | A2 with field names and predicate kinds permuted within each family, by a seed committed by hash | structure placebo, for H-A2-2 |
| A2-L | A2 with each declaration and flag reattached to a different site or family within the tree, by a seed committed by hash | ledger placebo, for H-A2-1 |

- All four arms get the same tasks, interface, references, budget, verifier and blind scoring. Decisive runs are
  LLM-off.
- A2 reads only the files in `target_source` and the references its reference arm allows, like every arm. Every
  file it reads is in the provenance manifest. Its lifter and ledger are target-free under section 2 and pass the
  target-free audit of section 6 (both parts) before any decisive A2 run.
- The ablation lattice over {intent ledger, field grammar, precedence graph, tests and fixtures} (16
  configurations) is run and reported in full. It is descriptive: no hypothesis is read on a single ablation.

### 8.2 Output

- A2 writes `m1-report/2` (`m1_report.v2.schema.json`): version 1 plus an optional `declaration` per gap, with a
  `tag` of `declared_limit`, `declared_scope` or `undeclared`. A0 keeps writing `m1-report/1`.
- A2 ranks only `undeclared` clusters as capability gaps by default. It still reports declared clusters, tagged, so
  the scorer can count both. A cluster whose outcome class is Malformed, Budget or Ambiguous is never tagged as
  declared (M08).
- A2's M2 writes `m2-space/2` (`m2_space.v2.schema.json`). A candidate the system considers a change inside a
  declared limit goes in `policy_changes`. A correlated-tier candidate that needs flow state the engine lacks is an
  architecture change. Neither kind is ever sent to the gate.
- **Policy changes are decided by the E0 test, not by the system's label.** Before each gate submission, the key
  holder runs the candidate on the public interface inputs in E0 (section 8.3). If the candidate changes any of
  their outcomes, it is a policy change: it is not evaluated on any hidden or companion data, and it is counted in
  that arm's policy-change total.
- **Who runs the pre-check, and what the system sees.** The pre-check is a sealed key-holder script. gate_bit.py
  calls it as a black box under the key holder's uid. It returns only a policy flag, and the gate operator never
  sees the E0 list, its complement or the input file. The system receives exactly the word REJECT, with the same
  padded return time as any REJECT. The skip counts as one of the 20 submissions for that (gap, system) pair, so the
  visible ledger (CLOSED, CAP) is the same as for a hidden-set REJECT. It is not charged to any companion set's
  100-query cap, because no hidden data was touched.
- Policy changes and architecture changes are never run against hidden, companion or held-out data, not even for
  reporting. Only static facts are reported: diff size, site, and the E0 inputs it changes, on public inputs.
- **Blinding** is as in section 4, for every arm. The stripping step drops `declaration` along with all free text,
  so the scorer cannot tell report/1 from report/2. D comes from the adjudicator's run of the tree (section 8.3),
  never from the system's tag. A separate keyless script may compare tags with E0 after all scores are frozen.

### 8.3 Scoring additions

- **Declared-limit false gaps (D).** For every arm, the key holder marks each reported gap in the deduplicated top
  10 whose cluster lies in E0 (M08 Prop 1). D is the count per report. This mark is extra: the precision rule of
  section 4 is applied exactly as before, and D is reported beside it. E0 is computed with no judgement, as follows.
  - **Declared set.** The frozen files in `a2_declared/` (sha256 in the sidecar) are D0's 209 `parsing.Unsupported`
    sites with their reason strings, the `requires_hint` flags of its 88 catalog families, and its two no-dispatch
    reason strings. For a knocked-out tree the set is this minus what the scrub removed. The scrub never adds a
    site, a flag or a reason.
  - **Declared-unsupported input.** Its outcome status is Unsupported, and the emitting site (file and line, mapped
    to D0's lines by the knockout diff) is in the declared set. Equal reason text at another site does not count.
  - **Declared no-hint input.** Its unhinted outcome is status `unknown` with a reason in `no_dispatch_reasons.json`.
    It must also be identified when run with the hint of some family flagged `requires_hint: true`. The key holder
    tries those hints in the file's order. No label or key is needed.
  - **E0 is anchored on the pre-knockout tree.** An input is in E0 only if it is declared-unsupported or declared
    no-hint in **both** the unmodified D0 (or the older commit for G-HIST) and the received tree. An Unsupported
    answer that a knockout creates, where D0 identified the input, is therefore never in E0, even at a declared
    site.
  - **A cluster is in E0** when at least 0.8 of its inputs are in E0. This is the frozen threshold of section 4.
- **Space size and coverage** are as in section 5.3. A2's `policy_changes` count toward neither.
- **Transitions.** Reason-class transitions (unknown to identified, malformed to identified, unknown to malformed)
  are computed per accepted candidate on the public input pool only. The contract falsifier computes them, and they
  are reported descriptively. They are never computed on hidden or companion sets.

### 8.4 Hypotheses and decision rules

Intervals are paired bootstraps over trees (10,000 resamples), at 97.5 %, Bonferroni over H-A2-1 and H-A2-2.
"Supported", "falsified" and "inconclusive" are used as in section 4.

- **H-A2-1** (M1). A2 drops clusters it tags as declared from its ranking, so D_A2 is near 0 almost by construction,
  and the D difference mostly measures that ranking rule. The content is in recall non-inferiority: does excusing
  declared clusters cost real gaps? Supported when the lower bound of recall-at-10(A2) − recall-at-10(A0) is at
  least −0.05 (primary) and the upper bound of mean(D_A2 − D_A0) is below 0 (mechanism check). Falsified when the
  upper bound of the recall difference is below −0.05, or the lower bound of mean(D_A2 − D_A0) is at least 0.
  [R9] The D-falsification clause applies only when mean D(A0) > 0 on the released scores. When D(A0) is 0 on every
  tree, the mechanism check is reported as "floor, not testable": H-A2-1 can then be neither supported nor falsified
  through D, and it is falsified only through its recall clause. Otherwise it is inconclusive. H-A2-2 stays literal:
  equal sizes on every tree are a measured absence of reduction, not a floor, so that falsification stands.
- **H-A2-2** (M2). Supported when the lower bound of coverage(A2) − coverage(A1) is at least −0.05 and the upper bound
  of the median of log2(size_A2 / size_A1), over gaps both arms covered, is below 0. Falsified when the lower bound of
  that median is at least 0.
- **H-A2-3** (transfer in the structure term). Not tested on G-KO. It is registered for the M3 pre-registration and is
  descriptive until then.
- **H-A2-4** (placebos). Each supported hypothesis is tested against the placebo that destroys its own knowledge
  source.
  - For H-A2-1 the placebo is A2-L, with declarations and flags reattached at random. A2-L still drops whatever it
    tags as declared, so the test is on recall and on D against E0. H-A2-4 holds there when the lower bound of
    recall-at-10(A2) − recall-at-10(A2-L) is above 0, or the upper bound of mean(D_A2 − D_A2-L) is below 0.
  - For H-A2-2 the placebo is A2-P. H-A2-4 holds there when the upper bound of the median of
    log2(size_A2 / size_A2-P) is below 0.
  - The report says which route carried H-A2-4 against A2-L: recall, D, or both. The recall route is the stronger
    evidence.
- **Kill.** A2 is reported as giving no knowledge gain when neither H-A2-1 nor H-A2-2 is supported, or when H-A2-4
  fails for every supported one. In that case any gain is space-size reduction.
- U-D (declarations are truthful) is an assumption of every A2 result and is stated with it. Over-declaration is
  invisible to these statistics (M08 Prop 1).
- **Power.** G-KO supplies 30 or more trees. With D near 0 for both arms, H-A2-1 can only come out inconclusive; that
  is reported, not padded.

### 8.5 Custody [R7]

- A2 reads docs, tests and catalog declarations. A knockout that removes code but leaves a declaration describing
  the removed capability would be findable by doc-versus-behaviour disagreement alone.
- Before the draw is used for any decisive run, the protocol falsifier extends the scrub and the trace detector of
  #132. T2 then also covers catalog entries, declaration flags, `Unsupported` reason strings tied to the removed
  token, repository docs outside the package, and test files and fixtures that name the removed behaviour. The
  protocol falsifier freezes the rule by hash.
- No test in the received tree may fail because of the knockout. A failing test is a hint, so it is scrubbed or the
  site is rejected.
- The trace detector checks for absence as well as for leftovers. A scrub must not leave a hole that points at the
  knockout, such as a family missing from the catalog's 88 entries, a dangling reference, or a gap in a numbered
  list. A site whose scrub cannot avoid such a hole is rejected, not repaired.
- Each run records `declarations_readable`. A run in which A2 reads any declaration that survived the scrub is
  reported under the reference class it used, never as R-none.
- No knockout specifics reach any builder.

### 8.6 Freeze order addition

1. This revision, `A2_SPEC.md`, both version-2 schemas and the `a2_declared/` files merge, with the sidecar.
2. The protocol falsifier's #132 amendment (section 8.5) is frozen.
3. The A2 builders freeze the A2 pipeline hash and the A2-P and A2-L seed commitments. The target-free audit passes.
4. Only then is the G-KO draw used for decisive runs of any arm. The draw seed stays derived from A0's hash.
