# WP01 Campaign Checkpoint

- Campaign `20261215t165621z`, branch `ovn/wp01`, pinned base `90045c9b5270158c9afa891e82bba0974b3e9d61`.
- State `MARATHON_IN_PROGRESS`; hard deadline `2026-12-15T23:00:00Z`.
- WP01 adds `tables/run_isolated_confirm.py`: one fresh child per SHA11 trial, separate solver `inner_s` and process `wall_s`, per-child peak RSS, tracemalloc, input SHA-256 values, solver/runtime versions, placement and allocation witnesses, and independent Stage 6 witness validation for A0 and A1.
- WP01 adds mutation coverage proving the Stage 6 validator rejects an invalid A0 placement and a corrupted A1 register-allocation witness.
- O28/O29 challenge cases now use 4x4, 6x6, or 8x8 torus connectivity, `max_ii=16`, and the requested 32–48 node scale. `hard_unsat` is caused by an impossible zero-distance self recurrence rather than undersized PE capacity.
- `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_marathon_wp01.py tests/minimum_ii/test_overnight_o28_o29.py` passed: 12 tests.
- Verified bundle `/tmp/wp01.bundle` contains commit `b232d692586985ab7566faf00c3ee2b5b4688f02` based on the pinned SHA.
