# Kết quả audit Stage 4

## Final closure

Independent Re-review **APPROVED** và Research Supervisor chấp thuận implementation tại `004336d2bdc4ef18011577fa86837024e236ab54`. Research Report được chấm **92/100** tại checkpoint đã review. Final regression chạy `python -m pytest -q` với hai checkout upstream đã pin và trả 256 passed, exit 0. Closure cũng tái lập official starting II 3 → 1 bằng cách đổi thứ tự nạp node ở CE-004-B. [Approval](SUPERVISOR_APPROVAL.md) · [Closure](CLOSURE_REPORT.md) · [Log hồi quy](evidence/closure/final-regression.log).

Reviewer báo Chromium SIGTRAP khi chạy xuất PNG, đã xem 10 PNG committed và tái xuất 10 SVG khớp từng byte. Ghi chú môi trường renderer dưới đây mô tả lần chạy khác trên host macOS arm64.

## Checkpoint re-review

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Stage 1–3 baseline | 198 passed, 0 skipped, exit 0 | [Baseline](evidence/re_review/stage1-3-baseline.log) |
| Reviewed Stage 1–4 | 241 passed, 0 skipped, exit 0 | [Reviewed regression](evidence/re_review/reviewed-regression.log) |
| Sau correction | 256 passed, 0 skipped, exit 0 | [Full regression](evidence/re_review/full-regression.log) |
| Oracle campaigns cũ | 3.000 fixed-II, 1.450 minimum-II, 0 mismatch trên 1.450 inputs | [Test campaigns](../../tests/minimum_ii/test_minimum_ii.py) |
| Offset CNF cross-check | 480 fixed-II, 240 minimum-II, 0 mismatch. 240 inputs thuộc miền hai node đã kiểm tra, chạy lại độc lập với offset encoding được ép dùng | [Offset campaign](../../tests/minimum_ii/test_review_corrections.py) |
| Mutations | 21/21 detected, gồm 13 cũ và 8 mới, exit 0 | [Evidence](evidence/re_review/mutations.json) |
| Coverage cả hai module Stage 4 | Line 293/295 = 99,32%. Branch 122/124 = 98,39% | [Coverage JSON](evidence/re_review/coverage.json) |
| Coverage từng module | Solver 98,92% line, 97,06% branch. Domain 100% line và branch | [Coverage JSON](evidence/re_review/coverage.json) |
| Hình re-review | 10 offline/geometry checks, 10 SVG và 10 PNG. 10 SVG tương ứng link tương đối trong report | [Renderer log](evidence/re_review/figures.log) · [Link check](evidence/re_review/link-check.log) |

Tổng số phép so sánh gồm 3.480 fixed-II và 1.690 minimum-II. Offset campaign kiểm tra lại 240 input cũ bằng đường encoding khác. Số input duy nhất trong các campaigns vẫn là 1.450.

Đã tái lập exception trên reviewed commit `2eff2099f89ff820483553010ee02ff33a886c10` với fixtures dựng từ mô tả. Files gốc của reviewer chưa có. Hai solver end-to-end regressions trả minimum 1. Cả hai variants của CE-004 đã qua pinned parser và recurrence routine. [Phản hồi reviewer](INDEPENDENT_REVIEW_RESPONSE.md) · [Exceptions trước sửa](evidence/re_review/reviewed-exceptions.log).

Môi trường re-review giữ các dependency của Stage 4 lần đầu ở mục dưới. Chạy baseline Stage 1–3 và reviewed Stage 4 ở checkouts tương ứng bằng `python -m pytest -q` với hai biến upstream như bên dưới. Chạy lại các kết quả mới ở branch hiện tại.

```bash
python -m pytest -q -s --cov=src.cgra_min_ii_verified --cov=src.minimum_ii_domain \
  --cov-branch --cov-report=term-missing --cov-report=json:/tmp/stage4-review-coverage.json
python -m tests.minimum_ii.run_mutations
```

Chạy lại hai exception cũ bằng `PYTHONPATH=.` trong checkout đúng reviewed commit rồi truyền đường dẫn tuyệt đối tới [reproduce_reviewed_failures.py](evidence/re_review/reproduce_reviewed_failures.py). Script exit 0 khi thấy cả hai exception dự kiến.

Diagram Design commit `00d7c9184b119eb91205d659e19917bd97c5720e`, preset Blueprint và system fonts. Chạy `self_check.py --offline`, `verify_geometry.py`, `export_svg.py --system-fonts`, `export_png.py` scale 2 trên tất cả HTML. Playwright 1.66.0 và Chromium bundled render thành công trên macOS 14.8.1 arm64. SIGTRAP của reviewer không xuất hiện trong môi trường này. Các hình mới được xem ở độ rộng 960 px và đối chiếu với tables. Independent re-review sau đó chấm 92/100.

## Kết quả lần bàn giao đầu tiên

### Quality gates lịch sử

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
