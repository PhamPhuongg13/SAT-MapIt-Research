# Kết quả audit Stage 4

## Kết quả theo quality gate

| Hạng mục | Kết quả đã chạy | Bằng chứng |
|---|---|---|
| Baseline Stage 1–3 tại checkpoint | 198 passed, 0 skipped, exit 0 | [Baseline](evidence/baseline.log) |
| Hồi quy Stage 1–4 | 241 passed, 0 skipped, exit 0 | [Full regression](evidence/full-regression.log) |
| Oracle exhaustive | 1.350 input khác nhau, 2.700 so sánh fixed II, 1.350 so sánh minimum, 0 mismatch | [Test campaign](../../tests/minimum_ii/test_minimum_ii.py) |
| Oracle fuzz | Seed 4021, 100 input khác nhau, 300 so sánh fixed II, 100 so sánh minimum, 0 mismatch | [Test campaign](../../tests/minimum_ii/test_minimum_ii.py) |
| Mutations | 13/13 killed, exit 0. Mỗi targeted test pass với baseline và kiểm tra file/variant import trước khi chạy mutant | [Mutation evidence](evidence/mutations.json) |
| Coverage module Stage 4 | Line 148/150 = 98,67%. Branch 56/58 = 96,55%. Combined 98,08% | [Coverage JSON](evidence/coverage.json) |
| Hình | 7 offline self-check, 7 geometry check, 7 SVG, 7 PNG, 7 hình đã xem trực quan | [Diagram log](evidence/figures.log) |
| Bảo toàn source cũ | Diff Stage 4 chỉ thêm một source module. Stage 1–3 không có source/test thay đổi trong branch | [Provenance](audit/SOURCES.md) |

Hai campaign oracle dùng domains rời nhau vì một campaign có hai node và campaign còn lại có ba node. Tổng là **1.450 input**, **3.000 so sánh fixed II** và **1.450 so sánh minimum**. Các phép so sánh nằm trong hai pytest test functions và không cộng thêm vào tổng pytest. Oracle dùng validator Stage 2, absolute-time permutation và brute-force RA simulator độc lập. Chứng minh horizon là phần dùng chung. Các SAT witnesses từ solver được kiểm tra lại bằng simulator trên absolute time.

Lần chạy coverage không chạy nhánh `__main__` qua pytest. Ví dụ CLI chạy riêng và trả `PROVEN_FEASIBLE 4`. Một nhánh loop không cap chưa xuất hiện trong coverage, dù có thử cap bằng, thấp hơn và cao hơn mII. Các gate line và branch đều đạt mục tiêu 95%.

## Phát hiện và giới hạn bằng chứng

| Finding | Trạng thái và ý nghĩa |
|---|---|
| MII-CE-001 | CONFIRMED. Exact RA bác A và nhận B tại II tối thiểu 4. Thứ tự A→B là controlled SAT test. |
| MII-CE-002 | CONFIRMED cho restricted KMS của ví dụ Stage 2. Phần mở rộng kiểm tra nghiệm ở II=2 với R=0. |
| MII-CE-003 | CONFIRMED ở allocator-level. Heuristic max-degree bác mapping tô được hai màu. Exact solver trả II=5 trong `M_abstract`. |
| MII-CE-004 | CONFIRMED ở pinned starting-II routine. Pinned start 3 và exact minimum 2 được chạy trên cùng DFG dạng unit latency. |
| UNKNOWN trong pinned source | CONFIRMED từ control flow của nhánh else. Chưa quan sát benchmark official tự nhiên trả UNKNOWN. |
| Floating-point lower bound | CONFIRMED với synthetic integer scalar $2^{53}+1$. Stage 1 helper cũ giữ nguyên. Không có benchmark materialized với từng ấy nodes. |
| Natural pinned CLI chạy MII-CE-001 | Chưa tái hiện. Không có kết luận về mapping được chọn tự nhiên. |
| RA TIMEOUT, auxiliary projection, skipping, bounded cap và reverse fold | Regression và mutation targets của Stage 4. Fault injection tái lập hậu quả, chưa quan sát các lỗi này trong implementation Stage 4. |

[Audit source và line refs](audit/SOURCES.md) · [Fixtures và lệnh tái lập](counterexamples/) · [Chứng minh](VERIFIED_MINIMUM_II.md).

## Môi trường và cách tái lập

Baseline: `cc016549128d23517f533ad74268f087105d1b3b`. Kết quả trên macOS 14.8.1 arm64, Python 3.13.18, python-sat 1.9.dev27, pytest 9.2.0, pytest-cov 7.1.0, coverage 7.18.0, z3-solver 5.5.0.0, hypothesis 6.170.43. Coverage và mutation chạy trực tiếp trên worktree Stage 4. Để đối chiếu source đã đo trước khi đóng gói commit, Git blob identifiers của module, test, oracle và mutation runner lần lượt là `06b59bce8a6eec0fe1a8856d8aae816da4b782f9`, `d24da0c9461210c932bc1320347397d30269a837`, `172994566b00971a3c082e72c812f715ae190e07`, `e02918d7aed2daea5831596e0f2a80c8ce396666`.

```bash
python -m pip install python-sat==1.9.dev27 pytest==9.2.0 pytest-cov==7.1.0 \
  coverage==7.18.0 z3-solver==5.5.0.0 hypothesis==6.170.43
git clone https://github.com/CristianTirelli/SAT-MapIt.git /tmp/stage4-official
git -C /tmp/stage4-official checkout --detach 82c30993b087fb1b836f7e5d485bcc6db04b6fe7
git clone https://github.com/CristianTirelli/SAT-MapIt-Lite.git /tmp/stage4-lite
git -C /tmp/stage4-lite checkout --detach 65f042e4f1e8cf488b366cbc58a5daeea9a308f4
export SAT_MAPIT_OFFICIAL_DIR=/tmp/stage4-official
export SAT_MAPIT_LITE_DIR=/tmp/stage4-lite
python -m pytest -q -s --cov=src.cgra_min_ii_verified --cov-branch \
  --cov-report=term-missing --cov-report=json:/tmp/stage4-coverage.json
python -m tests.minimum_ii.run_mutations
python -m src.cgra_min_ii_verified
```

Baseline dùng cùng upstream checkouts và `python -m pytest -q` trong clean checkout tại checkpoint. Lần setup đầu thiếu cả hai biến upstream có 7 fail do Stage 3 yêu cầu pinned source, 187 pass và 4 skip. Bổ sung official checkout cho 197 pass và 1 skip. Bổ sung Lite đúng pin cho 198 pass và không còn skip. Các số quality gate dùng cấu hình đầy đủ.

## Hình và kiểm tra báo cáo

Diagram Design commit `00d7c9184b119eb91205d659e19917bd97c5720e` được đọc từ clone và dùng Blueprint preset với system fonts. Các Hình 1–7 dùng khổ doc-inline 960 px, chiều cao theo nội dung, với architecture, reading steps, paired algorithm traces, schedule/interval panels và model trace. HTML offline là nguồn. SVG nhúng trực tiếp trong báo cáo. PNG render ở 2× bằng Playwright Chromium. Mỗi source đã chạy `self_check.py --offline`, `verify_geometry.py`, `export_svg.py --system-fonts` và `export_png.py`. Đã kiểm tra trực quan tại độ rộng thiết kế 960 px, gồm vùng overlap, label và hướng mũi tên, và xuất lại Hình 1 sau khi chỉnh khoảng giữa mũi tên và node.

Soát nội bộ theo rubric đã tập trung vào tương ứng giữa proof và implementation (30), khả năng chạy lại ví dụ (25), độ rõ của hình (20), lộ trình đọc (15) và traceability (10). Mỗi mục có artifact để đối chiếu. Điểm độc lập trên thang 100 vẫn thuộc review của Supervisor. Các SVG đã được kiểm tra offline và các đường dẫn relative được xác nhận tồn tại.

## Điều kiện cần review

Các điểm dành cho Supervisor gồm việc đối chiếu field proof của Stage 3 với hai nhánh block/return, kiểm tra lập luận bảo toàn interference giữa những weak components khác nhau, và xem MII-CE-004 trong giới hạn của `M_abstract`. Đánh giá khả năng đọc report và figures theo rubric là phần independent review. Một kết quả bounded không cấp chứng nhận global UNSAT. Không có deadline toàn pipeline hay tuyên bố runtime scalability.
