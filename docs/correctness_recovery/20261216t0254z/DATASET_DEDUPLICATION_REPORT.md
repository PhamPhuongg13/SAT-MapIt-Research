# Challenge V3 dataset deduplication

The V3 manifest contains 70 cases: ten requested workload families at seven sizes (16, 24, 32, 48, 64, 96, and 128 nodes). Fingerprints are SHA-256 over the architecture and the sorted edge multiset after normalizing node IDs by node-list order. The family label and split are excluded from that structural identity.

The generator removes duplicate fingerprints before assigning a split. Split assignment is deterministic from the fingerprint, so the same canonical case cannot appear in dev, val, and holdout. The committed manifest has zero repeated fingerprints, with 24 dev, 23 validation, and 23 frozen holdout cases. This is a structural deduplication check, not a guarantee of statistical independence.

Fingerprint limits: this key recognizes exact labeled edge multisets modulo node ordering. It is not a full graph-isomorphism canonicalizer, does not normalize topology-preserving PE transformations, and does not establish that two different graphs are semantically independent. Future suite versions may add stronger graph canonicalization; the frozen V3 holdout must not be changed in place.

`HOLDOUT_FREEZE_MANIFEST.json` records the holdout case IDs, fingerprints, input hashes, and aggregate holdout hash. Holdout outcomes must not guide tuning or model selection. Any changes to holdout membership require a new versioned freeze artifact.

UNSAT records distinguish evidence levels. V3's tight lower-bound candidates are labeled `TRIVIAL_BOUND_UNSAT` only where their target II is below their explicit recurrence lower bound; no solver run is implied. The other recognized classes (`ORACLE_VERIFIED_UNSAT`, `CERTIFIED_UNSAT`, `SOLVER_REPLAY_UNSAT`, and `UNKNOWN_UNSAT_CANDIDATE`) are vocabulary for future evidence and are not asserted by this dataset.
