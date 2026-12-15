# WP24 — Scalability Study

A1 register allocation with R=4; 4x4, 6x6, and 8x8 torus grids. Each of the 20 solver trials ran in a fresh subprocess with a 15 s wall cap. The deterministic workload is a sparse forward DAG with distance-1 recurrence edges. Feasible results were checked by `strict_ra_validator` and `stage6_validator`.

The sweep produced 0 validator-approved feasible witnesses and 16 wall-cap timeouts. `SEARCH_LIMIT_REACHED` is reported separately from timeouts; it means the solver ended without a minimum-II proof.

| Nodes | Grid | Variant | Status | II | Inner s | Wall s | Peak RSS MiB | Valid |
|---:|:---:|:---|:---|---:|---:|---:|---:|:---:|
| 16 | 4x4 | O0 | WALL_TIMEOUT | None | None | 15.008536 | 230.469 | None |
| 16 | 4x4 | O6 | SEARCH_LIMIT_REACHED | None | 7.393513 | 7.46487 | 119.156 | None |
| 16 | 4x4 | O6-Prog | SEARCH_LIMIT_REACHED | None | 4.23363 | 4.299112 | 108.844 | None |
| 16 | 4x4 | O9 | SEARCH_LIMIT_REACHED | None | 5.134768 | 5.196811 | 84.188 | None |
| 24 | 6x6 | O0 | WALL_TIMEOUT | None | None | 15.00877 | 510.703 | None |
| 24 | 6x6 | O6 | WALL_TIMEOUT | None | None | 15.005695 | 180.391 | None |
| 24 | 6x6 | O6-Prog | WALL_TIMEOUT | None | None | 15.008808 | 319.828 | None |
| 24 | 6x6 | O9 | SEARCH_LIMIT_REACHED | None | 12.434826 | 12.499419 | 163.562 | None |
| 32 | 6x6 | O0 | WALL_TIMEOUT | None | None | 15.008671 | 518.703 | None |
| 32 | 6x6 | O6 | WALL_TIMEOUT | None | None | 15.006638 | 284.188 | None |
| 32 | 6x6 | O6-Prog | WALL_TIMEOUT | None | None | 15.014594 | 642.469 | None |
| 32 | 6x6 | O9 | WALL_TIMEOUT | None | None | 15.006387 | 199.141 | None |
| 48 | 8x8 | O0 | WALL_TIMEOUT | None | None | 15.012261 | 791.984 | None |
| 48 | 8x8 | O6 | WALL_TIMEOUT | None | None | 15.010328 | 399.531 | None |
| 48 | 8x8 | O6-Prog | WALL_TIMEOUT | None | None | 15.012088 | 701.125 | None |
| 48 | 8x8 | O9 | WALL_TIMEOUT | None | None | 15.008391 | 324.453 | None |
| 64 | 8x8 | O0 | WALL_TIMEOUT | None | None | 15.01248 | 726.969 | None |
| 64 | 8x8 | O6 | WALL_TIMEOUT | None | None | 15.01068 | 512.766 | None |
| 64 | 8x8 | O6-Prog | WALL_TIMEOUT | None | None | 15.014712 | 971.031 | None |
| 64 | 8x8 | O9 | WALL_TIMEOUT | None | None | 15.009094 | 392.766 | None |
