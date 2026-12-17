# WP30 — REPRODUCIBILITY RECOVERY REPORT

- **Nguồn khôi phục:** `docs/master_research/20261217t0736z/linux_vm_pilots/trials/` (144 thư mục lượt chạy được `rsync` từ Linux VM `cgra` trong chiến dịch `9e28a32e`, trước đó chưa được commit lên git).
- **Manifest kiểm chứng:** `docs/wp26_remediation_campaign/20261217t0932z/WP30_LINUX_WITNESS_RECOVERY_MANIFEST.json`

## Kết quả Replay Độc lập
- **Tổng số thư mục trial:** `144` (trong đó `9` lượt timeout của `o6`/`o6_b` trên `near_star-24` và `high_fanout-24` không có `witness.json`, khớp chính xác `144 - 9 = 135` lượt `PROVEN_FEASIBLE`).
- **Tổng số `witness.json` khôi phục được:** **`135 / 135`** (`114` lượt dùng `stage6_input/` + `stage6_validator.py`, `21` lượt dùng `stage6_problem.json` + `strict_ra_validator` + `stage6_validator.check_allocation`).
- **Kết quả replay local qua validator độc lập:** **`135 / 135 PASSED` (`0 failed`)**.
- **VM `cgra`:** Không bật lại VM để thực hiện khôi phục.
