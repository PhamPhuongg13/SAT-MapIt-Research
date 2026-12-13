# Stage 5B supervisor qualification report

The candidate supervisor is a draft in `supervisor/supervisor.py`; it has no production release and does not dispatch by default. It requires an explicit release SHA, independent G0–G5 evidence, row-level eligibility, `cgra`, the canonical shared workspace lease, and a writable delegated cgroup with memory and PID controls.

## VM tests

Latest suite executed on VM `cgra` from the isolated path `~/CGRA-Research/staging/overnight-supervisor-review.v2/` with:

```text
/usr/bin/python3 -I -S -B -m unittest -v
```

Result: **25 passed, 0 failed**. Raw stdout is retained at `evidence/supervisor-tests-v4.log`. Earlier attempts exposed a test-fixture issue; after correcting the fixture, the final run passed. The remote source was copied from this branch's exact `supervisor.py` and `test_supervisor.py` at the time of the final run.

The copied VM files matched these local SHA-256 digests at execution: `supervisor.py` `97a6876435d59b5368b592d9e5f9efec5b7c99cccd46a40173e17874bb731167`; `test_supervisor.py` `3861c93353d54f6b016a5e16204a38975283496f84ecd934b92c52c3578f1804`.

Coverage includes release and review digest checks, gate threshold and cohort rejection, command-chain/argv/input pinning, symlink rejection, duplicate IDs, deadline and flush-reserve rules, explicit interruption skip without implicit retry, shared lease exclusion, adapter claim demotion, hierarchical `cgroup.events` interpretation, checkpoint recovery, and rejection of the actual non-delegated VM session cgroup.

## Remediation and remaining limits

- Fixed the independent review's shared-lease mismatch by requiring the canonical `~/CGRA-Research` workspace and using the same `logs/.review-run.lock` as smoke and restore. The watchdog inherits the lock descriptor and holds it until its cgroup drains after dispatcher loss.
- Added explicit `exec_chain`, reviewed command digest, absolute path pin checks, and symlink rejection. These reduce accidental or mutable code/input substitution; the release and review evidence still require an authenticated approval workflow.
- Adapter output is now only a mapper claim. Mapping and proof claims become `MAPPING_CLAIM_UNVERIFIED`; `validation` stays `NOT_EVALUATED` and `comparison_eligible` is always false. No independent external witness/proof validator is implemented or called by this draft.
- Resume skips an `INTERRUPTED` attempt and can continue to later queued trials; it never retries that attempt automatically. Cgroup population is read from hierarchical `cgroup.events`, and process execution time is reported separately from cleanup time.
- The VM session has `memory.max=max` and `pids.max=max`; the user cannot write delegated controls. The supervisor rejects dispatch. No actual mapper dispatch, watchdog kill, populated-cgroup recovery, pilot, or measurement was run.
- Independent reviewer scored the earlier draft 73/100 (`CHANGES_REQUIRED`). The items above are candidate remediation, not approval. A fresh independent G4 review is pending. G3 also remains blocked.

The supervisor remains infrastructure preparation only. G4/G5 and all measured comparisons remain blocked until the fresh independent review passes, an independent validator is integrated and reviewed, G3 approves a matching contract, and the existing VM provides delegated hard resource controls.
