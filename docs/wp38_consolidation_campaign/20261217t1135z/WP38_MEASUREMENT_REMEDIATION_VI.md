# WP38 — MEASUREMENT CORRECTNESS & REMEDIATION REPORT

## 1. Nguyên nhân gốc
Trong WP36, `src/cgra_repro_runner.py` đọc `/sys/fs/cgroup/<path>/memory.peak` từ cgroup dùng chung của tiến trình cha, dẫn đến `249/249` lần chuyển trial có `cgroup_memory_peak_mib` không giảm (kế thừa đỉnh bộ nhớ từ các trial trước).

## 2. Khắc phục trong `cgra_repro_runner.py` & `cgra_a1_official_runner.py`
- Trên Linux, mỗi trial được bọc trong một scope cgroup v2 riêng (`systemd-run --user --scope -q --unit=<unique_id> -p MemoryAccounting=yes -- ...`) khi khả dụng.
- Kiểm tra `/proc/<pid>/cgroup` của worker có chứa đúng `cgroup_identity` (`cgroup_worker_membership_verified`).
- **Nguyên tắc cứng:** Chỉ ghi `cgroup_peak_bytes` / `cgroup_memory_peak_mib` khi `cgroup_isolated == True` và `cgroup_worker_membership_verified == True`; nếu không cách ly được, trả về `None` (tuyệt đối không xuất `memory.peak` của cgroup dùng chung).
- Phân tách rõ 4 chỉ số bộ nhớ:
  1. `worker_vmhwm_bytes` / `worker_vmhwm_mib`: đỉnh bộ nhớ vật lý riêng của process worker (`VmHWM` trên Linux).
  2. `worker_sampled_rss_bytes`: RSS lấy mẫu định kỳ `0.05s`.
  3. `process_tree_peak_bytes`: tổng RSS cây tiến trình (`ps -g <pgid>`).
  4. `cgroup_peak_bytes`: đỉnh cgroup v2 cách ly từng trial (kèm `cgroup_path`, `cgroup_identity`, `cgroup_memory_max_bytes`, `cgroup_peak_timestamp_utc`).
  5. `python_tracemalloc_peak_bytes`: đỉnh cấp phát bộ nhớ Python (`tracemalloc`).

## 3. Kiểm chứng & Đính chính WP36
- Regression test [test_mr_wp38_memory_isolation.py](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/overnight-opt/tests/minimum_ii/test_mr_wp38_memory_isolation.py) (`2 passed`): xác nhận chuỗi cấp phát `64 MiB` → `1 MiB` không kế thừa peak ở trial thứ hai, và cgroup dùng chung bị chặn (`cgroup_peak_bytes = None`).
- Đính chính không phá hủy dữ liệu gốc: [WP36_MEMORY_AMENDMENT_WP38.json](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/overnight-opt/docs/wp38_consolidation_campaign/20261217t1135z/WP36_MEMORY_AMENDMENT_WP38.json) gắn nhãn `cgroup_memory_peak_mib` của WP36 là `SHARED_CGROUP_NON_ISOLATED_INVALID`, giữ nguyên `worker_peak_rss_mib` (`VmHWM`) là hợp lệ.
