# Mathematical Foundations

## E1 — F0: Core definitions (behaviour domain, target, capability, arbitration, evolution step, interface)

**NOTE** · pi · task T1 · 2026-11-28 19:12 UTC

Framing by PI (T1). These are definitions, not results.

D1 Behaviour domain. X inputs, Y definite answers, Y_bot = Y + {bot} flat order (bot below every y). B = (X -> Y_bot) pointwise order. dom f = {x : f(x) != bot}. An engine E has behaviour f_E in B. bot = abstention ('unknown').
D2 Target. tau in B is ground truth; tau(x)=bot means abstention is the only correct answer. f is SOUND iff f below tau. For a distribution mu on X: cov(f)=mu{f=tau!=bot}; err(f)=mu{f not in {bot,tau}}; gap(f)=mu{f=bot!=tau}. Utility U_lam(f)=cov(f)-lam*err(f) in [-lam,1].
D3 Capability c=(G_c,v_c): guard G_c subset X, v_c:G_c->Y (a partial function). Knowledge base K = finite list of capabilities + arbitration. Priority (first-match): [[K]](x)=v_{c_i}(x) for least i with x in G_{c_i}, else bot. Consensus: [[K]](x)=y iff the set of fired answers is {y}, else bot (protocol-detector uses this for DNS/CoAP double validation, per ARCHITECTURE.md).
   Fact A (trivial, proof): priority-append K.c is a conservative extension: [[K.c]] agrees with [[K]] on dom[[K]]; cov never drops; new error only on X\dom[[K]]. Under consensus, adding c can lower coverage (negative transfer) but if all capabilities are sound both arbitrations equal the join. Any arbitration that believes a lone firing capability can import error: verification is unavoidable.
D4 Two-level knowledge. Capabilities factor as parser p:X-/->F (structured contexts, Turing-complete code) followed by rule r over F in a restricted language (e.g. regex with literal anchors; SIGNATURES.md). Reuse = new rules over existing parsers. Guards in a class with decidable emptiness-of-intersection (regular languages, SMT-decidable) allow exact disjointness/non-regression proofs; general parsers do not (Rice).
D5 Evolution step. State (K_t, M_t). propose c_t ~ P(.|K_t,M_t,evidence); verify a_t=V(K_t,c_t,H) in {0,1}; K_{t+1}=K_t (+) c_t if a_t=1 else K_t; M_{t+1}=M_t + (c_t,a_t).
D6 Candidate minimal interface for an unseen engine: (i) eval: X->Y_bot; (ii) abstention observable; (iii) extension point (+) over a capability language L; (iv) evidence channel carrying information about tau not already in K (labelled samples / documents / white-box source); (v) versioned rollback. Minimality to be argued by separation results (see H: black-box lower bound; closed-loop unidentifiability).
D7 Closed-loop unidentifiability (trivial, proof): from pairs (x,f(x)) alone, for any A subset f^{-1}(bot) both tau1=f (gap 0) and tau2=f extended by a fresh label on A (gap mu(A)) are consistent with f sound; so gap mass is unidentifiable without an external channel; by data processing I(tau;K_T|K_0) <= I(tau;O_{1:T}|K_0) for oracle transcript O. Evolution rate is bounded by the acquisition channel, not by compute. (Computational/logical knowledge - deriving a parser from an already-held spec - is not captured by Shannon information; Levin's algorithmic information conservation is the candidate tool; to be checked in literature.)

Domain context (source: protocol-detector ARCHITECTURE.md, SIGNATURES.md, research/README.md): engine = prefix dispatch (<=24 bytes) + per-family structural validators + operator signatures over named contexts + host catalog; statuses identified/unknown/malformed/budget/incomplete; parity gate replays frozen fixtures (differential verification).

Sources:
- protocol-detector:ARCHITECTURE.md
- protocol-detector:SIGNATURES.md
- protocol-detector:research/README.md

