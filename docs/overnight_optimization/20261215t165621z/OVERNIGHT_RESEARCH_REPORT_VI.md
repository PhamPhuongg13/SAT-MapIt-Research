# Báo cáo nghiên cứu Overnight · 20261215t165621z

## 01 · Tóm tắt điều hành

O6 đạt `VERIFIED_IMPROVEMENT` trên tập đo. Kết quả Linux nổi bật là **0,365 s so với 0,779 s** cho sha11 A0 và **1,727 s so với 16,502 s (9,55×)** cho scale_24 A1/R4. Chứng minh bảo toàn phép chiếu X và kiểm thử giúp tách kết luận đúng đắn của công thức khỏi cờ xác thực A1 đang có vấn đề trong JSON Linux. CORR-01 đã đóng với 0/270 trial V2 bị ảnh hưởng. O7/O11 và O10 đáng nghiên cứu tiếp, còn O8/O9 phù hợp chế độ tùy chọn. [Compact](dossiers/O4_O5_O6.md) · [Linux](raw/overnight_cgra_confirm.json) · [C01](dossiers/C01_AUXID_PROFILE.md)

## 02 · Phạm vi và cách đọc số liệu

O0 là V3 Eager cố định. C1 chọn placement, C2 áp dụng sức chứa slot tuần hoàn, C3 kiểm tra topology, thời gian và bảo toàn truyền khác PE. A0 bỏ giới hạn thanh ghi; A1 áp dụng ngân sách R và kiểm tra cấp phát (RA). II là khoảng khởi phát. Phần lớn cohort chính dùng 4×4 torus, Glucose3 và A1/R4. So sánh wall time chỉ dùng các hàng cùng phép đo; tracing, giới hạn, cách tính CNF và trạng thái solver được ghi cạnh từng kết quả. Hai mươi mục dưới đây bao phủ nội dung được yêu cầu cho §25.2; thứ tự mục được tổ chức theo bằng chứng bàn giao. [Chỉ mục bằng chứng](RAW_EVIDENCE_INDEX.csv)

## 03 · CORR-01 và nguyên nhân va chạm aux-ID

Sau symmetry hoặc AC, bảng placement giữ nguyên ID và có lỗ. Bộ đếm tuần tự C1 trong chẩn đoán dùng `len(vi)+1`, có thể cấp trùng ID primary còn sống. Tại med12_ii4, Tight + Symmetry và Tight + S1 tái sử dụng lần lượt 105 và 89 ID C1, rồi trả UNSAT sai. Dùng `max(vi, default=0)+1` khôi phục SAT ở cả hai hàng. large20_ii6 có 75 và 680 va chạm tương ứng, với cả hai hàng vẫn UNSAT sau sửa. Mỗi encoder nối tiếp còn phải tôn trọng cursor aux đã được C1/C2 dành trước. [C01](dossiers/C01_AUXID_PROFILE.md) · [Dữ liệu audit](tables/c01_auxid_and_profile.json)

## 04 · Phạm vi ảnh hưởng và bằng chứng đóng lỗi

C01 xác định các chẩn đoán §5.2, §5.5 và runner profile SHA11 cũ bị ảnh hưởng. Audit hợp nhất hai checkpoint V2 theo trial ID, đối chiếu hash manifest và mã nguồn ghim của adapter/mapper. Bảy biến thể production dùng ID dày mới hoặc cấp aux trên ID primary lớn nhất. Trong 270 trial cuối, 231 mapping được xác thực, 39 OOM và **0/270** tiếp xúc lỗi. Có 11 hàng §5.2 đưa ra quyết định và đồng thuận với đối chứng đánh số dày. Một lỗi độc lập ở C03 truyền khoảng nửa mở vào API nhận từng thời điểm; mở rộng khoảng khôi phục SAT ở ca trung bình, còn ca lớn chạm giới hạn 500.000 clause. [C01](dossiers/C01_AUXID_PROFILE.md) · [Review Wave 1](dossiers/C11_WAVE1_REVIEW.md)

## 05 · Profiling theo pha của O0

| Tải | II | Wall s | C3 topology/time s | Preservation s | Nạp CNF s | SAT solve s |
|---|---:|---:|---:|---:|---:|---:|
| sha11 | 8 | 1,571 | 0,102 | 0,332 | 0,388 | 0,011 |
| long_pres_16 | 6 | 0,150 | 0,011 | 0,030 | 0,034 | 0,004 |
| scale_24 | 9 | 20,293 | 0,660 | 2,090 | 2,312 | 11,530 |

Mỗi hàng là một lượt macOS có instrumentation. Generator C3 được đo riêng với solver load. Chi phí còn lại gồm bounds, chuẩn bị domain, overhead timer, giải mã và teardown. sha11 dành nhiều thời gian cho preservation và nạp CNF trong các pha được tách ở bảng. Với scale_24, solve chiếm 11,530 s, khoảng 57% wall; do đó mức giảm clause riêng lẻ không dự báo được mức tăng tốc. [Profile C01](tables/c01_auxid_and_profile.json)

## 06 · O4 · Kênh PE và giờ

Với X hợp lệ, đặt kênh PE/giờ bằng OR của nhóm X có cùng thuộc tính. Mã hóa hai chiều buộc kênh trùng placement đã chọn. Với cạnh `(u,v,d)`, bắt buộc PE đích cùng PE hoặc láng giềng đi ra và `t_v∈[t_u+1−d·II,t_u+II−d·II]`. C1 bảo đảm hai kênh lấy từ cùng X đích, nên hai kiểm tra độc lập đủ để tái tạo điều kiện trên cặp placement. Giữ guard bảo toàn theo cặp của O0, vì vậy mọi placement O0 mở rộng được và mọi mô hình O4 chiếu về placement O0. [Chứng minh compact](COMPACT_FORMULATION_PROOF_VI.md)

## 07 · O5 · Thứ tự thời gian

Đặt `T[u,k]=[t_u≥k]`. X đặt giá trị hai ngưỡng biên và các mệnh đề đơn điệu buộc phần còn lại. Trên miền thưa, truy vấn dùng giờ khả dụng tiếp theo hoặc hằng ở ngoài miền. Với mọi giờ khả dụng `k` của đầu liên quan, thêm `T[u,k]⇒T[v,k+1−d·II]` và `T[v,k]⇒T[u,k+d·II−II]`. Tại hai giờ được chọn, các hệ quả chính là `1≤Δ≤II` với `Δ=t_v−t_u+d·II`. Các ngưỡng thấp hơn suy ra nhờ đơn điệu. O5 giữ preservation theo cặp. [Chứng minh compact](COMPACT_FORMULATION_PROOF_VI.md)

## 08 · O6 · Bảo toàn bằng ngưỡng

Với X nguồn trên `(p,c)`, áp dụng ở từng bước `1≤s<II` guard `¬X_src ∨ PE[v,p] ∨ ¬T[v,t_u+s+1−d·II] ∨ ¬OCC[p,(c+s) mod II]`. Với đích khác PE, ngưỡng đúng đúng khi `s<Δ`, nên guard bác chính xác writer ở slot trung gian nghiêm ngặt, kể cả qua vòng modulo. Bỏ slot rỗng, dùng X trực tiếp cho slot một writer, và dùng `writer⇒OCC` cho slot nhiều writer. Mọi writer thật buộc OCC. Chiều mở rộng chọn OCC bằng OR các writer, đủ cho guard chỉ dùng OCC âm. [Chứng minh compact](COMPACT_FORMULATION_PROOF_VI.md)

## 09 · Mã giả, ví dụ và hệ quả về II tối thiểu

```text
Phát C1/C2 và đặt cursor sau cả primary lẫn aux đã cấp.
Tạo kênh PE, rồi tạo kênh giờ (O4) hoặc ngưỡng (O5/O6).
Với mỗi cạnh có hướng, phát support PE và ràng buộc thời gian.
O4/O5 phát preservation theo cặp.
O6 duyệt X nguồn và bước 1..II−1, phát guard cho slot có writer.
```

Ví dụ II=4, `t_u=3` ở A, `t_v=2` ở B là láng giềng đi ra, `d=1`. Độ trễ là 3; O4/O5 cho cửa sổ giờ đích [0,3]. O6 cấm writer tại cycle 0 và 1 trên A. Cycle 2 ứng với `s=3`, khi đó ngưỡng sai. Tập X bằng nhau tại mỗi II, và cùng điều kiện RA trên mỗi X bảo toàn II tối thiểu. Mô hình SAT có thể xuất hiện theo thứ tự khác dưới cùng ngân sách. Dossier ghi 115 kiểm thử, gồm II 1–4, ID thưa, cạnh tự thân/song song, topology có hướng và đối chiếu với bộ kiểm tra thời gian tuyệt đối. [Chứng minh compact](COMPACT_FORMULATION_PROOF_VI.md) · [Dossier O4–O6](dossiers/O4_O5_O6.md)

## 10 · Kết quả đo compact

| Tải | O0 s | O4 s | O5 s | O6 s | Clause O0 → O6 |
|---|---:|---:|---:|---:|---:|
| sha11 | 10,329 | 15,878 | 18,398 | 3,915 | 719 247 → 120 165 |
| long_pres_16 | 0,947 | 1,984 | 2,161 | 0,577 | 72 988 → 21 308 |
| scale_24 | giới hạn 60 s | giới hạn 60 s | giới hạn 60 s | 11,444 | tại II 7, 787 458 → 119 468 |

O6 tìm II 8, 6 và 9 tương ứng. Các bộ đếm ở hai hàng đầu cộng dồn CNF ban đầu qua các II được encode; ở hàng cuối chỉ so checkpoint II 7 vì O0 bị dừng. Tracing Python và việc chạy trùng một phần với pytest khiến thời gian lượt này mang tính mô tả. [Bảng compact](tables/o456_compact_bench.json) · [Phương pháp đo](dossiers/O4_O5_O6.md)

## 11 · O7 và O11 · Occupancy dùng chung và placement phân rã

O7 dùng bộ đếm Sinz của C2 cho slot nhiều writer mà O6 cần guard. Prefix cuối và writer cuối đều suy ra OCC, nên có thể bỏ C2 lặp tại slot đó. Khi OCC được dùng dương, cần thêm `OCC⇒OR(writers)` để cấm occupancy ảo. O11 tách thành selector slot `S[u,p,c]` và quotient `Q[u,q]`, với `q=−i−1`. Mỗi X buộc cả hai selector, at-most-one trên từng nhóm loại X cạnh tranh và mệnh đề chọn X hợp lệ loại các lỗ trong tích hai miền. C2 dùng S để gộp các placement khác thời gian mở cuộn.

Tại scale_24, O6/O7/O11 dùng lần lượt 641 232/609 435/575 937 clause và mất 12,897/13,748/13,134 s. O11 giảm aux từ 69 792 xuống 37 286 so với O6. Cả hai giữ II tối thiểu trên ba tải. Có 33 kiểm thử mục tiêu đạt; 13 lỗi suite rộng tái hiện trên parent. [Dossier O7/O11](dossiers/O7_O11.md) · [Bảng O7/O11](tables/o7_o11_bench.json)

## 12 · O8 · Lọc miền Hall

Tạo đồ thị hai phía thao tác–slot sau propagation. Nếu Hopcroft–Karp không phủ hết thao tác, có thể loại II. Nếu phủ được, giữ mọi cạnh thuộc ít nhất một matching phủ. Xét matching gốc, cạnh ngoài matching được hỗ trợ nếu slot trống, owner đi đến được slot trống hoặc owner quay đến được thao tác yêu cầu để đóng chu trình luân phiên. Đổi cạnh trên đường hoặc chu trình tạo matching chứng kiến; hiệu đối xứng của hai matching giải thích chiều ngược lại. Mọi literal ở một cặp thao tác–slot được hỗ trợ đều được giữ. C2 bảo đảm mỗi mapping hợp lệ có matching tương ứng.

Ca Hall tight loại 4 literal placement và giảm 60 xuống 30 clause so với O6. Ba tải chính loại 0 placement và tốn thêm thời gian pha Hall. Bộ kiểm thử bao gồm 4.096 đồ thị hai phía nhỏ và 31 ca kiểm thử tổng cộng. [Dossier O8](dossiers/O8.md) · [Bảng Hall](tables/o8_hall_bench.json)

## 13 · O9 · Progressive Hybrid CEGAR

Khởi tạo mỗi II bằng C1/C2 và kênh topology/time của O6, hoãn preservation. Nhóm theo cạnh gồm distance và X nguồn. Vi phạm đầu tiên thêm cut chính xác nguồn–đích–writer; hit thứ hai promote nhóm bằng factorized hoặc threshold. Mỗi cut được preservation suy ra và loại mô hình vi phạm, do đó UNSAT của bài toán đã tăng cường đủ để loại II. SAT cần qua kiểm tra preservation trước RA. Hết ngân sách refinement hoặc kết quả không quyết định giữ nguyên II chưa giải quyết.

Trên macOS, sha11 factorized mất 0,256 s so với O6 0,287 s. scale_24 mất 11,526 s với factorized và 8,907 s với threshold so với 1,409 s của O6. Threshold phát 61 331 clause promotion, factorized phát 475 083, tính cả clause occupancy phát trong promotion. Có 21 kiểm thử mục tiêu đạt. [Dossier O9](dossiers/O9.md) · [Bảng CEGAR](tables/o9_cegar_bench.json)

## 14 · O10 · Cut RA có chứng chỉ

RA-0 chặn cả mapping, RA-1 dùng clause G05 trên PE thất bại, RA-2 xóa producer khỏi đồ thị nhiễu chỉ khi exact coloring chứng minh đồ thị còn lại vẫn không R-colorable. Một lần xóa bị bác vì đồ thị còn lại tô được R màu vẫn bị bác sau các lần xóa khác, do đồ thị con giữ được phép tô. Tập cuối tối tiểu theo bao hàm. Cut giữ placement producer, consumer cùng PE đạt lifetime dài nhất và writer ở giữa. Các literal cố định bảo đảm clobber và lifetime tồn tại; khi lifetime tăng, periodic overlap được duy trì. Nếu allocator hoặc probe không quyết định, không phát cut. Với R=0, prepass tùy chọn cấm trực tiếp các bộ ép cần thanh ghi trong mô hình read-before-write.

Trên bốn ca nhỏ, RA-2 rút ngắn cut trung bình ở cả bốn ca và giữ II tối thiểu. Cyclic pressure có 8 lượt RA so với 6 của RA-1. Prepass R=0 thêm 971 clause và giảm 22 lượt RA xuống 1 so với RA-2 không prepass. Test liệt kê các mapping bị loại, kiểm tra chứng chỉ trên PE ban đầu và phủ chu trình lẻ khi R=2. [Dossier O10](dossiers/O10.md) · [Bảng RA](tables/o10_ra_bench.json)

## 15 · Kết quả âm O1/O2/O3

O1 dùng bitset và witness watch; O2 thêm cache hữu hạn chia sẻ cửa sổ tương thích với C3. Domain sau propagation khớp O0, nhưng cả hai tăng thời gian và đỉnh cấp phát Python ở pha tiền xử lý trên ba tải. O3 chia sẻ support theo tập, đoạn liên tục hoặc cây đoạn. Định nghĩa OR hai chiều bảo toàn phép chiếu, song cả ba tăng clause, aux và đỉnh Python trên hai tải. O3-A nhanh hơn trong một lượt sha11 có tracing, trong khi O0 dẫn trên long_pres_16. [Kết quả âm](NEGATIVE_RESULTS_VI.md)

## 16 · O4/O5 bị lấn át và phạm vi O12/O13

O4/O5 giảm literal trên sha11 và long_pres_16 so với O0 nhưng thêm clause và chậm hơn trong lượt compact. Cả hai chạm 60 s ở scale_24, trong khi O6 hoàn thành. Giữ các kỹ thuật kênh và thứ tự trong O6. O12 native encoding/solver và O13 temporal-assisted Joint SAT được hoãn theo ngân sách. [Bảng compact](tables/o456_compact_bench.json) · [Sổ ứng viên](CANDIDATE_REGISTRY.csv)

## 17 · Xác nhận Linux cgra

| Tải | Mô hình | II | O0 s | O6 s | O9 threshold s | O0/O6 |
|---|---|---:|---:|---:|---:|---:|
| sha11 | A0 | 8 | 0,778698 | 0,365400 | 0,655796 | 2,13× |
| sha11 | A1/R4 | 8 | 0,771333 | 0,365674 | 0,656237 | 2,11× |
| sha11 | A1/R10 | 8 | 0,762751 | 0,363273 | 0,658058 | 2,10× |
| long_pres_16 | A1/R4 | 6 | 0,086092 | 0,036428 | 0,026193 | 2,36× |
| scale_24 | A1/R4 | 9 | 16,502337 | 1,727066 | 9,305547 | **9,55×** |

Tất cả 15 hàng ghi `PROVEN_FEASIBLE` và cùng II trong từng cấu hình. Tỷ số từ số liệu gốc khoảng 9,5551×, ghi 9,55× theo quy ước cắt ở hai chữ số thập phân. Mỗi cấu hình có một quan sát cho mỗi biến thể. `rss_mib_cum` là đỉnh lũy kế; trường clause/literal đều `null`. [JSON Linux](raw/overnight_cgra_confirm.json)

## 18 · Cờ xác thực Linux và trạng thái VM

Trường thô được gọi là `validator_ok` (brief gọi `valid_ok`). Cả 3 hàng A0 ghi `true`; cả 12 hàng A1 ghi `false`. Runner ban đầu kiểm tra `ra_result`. Trường đúng là `register_allocation`, với `status == "PROVEN_FEASIBLE"` và `proven_feasible is True`. JSON kết quả không chứa hai trường đó, nên riêng JSON chỉ xác nhận mẫu cờ và trạng thái solver. Cần chạy lại xác thực độc lập hoặc đối chiếu kết quả validator bằng trường đúng trước khi dùng các hàng Linux A1 làm bằng chứng xác thực chứng kiến RA. Dossier compact và các kiểm thử cục bộ là bằng chứng riêng. Hồ sơ chiến dịch ghi cgra `TERMINATED`; xác nhận trực tiếp từ cloud và thời điểm tắt máy chưa có trong tập bằng chứng được phép. [JSON Linux](raw/overnight_cgra_confirm.json) · [Báo cáo VM](VM_SHUTDOWN_REPORT.md)

## 19 · Biên Pareto quan sát được

Xét wall time và số clause trong cùng lượt O7/O11, cùng tải và cùng II tối thiểu. sha11 có O6 nhanh nhất, O11 ít clause nhất và O7 nằm giữa hai điểm đó. scale_24 giữ O6 và O11 trên biên; O11 nhanh hơn O7 và nhỏ hơn về clause. long_pres_16 có O11 dẫn cả hai mục tiêu trong lượt có tracing. Theo wall time Linux, O6 dẫn sha11 và scale_24, còn O9 threshold dẫn long_pres_16. Hall tight và áp lực RA cần các cohort riêng, vì số clause, số cut, thời gian coloring và tỷ lệ lọc phản ánh các chi phí khác nhau. [So sánh ứng viên](CANDIDATE_COMPARISON_VI.md)

## 20 · Quyết định cho buổi sáng

1. Xác thực lại các chứng kiến Linux A1 bằng `register_allocation` và validator độc lập. Lặp các lượt Linux theo tiến trình riêng để có phân bố wall time, RSS theo biến thể và thống kê CNF.
2. Đưa O6 vào vòng review chính cùng O11, với O0 làm đối chứng. Dùng O7 khi đánh giá riêng giá trị của việc tái sử dụng bộ đếm, đo thêm ảnh hưởng của thứ tự mô hình.
3. Giữ O8 cho tải có miền Hall tight và O9 cho tải phù hợp refinement. Với O10, mở rộng cohort RA, ghi riêng chi phí probe, số lượt allocation và độ dài cut.
4. Chốt chính sách mặc định sau khi đối chiếu correctness, runtime, bộ nhớ và timeout trên tập đo rộng hơn. Giữ trạng thái O12/O13 là deferred cho đến khi có ngân sách và dữ liệu.

[Checkpoint](CHECKPOINT.md) · [Chỉ mục bằng chứng](RAW_EVIDENCE_INDEX.csv)
