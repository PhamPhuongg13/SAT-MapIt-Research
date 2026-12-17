# WP30 — REPRODUCIBILITY RECOVERY REPORT

- **Nguồn khôi phục:** `docs/master_research/20261217t0736z/linux_vm_pilots/trials/` (144 thư mục lượt chạy được `rsync` từ Linux VM `cgra` trong chiến dịch `9e28a32e`, đã được commit đầy đủ tại nhánh `agy/overnight-opt-20261215`).
- **Script tái kiểm chứng:** `scripts/replay_wp30_witnesses.py`
- **Manifest kiểm chứng:** `docs/wp26_remediation_campaign/20261217t0932z/WP30_LINUX_WITNESS_RECOVERY_MANIFEST.json`

## Kết quả Replay Độc lập
- **Tổng số thư mục trial:** `144` (trong đó `9` lượt timeout của `o6`/`o6_b` trên `near_star-24` và `high_fanout-24` không có `witness.json`, khớp chính xác `144 - 9 = 135` lượt `PROVEN_FEASIBLE`).
- **Tổng số `witness.json` khôi phục được:** **`135 / 135`** (`114` lượt dùng `stage6_input/` + `docs/overnight/supervisor/stage6_validator.py`, `21` lượt dùng `stage6_problem.json` + `docs/overnight/independent_review/remediation/strict_ra_validator.py` + `stage6_validator.check_allocation`).
- **Kết quả replay local qua validator độc lập:** **`135 / 135 PASSED` (`0 failed`)**.
- **Provenance trong manifest:** Manifest ghi nhận đầy đủ `trials_root`, `validator_script`, `validator_sha256`, `strict_ra_validator_script`, `strict_ra_validator_sha256`, `replay_script`, `git_head`, `python_version`, cùng từng trial gồm `case`, `variant`, `rep`, `model`, `register_count`, `minimum_ii`, `execution_sha`, `input_sha256`, `canonical_topology_hash`, `witness_path`, `witness_sha256` (tính trực tiếp trên đĩa), `problem_or_input_path`, `validator_command`, `replayed_validator_ok`, `validator_returncode`, `validator_stdout` và `validator_stderr`.
- **Giới hạn dữ liệu lịch sử:** Các thư mục trial được `rsync` từ Linux VM chỉ chứa `trial_record.json`, `_worker_result.json`, `witness.json` và `stage6_input/` hoặc `stage6_problem.json` (không kèm raw runner stdout/stderr log riêng của VM). Toàn bộ `135/135` witness đã được tái kiểm chứng độc lập bằng replay local.
- **VM `cgra`:** Không bật lại VM để thực hiện khôi phục.
