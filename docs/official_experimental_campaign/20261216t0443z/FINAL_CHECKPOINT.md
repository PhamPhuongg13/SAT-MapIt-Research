# Checkpoint cuối — EXP-WP15 + EXP-WP16

- **Branch:** `exp/wp15-16`.
- **Current checkout SHA trước gói tài liệu:** `bffb62952a1fd276ebdf9ac1b4eff886d7e099de`.
- **Implementation SHA:** `bffb62952a1fd276ebdf9ac1b4eff886d7e099de` (implementation được pin, không thay đổi trong WP này).
- **Regression source SHA:** `a4939765f023bff1c69df8c6eeb477e229b8eec5` (SHA trong `LINUX_REGRESSION_RESULTS.json`; 1287 passed / 10 failed / 8 skipped / 98 subtests passed; WP24 bounded run timed out).
- **Benchmark source SHA:** `e270b152db74217e38e37c61386dcf8382931a7b` from `VM_ENVIRONMENT_MANIFEST.json`; `git diff e270b152db74217e38e37c61386dcf8382931a7b..HEAD -- src/` = **0 lines** (toàn bộ mã nguồn solver/runner trong `src/` giống hệt nhau giữa bản chạy trên VM và HEAD kiểm toán); `dirty_worktree=true` trên VM chỉ do runner ghi artifact kết quả trực tiếp vào `docs/official_experimental_campaign/20261216t0443z/`. 187 raw rows, 186 unique execution SHA values. Raw JSONL SHA-256: `5fb67e6d0ab7430a6557babff231bfb1b37611575f73472cab6cc46fa66f9daa`; result CSV SHA-256: `d7ca12884f5e377c01d727992d7a66014cebbb721aff5fc34bfc1804c7eb835c`.
- **Validator SHA:** `8615591650fd71875fcafb43fb29ca72349ed5e427c40b4c07e85fb7ebf1fcb9` (one unique SHA in raw JSONL); 136 witness rows accepted by independent validation.
- **Documentation package/current branch SHA:** reported after commit as the bundle ref `refs/heads/exp/wp15-16`; it is kept outside this checkpoint to avoid a self-referential commit ID.
- **Independent Review SHA (`EXP-WP18`):** `3d60d396ce6bb6e532f13f274e1c656676895200` (`CONDITIONAL PASS — 92/100`, Critical 0, High 0, Medium 1 documentary SHA traceability, Low 0; initial consolidation `7ca230148e56569fda0646328a62097cef749a07`).
- **VM:** cgra được ghi `TERMINATED`, kiểm tra lúc `2026-12-16T06:39:04Z` trong `VM_SHUTDOWN_REPORT.md`.
- **Deliverables:** báo cáo thống kê và khoa học, CSV claim matrix, agent ledger, ba SVG, script tái lập và checksums.
- **Bundle:** `/tmp/exp_wp15_16.bundle`, tạo/verify và commit hash báo trong phản hồi hoàn tất.
- **Integrity:** checksum manifest bao tất cả regular files của campaign dir, ngoại trừ chính manifest và `__pycache__`; xác minh bằng `shasum -a 256 -c SHA256SUMS`.
