# Checkpoint cuối — REC-WP23-27

- **Nhánh nguồn:** rec/wp23-27.
- **Implementation SHA:** 0c3c1ae0b7a2cadbc5d76f201948a4e859ac197f (pinned checkout; không có thay đổi mã solver).
- **Test SHA:** NOT_RUN cho REC-WP23-27; không chạy pytest. Regression artifacts lịch sử giữ nguyên SHA ghi trong từng JSON.
- **Benchmark code SHA:** 0c3c1ae0b7a2cadbc5d76f201948a4e859ac197f.
- **Benchmark data SHA-256:** result CSV 66e994af99f9e6cb5e0c44b56f73027ea5d2343764134993aab9576441ed1e0e; raw JSONL 93633e2f58f1ec159e9c87108177440c2c11df988c8f405acfbd56fbc5a39f28; sparse16 profile 0cd64ce37c7b273c81f9668a7501f729130da029e0c93098cb75072e6fff164c; inputs 9888f039fa9d8610fa1c4e15db41f2f49abbab456f9c5b34b99bd2f9798d211f.
- **Audit SHA:** 0c3c1ae0b7a2cadbc5d76f201948a4e859ac197f (source revision inspected); scientific report is bounded to recorded local runs and historical artifacts.
- **Ablation:** 42 runs (7 cases × 6 configurations), 12-second process cap, RA 5 seconds, temporal budget 4 assignments/2 seconds. O6 remains reference finalist.
- **VM:** TERMINATED, read-only status recorded at 2026-12-16T02:54:54Z as specified by the work request. No cloud VM was started or accessed; this status was not independently queried from a cloud control plane.
- **Bundle:** Complete-history bundle created with the requested no-hardlinks clone procedure and verified by git bundle verify plus a fresh clone/checkout. First verified package commit e80c8a98a91a4898f18f7e8647a8ee76c16b49f9; the refreshed branch head and final bundle SHA-256 are reported in the completion packet.
- **Checksums:** SHA256SUMS covers every regular file in this directory except itself and __pycache__; verification command: shasum -a 256 -c SHA256SUMS.
- **Scope limits:** one run per algorithm/input; no warm-up, randomized ordering, or repeated-trial statistics; hard timeouts are censored observations. No adaptive optimality claim.
