# Stage 5B supervisor qualification report

The candidate supervisor is a draft in `supervisor/supervisor.py`; it has no production release and does not dispatch by default. It requires an explicit release SHA, independent G0–G5 evidence, row-level eligibility, `cgra`, the canonical shared workspace lease, and a writable delegated cgroup with memory and PID controls.

## VM tests

Latest suite executed on VM `cgra` from the isolated path `~/CGRA-Research/staging/overnight-supervisor-review.v12/` with:

```text
/usr/bin/python3 -I -S -B -m unittest -v
```

Result: **36 passed, 0 failed**. Raw stdout is retained at `evidence/supervisor-tests-v12.log`, including the command and source hashes. VM v9 exposed two fixture expectation errors; v10 passed 33 tests, v11 added row-review evidence and exact option binding, and v12 verifies combined and separate exact argument forms. The remote source was copied from this branch's exact `supervisor.py` and `test_supervisor.py`.

The copied VM files matched these local SHA-256 digests at execution: `supervisor.py` `ebc3ed51e2abb544f94447bb8666ae7424667b61121a513a5baee2fcad828759`; `test_supervisor.py` `02441fd8f96ba4145a9a8bb25484887d233346c73fbbad474a32c3690664dbeb`.

Coverage includes release and review digest checks, gate threshold and cohort rejection, closed command/adapter/mapper/graph/architecture pinning, Python `-m` rejection, dependency tree hashes, symlink rejection, duplicate IDs, deadline and flush-reserve rules, explicit interruption skip without implicit retry, shared lease exclusion, active-dispatch marker blocking, malformed and noncanonical cgroup marker rejection, adapter claim demotion, hierarchical `cgroup.events` interpretation, checkpoint recovery, and rejection of the actual non-delegated VM session cgroup.

## Remediation and remaining limits

- Fixed the independent review's shared-lease mismatch by requiring canonical `~/CGRA-Research` and using the same `logs/.review-run.lock` as smoke and restore. The watchdog inherits the locked file descriptor and holds it until its cgroup drains. A persistent active marker blocks other runs if dispatcher and watchdog both exit; cgroup state and canonical paths are validated fail-closed.
- Added a closed invocation schema, pinned executable chain, adapter/mapper revisions and digests, exact reviewed argv, graph/architecture hashes bound to row review, dependency tree hashes, absolute path pins and symlink rejection. The release and review evidence still require an authenticated approval workflow.
- Adapter output is now only a mapper claim. Mapping and proof claims become `MAPPING_CLAIM_UNVERIFIED`; `validation` stays `NOT_EVALUATED` and `comparison_eligible` is always false. No independent external witness/proof validator is implemented or called by this draft.
- Resume skips an `INTERRUPTED` attempt and can continue to later queued trials; it never retries that attempt automatically. Cgroup population is read from hierarchical `cgroup.events`, and process execution time is reported separately from cleanup time.
- The VM session has `memory.max=max` and `pids.max=max`; the user cannot write delegated controls. The supervisor rejects dispatch. No actual mapper dispatch, watchdog kill, populated-cgroup recovery, pilot, or measurement was run.
- Independent reviewer scored draft `0dbdb62` 82/100 and commit `7a28625` 81/100 (`CHANGES_REQUIRED`). The tested follow-up removes interpreter execution during check-only, accepts the reviewed Python command form, requires exact graph/config option binding, verifies hashed row-review files and enforces the new 270-minute cap. It passed 36/36 on `cgra` and still requires independent G4 review. Environment runner suite v7 passed 33/33 on `cgra`; its archived log is `evidence/environment-runner-tests-v7.log`. G3 also remains blocked.

The supervisor remains infrastructure preparation only. G4/G5 and all measured comparisons remain blocked until the fresh independent review passes, an independent validator is integrated and reviewed, G3 approves a matching contract, and the existing VM provides delegated hard resource controls.
