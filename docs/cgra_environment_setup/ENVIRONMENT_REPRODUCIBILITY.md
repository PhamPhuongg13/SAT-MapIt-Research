# Environment reproducibility

All actual restoration, builds, regression tests and mapper smoke executions described here ran on the existing VM `cgra`; local machine use was orchestration and documentation only.

## Pinned state

The machine-readable source is `environment/pins.json`; dependency exact pins are in `environment/locks/{original,lite,research}.txt`; immutable fixture digests and graph metadata are in `environment/fixtures.json`.

| Component | Revision / version |
|---|---|
| OS / Python / compiler | Ubuntu 22.04.5 LTS / CPython 3.10.12 / GCC and G++ `11.4.0-1ubuntu1~22.04.4` |
| SAT-MapIt Original HEAD | `82c30993b087fb1b836f7e5d485bcc6db04b6fe7` |
| SAT-MapIt Original historical snapshot | `4c2b09452f6cfccd708449da9a2630a39fd32833` |
| SAT-MapIt-Lite | `65f042e4f1e8cf488b366cbc58a5daeea9a308f4` |
| SAT-MapIt-Research | `120fe154d80eab7caf987bde697bdff957aae1ff` |
| CCF RAMP v2.0 | `866785044bd915e4c1d5dce3d601fbe3886bd4e8`; binary SHA-256 `68551ca7ee4ff48dc5dce4e9f7514386d11cba7e025dd3bda22ab3ac043915b2` |
| CCF RAMP v1.00 | `1dd8772d88d867b6051226ed273f4109da41099f`; binary SHA-256 `f89c64104e3f7993ca9316fe98c8cd6f55bbf3e04cbf54b812473bcbfb144a60` |

Each mapper uses its own Python environment. RAMP binaries are separately built. The exact RAMP command, source lists, flags, output digest and compiler identity are checked and stored as build provenance. During this task the unattended security updater advanced GCC from `.3` to `.4`; the original binaries remain preserved and new builds use version-specific paths. Automatic updates were left enabled. v1.00 needs the compatibility include `-include math.h`; no source is patched. Do not build LLVM for these smoke tests: Original HEAD uses its pinned native fixture and the historical mapper uses its upstream legacy fixture.

## Restore and verify

On `cgra`, with the setup bundle present at `docs/cgra_environment_setup/`:

```sh
scripts/restore-environment.sh "$HOME/CGRA-Research"
scripts/capture-environment.sh > "$HOME/CGRA-Research/logs/environment-capture.txt"
```

Restoration reuses valid installations, rejects revision/source/dependency/binary mismatches, and holds the same exclusive VM lease as the smoke runner. To qualify restoration without replacing working state, use a fresh directory under `~/CGRA-Research/logs/restore-isolated.*`; the successful qualification path and raw log are recorded in the smoke validation report.

## Execution controls

`scripts/run-smoke.sh <tool> --timeout 180` accepts only pinned tool names. It verifies provenance before launching and invokes mapper interpreters with `-I -S`. The runner adds only the matching pinned venv `site-packages` path after checking `pyvenv.cfg` and distribution versions. Python does not process venv `.pth`, `sitecustomize.py` or user startup modules. It calls `site.setquit()` only to retain the standard `exit()` builtin needed by upstream code; it does not call `site.main()` or `site.addsitedir()`. Each run gets a fresh bytecode cache prefix, a single VM-wide `flock`, process-group cleanup, timeout, resource-usage output, atomic JSON manifests and CSV summary. `CGRA_WORKSPACE` can select a workspace under the same VM but does not change the shared lease location.

The current VM user cannot set hard memory or process count limits in its delegated cgroup. Restoration and smoke tests are qualified; unattended comparative execution is not. Any future supervisor must fail closed until the required resource controls are demonstrated without host policy changes.
