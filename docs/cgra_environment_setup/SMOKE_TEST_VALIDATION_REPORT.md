# Smoke test and witness validation

Execution host: existing `cgra` VM. Fixtures are the pinned upstream files listed in `environment/fixtures.json`; no synthetic DFG was created or converted. Timeout is 180 seconds. Per-run raw logs, machine-readable manifests, validation JSON and resource summaries are stored under the VM's `~/CGRA-Research/logs/review-*` paths and indexed in `logs/remediation/`.

| Tool | Result | Achieved II | Validated | Explicitly unverified |
|---|---|---:|---|---|
| Lite | Mapping completed; partial witness | 2 | Input/source pin, node coverage, PE/time occupancy, dependency timing, torus adjacency, kernel/II consistency | Cross-iteration value retention where the log does not expose it |
| Original HEAD | Mapping completed; partial witness | 3 | SAT candidate, post-RA and assembly return marker, kernel/instruction-object consistency, applicable coverage/occupancy/timing/topology | Physical register namespace/constraints and liveness, operation semantics, textual assembly correspondence |
| Original historical snapshot | Mapping completed; partial witness | 2 | Same exposed checks as HEAD | Same register and assembly limits |
| Research regression | Tests passed | n/a | 256 tests passed, zero skipped; pinned integration dependencies | No performance comparison; demo feasibility is limited to its declared proof scope |
| RAMP v1.00 | Mapping completed; partial witness | 7 | Completion after II report, kernel structure/footer, node coverage, occupancy, exposed dependency/topology checks, RF file shape; versioned GCC `.4` binary | Route reconstruction, memory/link conflicts, true physical register integrity and liveness |
| RAMP v2.0 | Mapping completed; partial witness | 2 | Same exposed checks as v1.00; versioned GCC `.4` binary | Same RAMP limits |

For Original, the external driver emits `original-witness.json` only after `generateMapping` and `printAssembly` return. This guards against upstream RA failure paths that exit with status 0. The driver does not call into or edit mapper internals beyond observing their returned objects. Register values are retained verbatim; their physical domain is not asserted when the output encoding is undocumented.

The exit code `3` from the smoke wrapper means “mapping completed, witness partially validated”; it is intentionally distinct from `0` full validation, `1` failure/invalid witness, `2` unsupported input, and `124` timeout. A missing check never becomes full validation.

No full benchmark, Stage 5C pilot, or DATE reproduction was run. PathSeeker remains blocked. During one retest the OS unattended updater changed GCC; preflight rejected RAMP until separate version-specific binaries were built and pinned. The update was not rolled back.

After the independent reviewer found a Python startup-hook false-pass path, all mapper subprocesses were changed to `-I -S`, with the venv site-packages directory inserted explicitly. A rogue-hook CLI test and all six mapper smoke tests were rerun on `cgra`. Only `site.setquit()` is called to preserve upstream use of the `exit()` builtin; site initialization and `.pth` processing remain disabled.
