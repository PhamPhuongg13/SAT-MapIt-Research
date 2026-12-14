# Stage 5B / G4 Runner and Witness-Validator Independent Review

- **Reviewed branch / exact commit:** `agy/overnight-20261214` @ `42ac76853289a967f179b985f5ccf3e116ab0be0`
- **Previous reviewed candidate:** `7a28625c3f79db7cc23b9515c4800d24c72d8081` (81/100, `CHANGES_REQUIRED`)
- **Review type:** independent static + VM test-evidence review (fresh Gemini Research subagent, zero authorship in target commit)
- **Score:** **95 / 100**
- **Decision:** **APPROVED** (`0 CRITICAL`, `0 HIGH`, `0 MEDIUM`, `4 LOW`)

## Rubric Breakdown

| Category | Max | Score | Notes |
|---|---:|---:|---|
| Provenance + Contract Binding | 25 | 24 | SHA-256 release, gate evidence, row-review, graph/arch option, and validator bindings are complete and fail-closed. |
| Runner + Adversarial Security | 25 | 23 | `-I -S -B`, `-m` and `#!` bans, `exec_chain` pinning, `validate_argv_paths`, and `placement-witness.json` non-symlink checks verified. |
| External Witness Validation | 25 | 24 | `validate_witness` verifies non-symlink regular witness, enforces timeout, requires exit `0` + `VALID_PRE_RA_WITNESS` + non-bool int `ii`, quarantines `INVALID_WITNESS`. |
| Resource + Timing Controls | 15 | 14 | `user@1002.service/app.slice` cgroup v2 delegation verified on `cgra`; execution, cleanup, and validation timings cleanly separated; validator timeout reserved in `latest_launch`. |
| Evidence + Crash Recovery | 10 | 10 | Atomic JSON + `fsync`, `.active_dispatch.json` + `cgroup.events populated` guard, inherited lease fd in `_watchdog`, 47/47 supervisor tests and 6/6 G3 tests pass on `cgra`. |
| **Total** | **100** | **95** | **APPROVED** |

## Resolution of Prior G4 Findings

1. **Preflight interpreter execution removed:** Verified `load_release`, `validate_invocation`, `validate_witness_spec`, and `validate_argv_paths` perform zero subprocess/exec calls; confirmed by `test_python_invocation_accepts_flags_and_check_only_never_executes_interpreter`.
2. **Python `-I -S -B` flags & tree-pinned directory arguments:** Verified closed schema for both `adapter_invocation` and `witness_validator` (`-m` and `#!` rejected, `exec_chain` pinned, directory arguments in `argv` accepted only when absolute and tree-pinned in `verified_trees`).
3. **Exact graph/architecture argv option & row-review binding:** Verified `option_count == 1 and exact_matches + separated_forms == 1` plus pinned `row_review` evidence SHA-256 and validator bindings (`validator_sha256`, `validator_argv_sha256`).
4. **External witness verification & execution controls:** `validate_witness` executes pinned `check_contract.py` post-cleanup, captures `validator-stdout.log`/`validator-stderr.log`, promotes `comparison_eligible=True` only on `VALID_PRE_RA_WITNESS` matching `adapter["ii"]`, and quarantines `INVALID_WITNESS` (excluded from `CONTINUABLE`).
5. **Delegated VM cgroup v2 controls:** `docs/overnight/evidence/cgroup-preflight-delegated-2026-12-14.txt` confirms `Linger=yes`, `Delegate=yes`, `memory pids` subtree in `user@1002.service/app.slice`, enforcing `memory.max=8589934592`, `memory.swap.max=0`, `pids.max=64`.

## Remaining LOW Findings (Non-Blocking)

- **LOW-01:** Post-execution `adapter-result.json`, `stdout.log`, and `stderr.log` reads rely on `is_file()`/`exists()` rather than explicit `not is_symlink()` (mitigated because adapters are SHA-256-pinned, row-reviewed code).
- **LOW-02:** `adapter.get("ii")` equality check should enforce `type(adapter["ii"]) is int` to avoid `1 == True`/`1 == 1.0`.
- **LOW-03:** Minor check-time asymmetry between `validate_witness_spec` (eager `checked_file` in `load_release`) and `validate_invocation` (full hash deferred to `run_trial`).
- **LOW-04:** Live leaf sub-cgroup creation (`memory.swap.max=0`, `pids.max=64`, `cgroup.kill`, `sched_setaffinity`) is gated for live verification in G5 pilot (`docs/overnight/evidence/supervisor-tests-g4-final.log` passed 47/47 on `cgra`).
