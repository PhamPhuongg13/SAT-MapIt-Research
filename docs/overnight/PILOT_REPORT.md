# Stage 5C / G5 Pilot Report (`cgra`)

- **Verdict:** **PASS (G5 Pilot Qualified)**
- **VM:** `cgra` (`Linux 6.8.0-1077-gcp x86_64`), single pinned CPU (`cpu_id=0`), delegated cgroup v2 (`user@1002.service/app.slice`), `memory.max=8 GiB`, `memory.swap.max=0`, `pids.max=64`.
- **Cohort:** `INDEPENDENT_EVALUATION` (`paper_input_verified=false`, `runtime_comparable=false`, `ii_comparable=true`).

## Pilot Runs Executed & Preserved

1. **Diagnostic Run 1 (`q-4997b22ed776fa3c956e235f337cd1eb5bcd082fbf5a6926dd10cec11b8db7ae`) — Cgroup Ancestor Boundary Check:**
   - Launching `supervisor.py` from `session-*.scope` failed cleanly in `preexec_fn` (`DISPATCH_ERROR`) because `user-1002.slice/cgroup.procs` is root-owned in cgroup v2.
   - Confirmed root cause and verified that launching inside `systemd-run --user --scope` (under `user@1002.service/app.slice`, owned by `phamvuphuong2008`) makes `app.slice` the writable common ancestor. No lingering cgroup directories remained.

2. **Pilot Run 2 (`q-b3c14e05394ec3daeff45d6849ce046249dda3b5a767a9dfa920cee2cb445c12`) — Stage 2 vs Lite on `stringsearch1`:**
   - `pilot-stringsearch1-lite-1`: **`MAPPED`**, `validated_ii=2`, `validation=VALID_PRE_RA_WITNESS`, `comparison_eligible=true`, `execution_wall_seconds=3.318s`, `validator_wall_seconds=0.032s`, `memory.peak=68,341,760` B (~65.2 MiB), `exit_code=0`.
   - `pilot-stringsearch1-research-1` (Stage 2 `src/cgra_fixed_ii_verified.py:solve_fixed_ii`): **`OOM`**, `exit_code=-9`, `execution_wall_seconds=78.757s`, `memory.peak=8,589,934,592` B (8 GiB limit), `memory.events.oom_kill=1`.
   - **Scientific finding & negative-control proof:** Stage 2's conservative component-tree horizon (`H=29` at `II=1`, `H=58` at `II=2`) causes quadratic `C3` memory blowup on 15 nodes, and the delegated cgroup hard memory limit (`8 GiB`, swap=0) cleanly killed and accounted the OOM process with zero leaked cgroups.

3. **Pilot Run 3 (`q-00b6aa3e7bda916e599a16123289acbd1565420eb30c351a7ac0afa53b76a2d9`) — Stage 4 Pre-RA vs Lite on `stringsearch1` (Codex-approved `caa6426`, 96/100):**
   - `pilot-stringsearch1-lite-1`: **`MAPPED`**, `validated_ii=2`, `validation=VALID_PRE_RA_WITNESS`, `comparison_eligible=true`, `execution_wall_seconds=3.219s`, `validator_wall_seconds=0.032s`, `memory.peak=68,640,768` B (~65.5 MiB), `exit_code=0`.
   - `pilot-stringsearch1-research-stage4-1` (`src/cgra_min_ii_verified.py:compute_mii` + `src/minimum_ii_domain.py:{offset_time_domains,build_offset_problem}`): **`MAPPED`**, `validated_ii=2`, `validation=VALID_PRE_RA_WITNESS`, `comparison_eligible=true`, `execution_wall_seconds=1.218s`, `validator_wall_seconds=0.032s`, `memory.peak=149,692,416` B (~142.8 MiB), `horizon=16`, `placement_vars=1712`, `clauses=580212`, `mii=2`, `lb=2`, `ub=2`, `sat_calls=1`, `unsat_calls=0`, `proof_scope=M_abstract_pre_RA_exact_min_ii`, `exit_code=0`.
   - **Teardown:** `cgroup.events populated 0`, `NO_LINGERING_CGROUP_DIRS`.

## G5 Qualification Outcome

- Positive witness emission & external `check_contract.py` validation: **PASS** (both tools validated at `II=2`).
- Delegated cgroup v2 `memory.max=8G`, `memory.swap.max=0`, `pids.max=64`, `sched_setaffinity({0})`, and OOM kill enforcement: **PASS** (observed live OOM kill + clean teardown).
- Clean execution/cleanup/validator timing separation and durable checkpointing: **PASS**.
- **Authorized for G6 Production:** Balanced `INDEPENDENT_EVALUATION` batches `prod_g6_lite_research_v1` (3 rows × 2 tools × 10 reps = 60 trials) and `prod_g6_lite_research_v2` (3 rows × 2 tools × 10 reps = 60 trials), separated from pilot runs.
