# Runner adversarial test report

Executed on VM `cgra` using `/usr/bin/python3 -I -S -B -m unittest discover -s tests -v` from an isolated remediation evidence directory. Final result: **29 passed, 0 failed**, 1.418 seconds. Raw stdout is retained in the VM remediation log bundle.

Cases include SAT followed by missing RA/assembly completion; invalid and truncated nonempty kernel; absent completion; timeout; nonzero exit; inconsistent or zero II; missing and duplicate nodes; PE/time collision; dependency timing violation; invalid topology; valid torus wrap; wrong revision; modified tracked source, graph and binary; and explicit partial witness classification. Malformed Original register evidence is rejected. CLI tests fail closed on wrong pins, modified inputs/binaries, and rogue `.pth`/`sitecustomize.py` hooks attempting to spoof 256 passing Research tests. Additional tests prove timeout/TERM kill descendants, distinct workspaces serialize on one lease, and the supervisor rejects the current non-delegated cgroup.

All six supported tool smoke entries were then run through the CLI preflight. Research reports all 256 regression tests passed with no skips. Lite, both Original revisions and both RAMP versions report mapping completion with partial independent witness validation. Raw run manifests and validation reports are retained per run.

Limitations: tests exercise validator functions and timeout process cleanup, but do not yet establish all production supervisor properties (detached deadline watchdog, hard resource cgroup limits, independent queue resume under host restart). The VM does not delegate writable memory/pids cgroup controls, so pilot dispatch is blocked. Independent reviewer has not yet assigned a remediation score.
