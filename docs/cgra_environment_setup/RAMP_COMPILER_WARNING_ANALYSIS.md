# RAMP `change` warning analysis

The original GCC 11.4 builds for RAMP v1.00 and v2.0 reported `warning: 'change' may be used uninitialized` at the `if (!change)` after the feasible ASAP scheduling loop. The warning remains in the GCC `.4` rebuild logs under `logs/remediation/`, as well as `logs/ramp-v1-build.log` and `logs/ramp-build.log`; no diagnostic is suppressed and upstream files remain unchanged.

In both pinned source snapshots, the affected loop is guarded by `while ((int)rest.size() > 0)`. Its body iterates `for (int i = 0; i < (int)rest.size(); i++)` and assigns `change = false` at the top of the first iteration before a path can reach the post-loop read. Scheduling paths assign `change = true`; unsuccessful scheduling leaves the initialized false value. If `rest` is empty, the while body and subsequent read are skipped. The variable is local to this single-threaded routine and has no concurrent writer.

On this control-flow analysis, no execution in the current source reads an indeterminate `change`. Compiler optimization does not change the defined control flow. The warning appears conservative because GCC does not prove the loop cardinality relation across the `rest` mutation and inner loop.

Both smoke fixtures complete ordinary scheduling paths; neither proves exhaustive coverage of resource exhaustion, memory scheduling and all retry states that keep `rest` nonempty. No claim is made about future versions or concurrent modifications. A separate diagnostic binary was not substituted for benchmark binaries; the recorded production build warning and exact source remain the evidence.
