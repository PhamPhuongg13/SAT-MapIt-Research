# Setup môi trường benchmark CGRA

Ngày 11/12/2026. Tất cả smoke test và regression chạy qua `ssh cgra` trong `~/CGRA-Research` trên cùng Google Cloud VM. VM chạy Ubuntu 22.04.5 LTS, Intel Xeon Platinum 8581C, 8 vCPU, 15 GiB RAM và filesystem 39 GiB còn 33 GiB. Dùng toolchain có sẵn, không dùng Docker, không build LLVM hoặc gem5 và không đổi tài nguyên VM.

**Stage 5A đang `PENDING_INDEPENDENT_REVIEW`.** Hồ sơ local trong `SAT-MapIt-Research/docs/05_paper_reproduction/` ghi 44 hàng tham chiếu, 44 cấu hình tái chạy đang `BLOCKED` và chưa có cấu hình đạt mức exact hoặc equivalent. Đợt setup này chỉ thực hiện smoke test và regression theo yêu cầu. Không chạy full benchmark chính thức.

## Kết quả kiểm thử

| Công cụ | Trạng thái | Bằng chứng trên VM |
| --- | --- | --- |
| SAT-MapIt-Lite | **PASS** | SHA `65f042e4f1e8cf488b366cbc58a5daeea9a308f4`. StringSearch1 4×4, 15 node, SAT tại II = 2, exit 0, wall time 3,31 s. `logs/lite-summary.log`. |
| SAT-MapIt Original HEAD | **PASS** với DFG native | SHA `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`. Fixture upstream `tests/res/string_search/dfg/1/{acc_nodes,acc_edges}` lấy nguyên byte từ nhánh refactoring tại `fb4cc690967fa32ee40142f5ee447fc6416c1df7`. 4×4, 10 registers, 14 instruction node, SAT tại II = 3, có kernel, exit 0, 5,63 s. `logs/original-summary.log`. |
| Original HEAD với DFG legacy | **FAIL** | Tái hiện 0 node và `ZeroDivisionError`, exit 1. Parser mới yêu cầu loại node như `instruction` ở cột thứ hai. File legacy dùng cột đó cho mnemonic. `logs/original-head-legacy-input.log`. |
| SAT-MapIt Original lịch sử | **PASS** | Worktree riêng tại `4c2b09452f6cfccd708449da9a2630a39fd32833`, pin ứng viên tháng 3/2023 trong Stage 5A. StringSearch1 từ upstream, 4×4 với 10 registers, 15 node, SAT, kernel và assembly tại II = 2, exit 0. `logs/original-legacy-final.log`. |
| SAT-MapIt-Research | **PASS** | SHA `120fe154d80eab7caf987bde697bdff957aae1ff`. **256 passed**, không skip, 18,80 s trên lần chạy qua runner, gồm integration với hai upstream pin. Demo sẵn có của Stage 4 báo `PROVEN_FEASIBLE 4`. `logs/research-final.log`, `logs/research-demo-summary.log`. |
| RAMP CCF v2.0 | **PASS** | SHA `866785044bd915e4c1d5dce3d601fbe3886bd4e8`. Fixture CCF `mappings/FalconCrimson/test/simple_loop/CGRAExec/L1/loop27_{node,edge}.txt`, chạy bằng binary **RAMP** 4×4, 4 registers. Debug báo II = 2, `kernel.sch` có 33 dòng, exit 0, 0,04 s. `logs/ramp-final.log` chỉ tới thư mục chứa witness. |
| RAMP CCF v1.00 | **PASS** | SHA `1dd8772d88d867b6051226ed273f4109da41099f`. Fixture CCF `work/benchmarks/MiBench/basicmath-CCF/basicmath13/CGRAExec/L1/loop32_{node,edge}.txt`, 4×4, 4 registers. Debug báo II = 7, `kernel.sch` có 113 dòng, exit 0, 0,09 s. `logs/ramp-v1-final.log` chỉ tới thư mục chứa witness. |
| PathSeeker | **BLOCKED** | Xác minh bài DATE 2022 của Balasubramanian và Shrivastava cùng mô tả pass trong CCF. Chưa tìm được source hoặc binary chính chủ có revision và entry point xác minh được qua hồ sơ Stage 5A, CCF công khai và tìm kiếm artifact. Cần artifact từ nhóm tác giả để setup và smoke test. |
| Benchmark DATE 2023 | **BLOCKED** | Chờ approval độc lập và bằng chứng liên kết từng input, revision, cấu hình, seed/retry và quy tắc tổng hợp với run công bố. Các II và wall time ở trên mô tả từng smoke test trên VM. |

Nguồn upstream cho RAMP và PathSeeker. [Poster RAMP chỉ tới CCF](https://mpslab-asu.github.io/publications/posters/Dave2018DAC.pdf) · [CCF v2.0](https://github.com/MPSLab-ASU/ccf/tree/866785044bd915e4c1d5dce3d601fbe3886bd4e8/mappings/RAMP) · [CCF v1.00](https://github.com/MPSLab-ASU/ccf/tree/1dd8772d88d867b6051226ed273f4109da41099f/RAMP) · [PathSeeker DATE 2022](https://mpslab-asu.github.io/publications/papers/Balasubramanian2022DATE.pdf).

## Đối chiếu và quyết định setup

- Ba SHA được yêu cầu khớp checkout trên VM. Research là merge Stage 4, parent thứ hai `e35462f9ba4d458ac224666489dc3434b60a2dec`. Không có diff trong `src/` giữa parent này và merge HEAD. Research checkout trên VM sạch sau khi test. Original và Lite đã có thay đổi bytecode `.pyc` từ trước và vẫn dùng các môi trường có sẵn. [Stage 4 PR](https://github.com/PhamPhuongg13/SAT-MapIt-Research/pull/4).
- Kiểm lịch sử parser cho thấy `e22beda177aebf82d91fd6a52d39d9a13889afdb` là mốc chuyển sang LLVM extractor mới. Snapshot ngay trước mốc này, `79fd3e51b51d4f870fd8c1d310ba8b774cdf903b`, cũng đạt II = 2 trên StringSearch1. `cmp` xác nhận cặp core nodes/edges ở hai snapshot legacy và Lite giống từng byte với bản smoke hiện có. Runner legacy đọc đủ bảy file upstream, gồm constants và live-in/live-out, qua API parser gốc. Byte match cho hai file core chưa xác lập tương đương ngữ nghĩa giữa tất cả mapper hay provenance của run DATE. `logs/original-provenance.log` lưu lịch sử và checksum.
- Smoke Original HEAD dùng DFG native có sẵn. Điều này tránh build custom LLVM chỉ để tạo lại input. Pipeline C → LLVM → DFG còn chờ khi cần tái tạo graph từ C. Gitlink LLVM hiện hành được ghi trong manifest và log provenance. Không chuyển đổi DFG và không tạo benchmark mới.
- Venv Original `references/SAT-MapIt/cgra-compiler` và venv Lite `references/SAT-MapIt-Lite/.venv` đều dùng Python 3.10.12 và `z3-solver==4.11.2.0`. Hai revision Original dùng cùng venv Original. Research có venv `environment/research`, cài từ `requirements-audit.txt` với `z3-solver==5.4.1.0`, `python-sat==1.9.dev27` và `pytest==9.2.0`. Cả ba venv qua `pip check`. Lượt Research đầu thiếu biến upstream có 7 fail và 7 skip. Hai biến `SAT_MAPIT_OFFICIAL_DIR` và `SAT_MAPIT_LITE_DIR` đã được đặt trong runner. Log lần đầu được giữ để đối chiếu.
- Hai binary RAMP được build riêng từ source upstream bằng GCC 11.4.0, `-std=c++11 -O3 -Wall`. v1.00 cần thêm `-include math.h` do thiếu khai báo hàm toán học với GCC hiện tại. Giữ nguyên source tác giả. Một số fixture thử ban đầu của cả hai bản vượt `MAX_NODE_INDEGREE`; log lỗi được giữ. Các lượt PASS dùng nguyên byte từ CCF. RAMP dùng seed theo đồng hồ của upstream, nên kết quả của mỗi lượt smoke là quan sát riêng.

## Chạy lại và kiểm tra bằng chứng

Từ thư mục `docs/cgra_environment_setup/` của checkout trên VM, chạy `scripts/run-smoke.sh <tên>` với `lite`, `original`, `original-legacy`, `research`, `research-demo`, `ramp` hoặc `ramp-v1`. Runner dùng dependencies đã setup trong `~/CGRA-Research`. Đặt `CGRA_WORKSPACE` nếu workspace ở đường dẫn khác. Fixture đi kèm hồ sơ và mỗi lượt có timeout 180 giây. Log mới nằm trong `logs/` của workspace VM. RAMP kiểm cả file kernel và II trong debug log.

`scripts/capture-environment.sh` in thông tin phần cứng, OS, pin, Git status, dependency versions, checksum và dynamic libraries. [Manifest đã thu](environment/ENVIRONMENT_MANIFEST.txt) ghi checksum của input và runner tại thời điểm setup. Runner trong branch này được điều chỉnh để có thể gọi ngay từ thư mục hồ sơ. [Checksum tài liệu Stage 5A](environment/STAGE5A_DOCUMENTS.sha256) nhận diện bảy tài liệu đã đối chiếu.

Log đã lưu giữ các lần chạy dùng làm bằng chứng, lỗi chẩn đoán chính và witness RAMP. Tiền tố thư mục home của VM được thay bằng `[VM_HOME]`. Các bản log trùng lặp và file debug trung gian không cần để kiểm tra kết quả được lược bỏ.
