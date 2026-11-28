# Counterexamples (constructed, to be instantiated as tests)

Each is a synthetic, generator-defined failure scenario. Status: designed, not yet run.

- CX-1 Zero-overlap protocol. Target uses a primitive absent from all curriculum families (e.g. LEB128 varint + XOR running checksum when curriculum has only fixed-width fields). Prediction if CPKT holds: no worse than scratch. Failure: K-prior biases toward fixed-width and needs more samples (negative transfer; FX-02).
- CX-2 Observational-equivalence pair. Two protocols with identical byte distributions over the first 16 bytes and differing only in an unobserved later state. Failure: the K-learner names the more familiar one with high confidence (FX-03).
- CX-3 Look-alike benign traffic. Benign stream sharing the learned "magic + u16 length" frame. Failure: FP rate rises with accumulated generic primitives (FX-08).
- CX-4 Poisoned curriculum. One curriculum protocol is mislabeled or contains attacker-shaped traffic. Failure: wrong primitive enters K and degrades later targets (robustness; FX-10).
- CX-5 Shared-implementation leak. Curriculum implementation A and held-out B share a parser library, so the byte grammar is identical (FX-07). Failure: reported gain collapses once B is replaced with an independent implementation.
- CX-6 Order dependence. Same curriculum set presented in two orders gives different K and different target gain (path dependence, FX-10).
- CX-7 Encrypted/compressed target. Payload entropy near 8 bits/byte after a plaintext handshake. Failure: gain exists only in the handshake; payload structure unrecoverable regardless of K.
- CX-8 Multiplexed target. Two logical protocols interleaved in one connection. Failure: single-stream primitive assumptions mis-segment.
- CX-9 Compression-without-generalization. Library makes the training traces shorter under MDL but held-out detection accuracy does not improve (FX-09).
