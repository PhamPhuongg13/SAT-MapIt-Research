# Stage 5B runner and comparison-gate independent review

- **Reviewed draft base:** `338b63ea03069ba5f6493fa23a9b7a94d8a4129e`
- **Review type:** independent static review of the supervisor, tests and workbook artifacts; no VM workload or test execution
- **Score:** 73/100
- **Decision:** `CHANGES_REQUIRED`
- **Latest reviewed candidate:** `7a28625c3f79db7cc23b9515c4800d24c72d8081`
- **Latest score:** 81/100, `CHANGES_REQUIRED`; zero CRITICAL, one HIGH, one MEDIUM

## Findings on the reviewed draft

| Priority | Finding | Candidate remediation/status |
|---|---|---|
| HIGH | Supervisor lease could differ from the smoke/restore lease; dispatcher loss could release it while an orphaned trial was still active. | Candidate now requires canonical `~/CGRA-Research`, shares `logs/.review-run.lock`, and passes the locked file descriptor to the watchdog. VM schema tests pass; real orphan/cgroup behavior remains unqualified. |
| HIGH | Only `argv[0]` was pinned; an interpreter could run an unpinned script or use unpinned absolute input. | Candidate adds a pinned `exec_chain`, exact reviewed argv digest, absolute path pin checks and symlink checks. VM tests cover script/input/digest/symlink rejection. |
| HIGH | Adapter self-reported validation and proof scope could be treated as evidence. | Candidate downgrades all adapter mapping/proof claims to `MAPPING_CLAIM_UNVERIFIED`, sets validation `NOT_EVALUATED` and `comparison_eligible=false`. No independent external proof/witness validator is integrated; results cannot pass comparison eligibility. |
| MEDIUM | An interrupted row stopped later queued work under the same release. | Candidate marks the interrupted attempt immutable, skips it without retry and continues to later `NOT_RUN` rows; unit coverage added. |
| MEDIUM | Local `cgroup.procs` misses descendants in child cgroups; runtime included cleanup. | Candidate checks hierarchical `cgroup.events populated` and separates execution wall time from cleanup. A delegated-cgroup pilot is still needed to qualify measurement boundaries and kill behavior. |
| MEDIUM | Workbook dashboard and review tabs displayed stale environment and runner gate decisions. | Generator now records G2 `6700048` at 92/100 and the historical G4 82/100 decision on `0dbdb62`. Workbook regenerated and checksums verified. |

## Gate interpretation

This report records the review of the original draft and its scoped findings. It does not approve the candidate fixes. G3 remains `BLOCKED` because no independently approved matched graph and comparison contract is available. G4 is pending independent review of the candidate and cannot be approved while the external witness/proof validation path is absent. G5 remains `BLOCKED / NOT_RUN`; the VM user cannot enforce delegated memory/PID limits. No measured trial or pilot was started.

The independent spreadsheet review verified the nine published SHA checksums, XLSX ZIP and 19 tabs, 44 published rows, 44 DATE blockers, and empty measured/matched/witness result exports. Its stale gate/dashboard finding is corrected in this generation.

## Candidate re-review checkpoint

The independent reviewer checked the exact pushed candidate. The earlier HIGH is not fully closed: preflight executes a Python interpreter before verifying its bytes or entering a cgroup, and the schema's `exec_chain` requirement rejects the normal Python `-I -S -B` command line. The reviewer also found graph/config binding used substring matching, so a separately pinned path suffix could satisfy a weaker prefix check.

The reviewed candidate's exact sources passed 31/31 schema/checkpoint tests on VM `cgra`; logs and source digests are in `evidence/supervisor-tests-v8.log`. G4 remains `CHANGES_REQUIRED`. The next revision removes interpreter execution from preflight, separates path-only `exec_chain` from Python flags, and requires exact graph/config argument tokens with a unique option. Tests for valid Python invocation, no process spawn in check-only, and pinned path-suffix rejection are being added. A fresh independent review is required for that revision. Live mapper dispatch, delegated cgroup kill/recovery, and independent witness validation remain unqualified.
