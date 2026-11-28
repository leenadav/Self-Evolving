# Primitive library (arm A2), agent-authored, not human-authored

Written from general protocol knowledge (RFC-style wire formats), with no learner output and no held-out data.
Each primitive in `codebook.json` has: `id`, `kind`, `description`, `params` (free parameters a learner or
author fills in), `dsl_template` (a regex over the raw context, `unknown-req-tcp-payload` or
`unknown-req-udp-payload`, or null when the DSL cannot express it), `dsl_limits` (why it may be inexpressible),
`examples` (public protocols that use it, from general knowledge) and `cost_bits` (a rough author-assigned
description length for the primitive reference plus its parameters; an assumption, not measured).

Design notes:
- The DSL is regex over bytes with a 7-byte literal floor for raw contexts, so primitives that are purely
  structural (length-prefix consistency, TLV walking, varints) cannot be expressed as a rule alone. They are kept
  because the codebook is also the transfer-track vocabulary, not only a rule generator. Their `dsl_template`
  is null or a partial regex marked `approximate`.
- `cost_bits` are guesses made once, before any experiment, and should not be tuned afterwards.
