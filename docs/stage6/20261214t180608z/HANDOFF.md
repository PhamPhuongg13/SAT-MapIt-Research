# Stage 6 Handoff Checkpoint (`agy/stage6-20261215`)

- **Thời điểm cập nhật:** 2026-12-15T06:55Z (13:55 ICT)
- **Nhánh Git:** `agy/stage6-20261215` (cơ sở code đã kiểm thử: `4a8664225904653e0a6f7829337540929a3ff264`, tạo từ checkpoint Codex `1b59f16` + `abd8147`)
- **Trạng thái phiên:** `PAUSED_ACTIVE_VM_QUEUE` (VM `cgra` đang chạy hàng đợi V2 270 lượt đã niêm phong, có timer tự tắt tại `2026-12-15T10:52:59Z` tức `17:52:59 ICT`)

## 1. Tiến độ 115 mã S/A (40 S + 75 A)

- **Triển khai mã và test đơn vị / oracle cục bộ:** **115 / 115** (toàn bộ 40 S và 75 A đều đã có cài đặt thực thi hoặc đối chứng baseline và vượt qua **257 passed, 38 subtests passed** trong `pytest tests/minimum_ii/test_stage6_*.py docs/overnight/supervisor/test_stage6_v2_adapter.py`).
- **Phân bổ trạng thái hiện tại trong `EXPERIMENT_REGISTRY.csv`:**
  - `S ALREADY_IMPLEMENTED`: **3** (`A05`, `G01`, `M01`)
  - `S BENCHMARK_RUNNING`: **25** (đang chạy batch V2 270 lượt trên `cgra`, gồm `C03` và `D12` đã có sẵn 60 lượt Screen-R1)
  - `S APPROVED_FOR_BENCHMARK`: **12** (`B05, D11, D13, E02, E13, F08, F09, J12, K10, L01, L02, L03` đã qua review độc lập, không còn lỗi High/Critical)
  - `A APPROVED_FOR_BENCHMARK`: **20** (A-Wave 2 `D03–D08, D15–D20, E03–E10, F02–F07`)
  - `A REVIEW_REQUIRED`: **55** (A-Wave 1, 3, 4 đã sửa toàn bộ 4 lỗi `AW-H01, AW-H02, AW-M01, AW-L01` và pass `81/81` test, cần 1 lượt tái kiểm định trước khi chạy benchmark theo cohort)

## 2. Kết quả thực nghiệm đã thu hoạch

1. **Linux integration pilot + kiểm thử ngắt tải kiểm soát:** Pass 6/6 fixture cgroup v2 (`ok, crash, timeout, oom, interrupt, lost-dispatcher`), pass 6/6 lượt pilot `bit-count1`, và xác nhận `guest_batch_cutoff.sh shutdown` dừng unit đang giữ `flock`, poweroff và `cgra` về `TERMINATED`.
2. **Production Screen-R1 (`raw/screen-r1/`, 60/60 lượt hoàn tất, `cgra` đã xác nhận `TERMINATED` lúc `06:20:33Z`):**
   - `41 MAPPED` (`41/41` đạt validator độc lập: `9 VALID_PRE_RA_WITNESS` + `32 VALID_M_ABSTRACT_RA_WITNESS`), `3 TIMEOUT` (120s), `16 OOM` (8192 MiB).
   - `gsm1` A1 (`R=4, 10`): `v1` và `d12` đều `OOM` ở 8192 MiB; `c03` `TIMEOUT` (>120s); **`combined` (`C03+D12`) giải thành công ở `II=4` trong `14.248s` (`R=4`) và `14.323s` (`R=10`), peak `1106.7 / 1106.3 MiB`**.
   - `stringsearch1` A1 (`R=4, 10`): `v1` `OOM`; `d12` mất `64.95s` (`6856 MiB`); `c03` mất `1.17s` (`144 MiB`); **`combined` mất `0.91s` (`113.8 MiB`)**, nhanh hơn `d12` khoảng 71 lần và tốn RAM ít hơn khoảng 60 lần.
   - `sha11` (25 node, 33 cạnh): 10/10 lượt Screen-R1 (`A0` và `A1`) đều `OOM` ở 8192 MiB vì `cgra_c3_stage6.py` còn tạo mệnh đề lưu trữ dữ liệu bậc ba trong RAM.
3. **Diagnostic cục bộ cho S2 (`cgra_encoding_stage6.py`, `D14+D21` nhân tử hóa `occ[pe, cycle]` + `K01` streaming):**
   - Cắt peak bộ nhớ `tracemalloc` từ `11.12–97.29 MiB` xuống `0.30–1.17 MiB` và số mệnh đề trên `gsm1 (II=3)` xuống `49,654` (chứng minh UNSAT trong `1.37s`).

## 3. Hàng đợi V2 đang chạy tự động trên `cgra`

- **IP phiên hiện tại:** `35.253.150.155` (instance `cgra`, ID `3830561019432142323`, zone `us-central1-b`)
- **Release SHA-256:** `68f335d244e792ca2e88f51d92f87f8be24821ab6fa7ebe2b0b8f68387876d7d`
- **Cấu hình:** 270 lượt (`3` vòng lặp × `18` cấu hình × `{v1, c03_d12, s2_only, v2_all}` + vòng 1 ablation `{s1_only, v2_cegar, v2_cd19}`; `timeout=90s`, `validator-timeout=45s`, `ra-timeout=25s`, `cap=12`).
- **Cửa sổ chạy:** `2026-12-15T06:52:59Z` đến `2026-12-15T10:52:59Z` (17:52:59 ICT). Guest timer `stage6-production-v2-confirm-cutoff.timer` sẽ tự ngắt dịch vụ và poweroff VM đúng `10:52:59Z`.

## 4. Lệnh kiểm tra, thu hoạch và việc cần làm khi tiếp tục

1. **Kiểm tra trạng thái VM (và dừng ngay nếu đã xong trước cutoff):**
   ```zsh
   GCLOUD=/private/tmp/cgra-gcloud.oVI8MM9n/google-cloud-sdk/bin/gcloud
   "$GCLOUD" compute instances describe cgra --project=project-91efc1a9-daf9-4db1-89e --zone=us-central1-b --format='json(id,name,status,lastStopTimestamp)'
   ```
   Nếu `RUNNING`, kiểm tra tiến độ qua `ssh -o HostName=35.253.150.155 cgra "systemctl --user is-active stage6-production-v2-confirm.service"` và `checkpoint.json` trong `~/CGRA-Research/results/overnight/q-68f335d244e792ca2e88f51d92f87f8be24821ab6fa7ebe2b0b8f68387876d7d/`. Nếu VM đã tự tắt (`TERMINATED`) mà chưa thu hoạch, bật lại ngắn hạn để `scp` kết quả rồi `stop` và xác minh `TERMINATED`.
2. **Các bước kế tiếp sau khi thu hoạch V2:**
   - Tái kiểm định A-Wave 1/3/4 (`AW-H01, AW-H02, AW-M01, AW-L01`) để khóa toàn bộ 115 mã ở trạng thái `APPROVED`.
   - Chạy benchmark các cohort đặc thù (`R` routing, `H` hardware, `P_PARTIAL` physical, `I/J/M` formulations/objectives) ở quy mô phù hợp.
   - Tổng hợp dữ liệu chuẩn hóa, tính điểm xếp hạng theo §8.1, sinh đủ 115 báo cáo cá nhân, `MASTER_REPORT_VI.md/.docx/.pdf`, `EXPERIMENT_WORKBOOK.xlsx`, `SHA256SUMS` và kiểm định cuối (`>= 90/100`).
