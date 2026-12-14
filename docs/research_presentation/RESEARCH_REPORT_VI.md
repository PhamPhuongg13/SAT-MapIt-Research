# Báo cáo Nghiên cứu Khoa học: Đánh giá Có kiểm soát Thuật toán Ánh xạ Vòng lặp SAT-MapIt trên Kiến trúc CGRA

**Phiên bản dành cho giảng viên, nhà nghiên cứu và người đánh giá học thuật**  
**Nguồn số liệu thực nghiệm bất biến:** Đợt chạy có kiểm soát ngày 14/12/2026 trên hạ tầng GCP VM `cgra` (khóa mã tại nhánh công bố thực nghiệm). Toàn bộ mã nguồn thuật toán cốt lõi được giữ nguyên để bảo đảm tính khách quan tuyệt đối.

---

## Tóm tắt Điều hành (Executive Summary)

Công trình này thực hiện một cuộc đánh giá thực nghiệm **có kiểm soát và tái lập được** nhằm so sánh thuật toán ánh xạ vòng lặp dựa trên SAT của nhóm nghiên cứu (**Research Stage 4**) với các phiên bản chính chủ của nhóm tác giả bài báo SAT-MapIt gốc (**SAT-MapIt Original** và **SAT-MapIt-Lite**). Mục tiêu thực nghiệm không phải tái dựng lại nguyên bản phần cứng cũ của hội nghị DATE 2023 (do 44 cấu hình đầu vào lịch sử chưa đủ hồ sơ xác minh nguồn trích xuất), mà đặt các thuật toán lên **cùng một máy chủ Google Cloud (`cgra`)**, sử dụng **cùng bộ đồ thị chuẩn công khai chính chủ**, dưới **cùng kiến trúc phần cứng giả lập lưới 4×4 Torus** và **cùng hệ thống kiểm chứng nghiệm độc lập**.

Tổng cộng chúng tôi đã thực hiện **145 lượt chạy đo thực tế** (trong tổng sổ cái 215 dòng trạng thái gồm cả 70 lượt chưa chạy do dừng sớm khi hết ngân sách thời gian hoặc gặp lỗi tràn bộ nhớ), thu được **139 nghiệm hợp lệ đã được kiểm chứng độc lập** và **6 trường hợp tràn bộ nhớ RAM 8 GiB (OOM)** được ghi nhận trung thực. Kết quả rút ra ba thông điệp khoa học chính:

1. **Về chất lượng nghiệm (`II` — Khoảng khởi tạo) dưới lăng kính kiểm toán khoa học độc lập:** Trong tổng số **18 nhóm cấu hình sản xuất**, ở bài toán **Pre-RA (không thanh ghi)** so với `SAT-MapIt-Lite`, Research Stage 4 **hòa `II` trên 5/5 bài giải được** (`bit-count1` `II=3`, `reverse-bits1` `II=3`, `stringsearch1` `II=2`, `sha-transform1` `II=3`, `gsm1` `II=4`) và gặp OOM ở `sha11`. Ở bài toán **Full-RA (`R=4` và `R=10`)**, Research hòa `II=3` ở 4 cấu hình (`reverse-bits1`, `sha-transform1`), gặp OOM ở 4 cấu hình (`stringsearch1`, `sha11`), `NOT_RUN` ở 2 cấu hình (`gsm1`), và ghi nhận **`II = 3` so với `II = 4` của `SAT-MapIt Original` trên 2 cấu hình `bit-count1` (`R=4, 10`)**. Tuy nhiên, qua kiểm toán đối chứng độc lập trực tiếp trên mã nguồn và nhật ký thực thi VM `cgra`, kết quả trên `bit-count1` được xếp loại là **quan sát khác hợp đồng mô hình (chưa chứng minh cải thiện cùng mô hình vật lý)**: (a) `Original` bắt buộc đặt lệnh rẽ nhánh `beq` ở chu kỳ cuối `II - 1` (`mapper.py:289`) nên đã loại `II = 3` ngay tại bước dựng cạnh `4→5` *trước khi gọi bộ giải Z3* (`z3_calls = 0`), không phải do thất bại cấp phát thanh ghi; (b) Research đạt `II = 3` ngay ở ứng viên đầu tiên (`mappings_tested = 1, mappings_blocked = 0`) dưới mô hình trừu tượng `M_abstract` và đặt lệnh `beq` ở `cycle = 1 ≠ 2` mà không kiểm tra ràng buộc ISA vật lý hay hợp ngữ cuối. (Tổng hợp đầy đủ 18 nhóm sản xuất: **2 quan sát khác hợp đồng có `II` nhỏ hơn (tạm giữ kết luận tương đương) · 9 hòa `II` · 5 Research OOM · 2 Research Chưa chạy**).
2. **Về giới hạn mở rộng, bộ nhớ và chẩn đoán đã đo (`H-02`, `M-01`, `M-02`, `M-03`):** Phương pháp SAT thuần (CNF) chạm trần **8 GiB RAM (OOM)** ở **5 cấu hình sản xuất** (`stringsearch1 R=4, 10` và `sha11 Pre-RA, R=4, 10`, cộng thêm **1 ca Pilot Stage 2 cũ** thành 6 ca OOM), và mất trung vị **896,54 giây (~14,9 phút)** cho `gsm1` Pre-RA (6,02 triệu mệnh đề). Đợt kiểm tra bổ sung đã: (a) **đo trực tiếp phân tách pha trên `cgra`** khẳng định `reverse-bits1` Full-RA dựng `6,91 triệu` mệnh đề nhánh legacy trong `11,38s` (chỉ `0,59s` giải SAT) và `stringsearch1 R=4` thực sự đi vào nhánh `legacy_build_fixed_ii_problem` (`horizon = 58`, tích `13.920 ≤ 20.000`); (b) **bác bỏ nghi ngờ rò rỉ trạng thái solver ở Original** (`mapper.py` L356/L445 đã gọi `reset()`, `0/12` cặp sai khác khi tái lập); (c) khắc phục lỗ hổng đường dẫn CSV (`145/145` bằng `manifest_url`) và lỗ hổng trình kiểm chứng chứng chỉ cũ bằng `strict_ra_validator.py` (tách rạch ròi 3 phạm vi cho toàn bộ **139/139** nghiệm và chặn **24/24** mẫu thử đối kháng).
3. **Về tính minh bạch thời gian chạy (`speedup`):** Dù đo đạc cùng máy chủ và cố định 1 lõi CPU, chúng tôi giữ nguyên cờ **không cho phép tính tỷ lệ tăng tốc thời gian (`runtime_comparable = false`)**, bởi thuật toán tác giả dùng bộ giải SMT `Z3` tìm một nghiệm nhanh rồi dừng (không thử quay lui khi cấp phát thanh ghi thất bại), còn phương pháp của chúng ta dùng bộ giải `PySAT (Glucose3)` vừa tìm nghiệm vừa chứng minh tính nhỏ nhất của `II` bằng cách chặn nghiệm lặp lại (`blocking clauses`).

---

## Chương 1. Tổng quan nghiên cứu

### 1.1. Đang nghiên cứu điều gì và tại sao cần làm?

Trong các hệ thống nhúng, xử lý tín hiệu số, mã hóa và tăng tốc phần cứng tiêu thụ ít năng lượng, phần lớn thời gian thực thi của chương trình tập trung ở các **vòng lặp tính toán lặp đi lặp lại**. Bộ xử lý đa năng (CPU) truyền thống phải giải mã từng lệnh, quản lý bộ nhớ đệm phức tạp nên lãng phí nhiều năng lượng cho phần điều khiển thay vì tính toán thuần túy.

**CGRA (Coarse-Grained Reconfigurable Array — Mảng tái cấu hình hạt thô)** ra đời như một kiến trúc trung gian giữa vi xử lý đa năng và mạch chuyên dụng (ASIC). Hãy hình dung CGRA giống như một **bảng cờ hình lưới gồm nhiều lõi tính toán nhỏ gọi là Phần tử xử lý (PE — Processing Element)** đặt cạnh nhau (trong nghiên cứu này là lưới **4×4**, tức **16 PE** đánh số từ PE0 đến PE15, nối theo dạng **Torus** — tức các phần tử ở mép trái nối vòng sang mép phải, mép trên nối vòng xuống mép dưới). Mỗi PE chứa một đơn vị số học/logic (ALU) và một nhóm nhỏ **thanh ghi cục bộ (Local Registers, số lượng `R ∈ {4, 10}`)** để tạm giữ dữ liệu giữa các nhịp đồng hồ.

Để chạy một vòng lặp phần mềm trên CGRA, trình biên dịch phải giải bài toán **Ánh xạ (CGRA Mapping)**: quyết định **mỗi phép toán** trong thân vòng lặp sẽ chạy ở **PE nào** (vị trí không gian), tại **chu kỳ đồng hồ nào** (thời điểm thực thi), dữ liệu trung gian đi qua kết nối nào và được cất vào **thanh ghi nào**. Nếu xếp lịch khéo léo bằng kỹ thuật **Lập lịch tuần hoàn (Modulo Scheduling)**, vòng lặp kế tiếp (`k + 1`) có thể được khởi chạy gối đầu trước khi vòng lặp trước đó (`k`) kết thúc hoàn toàn, biến toàn bộ mảng CGRA thành một dây chuyền lắp ráp song song cực kỳ hiệu quả.

```
Ví dụ trực quan về Khoảng khởi tạo II (Initiation Interval):
- Nếu một thân vòng lặp cần 6 chu kỳ để chạy từ đầu đến cuối, nhưng cứ mỗi 3 chu kỳ
  ta lại có thể đưa dữ liệu mới vào đầu dây chuyền mà không đụng độ PE hay thanh ghi,
  thì ta nói II = 3 chu kỳ.
```

**Tại sao cần tối thiểu hóa II?** Ở trạng thái vận hành ổn định của vòng lặp dài, tốc độ hoàn thành toàn bộ công việc được quyết định trực tiếp bởi `II`: **cứ mỗi `II` chu kỳ đồng hồ, CGRA cho ra một kết quả của một vòng lặp mới**. Vì vậy, giảm được `II` từ 4 chu kỳ xuống 3 chu kỳ (giảm 25%) ở cùng tần số xung nhịp có nghĩa là mảng phần cứng cho ra kết quả nhanh hơn theo tỷ lệ nghịch `4 / 3 = 1,3333` — tức **tăng 33,33% thông lượng tính toán lý thuyết**. Ngược lại, một thuật toán ánh xạ yếu kém có thể buộc hệ thống phải giãn `II` lên lớn hơn một cách không cần thiết, gây lãng phí phần cứng.

### 1.2. Mục tiêu nghiên cứu

Mục tiêu xuyên suốt của công trình này gồm ba điểm cốt lõi:

1. **So sánh khách quan và tái lập được** giữa mô hình ánh xạ SAT hình thức hóa của chúng ta (`SAT-MapIt-Research Stage 4`) và hai bản cài đặt chính chủ từ tác giả bài báo gốc (`SAT-MapIt Original` có cấp phát thanh ghi đầy đủ và `SAT-MapIt-Lite` rút gọn không cấp phát thanh ghi) trên cùng phần cứng, cùng đồ thị chuẩn và cùng kiến trúc 4×4 Torus.
2. **Định lượng trung thực** những cải tiến đạt được (đặc biệt là khả năng đạt `II` tối ưu thực sự ở tầng có thanh ghi) song song với những đánh đổi về thời gian tính toán và mức tiêu thụ RAM.
3. **Chẩn đoán chính xác nguyên nhân các nút thắt và lỗi tràn bộ nhớ (OOM)** bằng dữ liệu telemetry đo trực tiếp từ nhân hệ điều hành và mã nguồn đã khóa, làm nền tảng vững chắc cho các phiên bản tối ưu tiếp theo.

![Hình 1. Nguyên lý ánh xạ đồ thị vòng lặp lên CGRA 4x4 Torus](figures/fig1_cgra_mapping_pipeline.png)

---

## Chương 2. Phương pháp của tác giả (SAT-MapIt Original & Lite)

### 2.1. Quy trình từ đồ thị dữ liệu (DFG) đến nghiệm thực thi

Nhóm tác giả bài báo gốc đề xuất công cụ **SAT-MapIt** nhằm thay thế các thuật toán tham lam (heuristic) cổ điển bằng cách mô hình hóa bài toán ánh xạ thành một bài toán thỏa mãn ràng buộc logic (**SAT/SMT**). Dữ liệu đầu vào của thuật toán là một **Đồ thị luồng dữ liệu (DFG — Data Flow Graph)** trích từ thân vòng lặp chương trình, trong đó mỗi **nút (node)** là một phép toán (cộng, dịch bit, so sánh, nạp bộ nhớ...) và mỗi **cạnh có hướng (edge)** biểu diễn sự phụ thuộc dữ liệu từ phép toán này sang phép toán khác (kèm khoảng cách lặp `d = 0` nếu dùng ngay trong cùng lần lặp, hoặc `d >= 1` nếu dùng cho lần lặp kế tiếp).

Quy trình của tác giả diễn ra theo ba bước chính (Hình 2, phần A):

1. **Bước 1 — Dựng lịch trình di động hạt nhân (KMS — Kernel Mobility Schedule):** Dựa trên thời điểm sớm nhất một phép toán có thể chạy (ASAP — As Soon As Possible) và thời điểm muộn nhất có thể chạy (ALAP — As Late As Possible) với một giá trị `II` thử nghiệm, công cụ xác định cửa sổ thời gian hợp lệ cho từng nút và gấp gọn theo chu kỳ `t mod II`.
2. **Bước 2 — Giải ràng buộc đặt vị trí bằng Z3 (SMT Solver):** Tác giả dùng bộ giải `Z3` để thiết lập các điều kiện: mỗi nút phải gán vào đúng 1 PE tại 1 chu kỳ trong cửa sổ KMS; hai nút có phụ thuộc dữ liệu phải nằm trên cùng PE hoặc hai PE kề nhau trong mạng 4×4 Torus và lệch đúng số chu kỳ trễ; không có hai nút nào chiếm cùng một PE ở cùng pha chu kỳ `c = t mod II`.
3. **Bước 3 — Cấp phát thanh ghi (Register Allocation — RA) và sinh hợp ngữ:** Đây là điểm khác biệt quyết định giữa hai phiên bản của tác giả:
   - **SAT-MapIt Original (`4c2b0945`):** Nhận 7 tệp đầu vào đầy đủ (nút, cạnh, thông tin biến vào/ra `live-in`/`live-out` và hằng số), sau khi `Z3` tìm được **một nghiệm đặt duy nhất** tại `II` đang xét, thuật toán chuyển sang bộ tô màu đồ thị giao thoa (`RegisterAllocator`) để chia các biến sống vào tối đa `R` thanh ghi vật lý trên mỗi PE rồi gọi `printAssembly()` sinh mã lệnh.
   - **SAT-MapIt-Lite (`65f042e4`):** Được công bố làm phiên bản rút gọn chỉ đọc 2 tệp (`nodes` và `edges`), **bỏ qua hoàn toàn bước cấp phát thanh ghi vật lý** (giả định mọi PE đều có đủ thanh ghi trung gian), dừng lại ngay khi `Z3` tìm được lịch đặt hợp lệ.

### 2.2. Các hạn chế đã xác minh và điểm cần kiểm chứng

- **Cơ chế dừng sớm ở `II = 3` trên `bit-count1` và kiểm chứng nghi vấn rò rỉ trạng thái solver (`M-01`):** Trước đây từng có nhận định cho rằng `Original` mất nghiệm `II = 3` trên `bit-count1` do tô màu thanh ghi thất bại hoặc do không đặt lại (`reset`) trạng thái bộ giải Z3 khi `addConstraint3` thất bại (`mapper.py:568-571`). Kiểm toán mã nguồn và thực nghiệm đối chứng độc lập trên VM `cgra` đã xác minh hai sự thật quan trọng: (1) tại `II = 3`, `Original` thất bại ngay khi dựng cạnh `4→5` trong `addConstraint3` vì luật **`BR node (beq, nút 5) phải nằm ở chu kỳ cuối cùng cd == II - 1`** (`mapper.py:289`), chứ **không hề gọi Z3 hay RA tại `II = 3`** (`z3_calls = 0`); và (2) bản thân `addConstraint3` đã tự gọi `self.s.reset()` ở cả hai nhánh thoát sớm (`L355–357` và `L444–446`), được xác nhận qua tái lập 24 lượt trên cả 6 benchmark (`0` assertion tồn dư sau khi lỗi C3, `0/12` cặp thay đổi kết quả `II` hay `kernel_signature`).
- **Chênh lệch phạm vi mô hình ở `Lite` và giữa `Original` với `M_abstract`:** `Lite` bỏ qua thanh ghi và biên `live-in/out`. Nhưng ngay cả ở tầng `Full-RA`, `Original` giải một bài toán ràng buộc chặt hơn (`beq` ở `II - 1`, đích đơn vật lý, nạp/xuất biến biên và sinh hợp ngữ `printAssembly()`) so với mô hình trừu tượng `M_abstract` của Research. Do đó không thể coi hai con số `II` khác nhau ở hai hợp đồng khác nhau là ưu thế vật lý đã được chứng minh.
- **Vấn đề nguồn gốc dữ liệu DATE 2023:** Toàn bộ 44 cấu hình kết quả in trong bài báo gốc DATE 2023 không kèm đầy đủ thông tin truy vết vòng lặp và tệp IR lịch sử để tái tạo nguyên bản. Do đó, mọi kiểm chứng trong công trình này thực hiện trực tiếp bằng mã nguồn chính chủ chạy cùng lúc trên cùng hạ tầng với phiên bản của chúng ta.

---

## Chương 3. Phương pháp của chúng ta (Research Stage 4)

### 3.1. Kế thừa và thay đổi cốt lõi

Phiên bản nghiên cứu chấp nhận hiện hành (**Stage 4**, khóa tại commit `120fe154`) kế thừa hoàn toàn định nghĩa phần cứng CGRA 4×4 Torus, định nghĩa cạnh phụ thuộc dữ liệu và các ngưỡng chặn dưới toán học của `II` (**`ResMII`** dựa theo tài nguyên số lượng nút chia số PE, và **`RecMII`** dựa theo chu trình phụ thuộc hồi quy dài nhất trên đồ thị). Tuy nhiên, để khắc phục lỗ hổng thiếu tính đầy đủ (completeness) và chuẩn hóa việc kiểm chứng, chúng ta thực hiện **ba thay đổi nền tảng** (Hình 2, phần B):

1. **Chuyển từ bộ giải Z3 đóng hộp sang mã hóa SAT thuần dạng chuẩn hội tụ (CNF) với PySAT (`Glucose3`):** Toàn bộ ràng buộc bài toán — bao gồm duy nhất vị trí đặt, không trùng pha `t mod II`, định tuyến lân cận và **bảo toàn giá trị dữ liệu cho tới lúc được tiêu thụ (ràng buộc `C3`)** — được viết thành các mệnh đề logic tường minh (`list` các số nguyên). Lợi thế lớn nhất của CNF thuần là khi bộ giải báo vô nghiệm (**UNSAT**), ta có **bằng chứng toán học** rằng *chắc chắn không tồn tại* cách bố trí nào ở giá trị `II` đang xét dưới mô hình được phát biểu.
2. **Thu hẹp miền thời gian bằng kỹ thuật Offset theo cây khung (`offset_time_domains`):** Ở các giai đoạn đầu (`Stage 2`), việc lấy trần thời gian toàn cục quá rộng (`sufficient_horizon = max(2×bound + II)`) khiến số biến và số mệnh đề phình to phi thực tế (ví dụ trên `stringsearch1` ở `II = 2`, chân trời thời gian cũ lên tới `H = 58` chu kỳ, gây tràn 8 GiB RAM). Ở `Stage 4`, chúng ta truyền độ lệch theo cây khung để cấp cho từng nút một cửa sổ thời gian hợp lệ nhỏ gọn riêng, kéo `H` trên `stringsearch1` từ **58 xuống còn 16 chu kỳ** (chỉ còn 107 ô thời gian cộng gộp trên toàn bộ 15 nút, tương ứng 1.712 biến vị trí và 580.212 mệnh đề, giải chỉ trong **1,21 giây** với **142,88 MiB** RAM ở chế độ Pre-RA).
3. **Vòng lặp tinh chỉnh loại trừ phản ví dụ (CEGAR — Blocking Clauses) cho cấp phát thanh ghi (`M_abstract`):** Thay vì chỉ thử 1 nghiệm đặt như tác giả, ở tầng Full-RA (`solve_minimum_ii`), mỗi khi bộ giải SAT tìm ra một cách đặt hợp lệ tại `II`, hệ thống gọi bộ kiểm tra cấp phát thanh ghi trừu tượng **`M_abstract`** với giới hạn `R` thanh ghi. Nếu cách đặt này thất bại về thanh ghi, thuật toán **thêm một mệnh đề loại trừ (`blocking clause`)** để cấm riêng cách đặt đó rồi yêu cầu bộ giải SAT tìm một phương án bố trí khác *vẫn ở nguyên giá trị `II` hiện tại*. Quá trình lặp này chỉ chịu tăng `II` khi toàn bộ không gian bố trí tại `II` đã được chứng minh cạn kiệt (UNSAT).

![Hình 2. So sánh quy trình của tác giả và phương pháp Research Stage 4](figures/fig2_author_vs_research.png)

### 3.2. Phân biệt rõ: Cải tiến đã thực hiện vs. Đóng góp tiềm năng vs. Giả thuyết chưa kiểm chứng

Để giữ chuẩn mực khoa học chặt chẽ (không trộn lẫn kết quả đã đo với ý tưởng tương lai), công trình phân định rạch ròi ba mức:

- **Cải tiến đã hoàn tất và đã chạy thực nghiệm (`120fe154`):** Bộ mã hóa Pre-RA và Full-RA đã vượt qua toàn bộ **256/256** kiểm thử đơn vị tự động (khi trỏ đúng hai repo tác giả tham chiếu `82c30993` và `65f042e4`), vận hành `offset_time_domains` ổn định ở các phép thử Pre-RA (`stringsearch1` từ OOM xuống 1,21 giây) và ghi nhận con số quan sát `II = 3` trên `bit-count1` dưới mô hình `M_abstract`.
- **Giới hạn tương thích mô hình đã được xác minh độc lập:** Bộ cấp phát thanh ghi `M_abstract` kiểm tra tính khả thi trừu tượng cho phép cập nhật đồng thời `ROUT` và thanh ghi nội bộ mà không ép lệnh nhánh `beq` vào chu kỳ `II - 1` hay kiểm tra sinh mã hợp ngữ phần cứng (`printAssembly()`). Vì vậy, con số `II = 3` của Research và `II = 4` của Original trên `bit-count1` là **hai quan sát dưới hai hợp đồng khác nhau** — chưa phải bằng chứng cải thiện trên cùng mô hình vật lý.
- **Đóng góp đã kiểm chứng thêm qua profiler (vẫn chưa tối ưu hóa mã nguồn):** Nhờ công cụ đo phân tách pha trực tiếp trên `cgra`, chúng tôi đã quan sát thực tế việc ngưỡng `LEGACY_DOMAIN_PLACEMENTS = 20.000` (`src/cgra_min_ii_verified.py:145`) đẩy `bit-count1`, `reverse-bits1` (`horizon=31`, 6,91M mệnh đề) và `stringsearch1 R=4` (`horizon=58`, `13.920 ≤ 20.000`) vào hàm `build_fixed_ii_problem` cũ. Tuy nhiên, việc sửa ngưỡng này về `0` hay thay thế mã hóa `C3` vẫn được giữ tách riêng thành giả thuyết cho phiên bản kế tiếp (chỉ thực hiện sau khi khép lại các vấn đề hợp lệ khoa học).

---

## Chương 4. Bộ dữ liệu thực nghiệm

### 4.1. Đang nghiên cứu điều gì và tại sao chọn bộ dữ liệu này?

Để phép đo công bằng tuyệt đối, chúng tôi chọn toàn bộ các đồ thị vòng lặp kinh điển có sẵn trong hai kho mã nguồn chính chủ của nhóm tác giả `SAT-MapIt Original` và `SAT-MapIt-Lite`. Đây đều là các nhân tính toán xử lý chuỗi, thao tác bit, xử lý tín hiệu và mật mã phổ biến trong các bộ chuẩn nhúng (như MiBench). Trong tổng số 7 đồ thị trích xuất từ kho chính chủ, **6 đồ thị hợp lệ** được đưa vào thực nghiệm chính thức, còn 1 đồ thị (`isqrt321`) bị **loại trừ có giải trình** vì chứa một cặp cạnh trùng lặp (`dup = 1`), vi phạm giả định đơn đồ thị có hướng của hợp đồng kiểm chứng chung.

| Tên Benchmark | Ý nghĩa bài toán ứng dụng | Số nút (`\|V\|`) | Số cạnh (`\|E\|`) | `ResMII` | `RecMII` | `MII` nền | Giải thích ý nghĩa cấu trúc đồ thị | Đường dẫn chuẩn trong kho tác giả |
|---|---|---:|---:|---:|---:|---:|---|---|
| **`bit-count1`** | Đếm số bit 1 trong từ dữ liệu (nhân xử lý bit) | 6 | 7 | 1 | 3 | **3** | Đồ thị nhỏ nhất, có chu trình hồi quy độ dài 3 ép `RecMII = 3`. Thử nghiệm nhạy cho thấy khác biệt tối ưu khi `R` bị giới hạn. | `benchmarks/BitCount/bit_count1_*` |
| **`reverse-bits1`** | Đảo ngược thứ tự các bit trong từ máy | 9 | 10 | 1 | 3 | **3** | Độ phức tạp vừa, ít cạnh nhưng có vòng lặp tích lũy với `RecMII = 3`; bộc lộ sự chênh lệch RAM khi rơi vào legacy horizon (`H=31`). | `benchmarks/ReverseBits/ReverseBits1_*` |
| **`stringsearch1`** | Tìm kiếm chuỗi ký tự (nhân thuật toán Pratt-Boyer-Moore) | 15 | 17 | 1 | 2 | **2** | Đồ thị trung bình thấp (`MII = 2`), tỷ lệ nút nhỏ hơn nhiều ngưỡng 20.000 (`13.920`), giúp phát hiện sự cố rơi về nhánh `Stage 2`. | `benchmarks/StringSearch/stringsearch1_*` |
| **`sha-transform1`** | Hàm biến đổi khối nén của chuẩn băm mật mã SHA-1 | 25 | 29 | 2 | 2 | **2** | Nhiều nút nhất nhưng hồi quy thấp (`MII = 2`), tích vượt ngưỡng 20.000 (`39.200`), minh họa trường hợp Stage 4 dùng trọn vẹn nhánh `offset`. | `benchmarks/SHA1/sha_transform1_*` |
| **`gsm1`** | Bộ mã hóa thoại GSM (nhân xử lý tín hiệu viễn thông) | 14 | 20 | 1 | 3 | **3** | Tuy chỉ 14 nút nhưng mật độ cạnh dày (20 cạnh) và `RecMII = 3` khiến cửa sổ offset giãn rộng, dẫn tới cần 6,02M mệnh đề ở `II=4`. | `benchmarks/GSM/gsm1_*` |
| **`sha11`** | Vòng lặp tính toán mật mã SHA biến thể dày đặc | 25 | 33 | 2 | 8 | **8** | Đồ thị khó nhất: vừa có 25 nút, 33 cạnh, vừa chứa chu trình phụ thuộc ép `RecMII = 8` → thử thách giới hạn bộ nhớ 8 GiB. | `benchmarks/SHA2/sha11_*` |
| *`isqrt321` (Loại trừ)* | Tính căn bậc hai số nguyên 32-bit | 14 | 14 *(1 lặp)* | — | — | — | Chứa 1 cặp cạnh có hướng trùng nhau (`dup = 1`), bị loại trừ minh bạch khỏi phép đo để tránh sai lệch ngữ nghĩa đa đồ thị. | `benchmarks/Sqrt/isqrt321_*` |

*Nguồn tham chiếu chính chủ:* Repository `SAT-MapIt` (`https://github.com/CristianTirelli/SAT-MapIt`, commit `4c2b0945`) và `SAT-MapIt-Lite` (`https://github.com/CristianTirelli/SAT-MapIt-Lite`, commit `65f042e4`). Toàn bộ 42 tệp dữ liệu thành phần (7 vai trò × 6 benchmark) đều được khóa chữ ký hàm băm SHA-256 trước khi thực thi.

### 4.2. Phân biệt rõ với bộ dữ liệu lịch sử DATE 2023

Bảng 44 cấu hình trích từ bài báo **DATE 2023** vẫn được giữ nguyên vẹn ở một khu vực riêng biệt trong sổ dữ liệu kỹ thuật (`02_Published_DATE_2023`). Toàn bộ **44 cấu hình DATE 2023 này được gắn nhãn `BLOCKED` (chưa thể tái lập nguyên bản)** vì lý do minh bạch học thuật:

- Trên 11 hồ sơ đầu vào lịch sử được kiểm toán độc lập trước đó, không có tài liệu hay bằng chứng nào nối được từng tệp DFG công khai hôm nay về đúng đoạn mã C/LLVM IR nguyên thủy đã dùng để chạy thí nghiệm đăng trên bài báo năm 2023.
- Công cụ **PathSeeker** (một đối thủ so sánh trong bài báo gốc) hiện cũng không có mã nguồn và phiên bản xác thực từ tác giả nên giữ nguyên trạng thái **`BLOCKED`**.
- Nhóm **RAMP (CCF v1.00 / v2.0)** mới dừng ở bước kiểm tra tương thích luồng biên dịch LLVM-IR trong báo cáo kỹ thuật chuyên đề, chưa chạy so sánh thực nghiệm đầy đủ trong khung thời gian 4,5 giờ.

Do đó, **toàn bộ 145 lượt chạy thực nghiệm trong báo cáo này thuộc nhóm Đánh giá Độc lập trên máy chủ chung (`INDEPENDENT_EVALUATION`)**, tuyệt đối không trộn số liệu mới này với bảng số liệu lịch sử công bố năm 2023.

---

## Chương 5. Thiết kế thực nghiệm có kiểm soát

### 5.1. Tại sao cần thiết kế kiểm soát chặt chẽ như vậy?

Một kết quả thực nghiệm đáng tin cậy đòi hỏi ba yếu tố: **(1) hai đối thủ giải đúng cùng một bài toán đầu vào**, **(2) không bên nào bị ảnh hưởng bởi nhiễu tài nguyên từ hệ điều hành hay tiến trình khác**, và **(3) kết quả do thuật toán báo ra phải được bên thứ ba kiểm tra độc lập bằng toán học trước khi tính điểm**.

![Hình 3. Thiết kế thực nghiệm có kiểm soát trên GCP VM cgra](figures/fig3_experimental_protocol.png)

### 5.2. Quy trình kiểm soát đầu vào, hạ tầng, lặp lại và kiểm chứng

1. **Chuẩn hóa đầu vào và môi trường:** Tất cả lượt chạy diễn ra độc quyền trên máy chủ Google Cloud VM `cgra` (vi xử lý Intel Xeon Platinum 8581C, 8 vCPU, 15 GiB RAM vật lý, hệ điều hành Ubuntu 22.04.5 LTS, Python 3.10). Trong suốt quá trình đo, không có bất kỳ tiến trình biên dịch hay kiểm thử nào khác chạy song song.
2. **Cách kiểm soát CPU, RAM và thời gian:** Mỗi lượt chạy được đóng gói trong một phạm vi cô lập tài nguyên Linux `cgroup v2` riêng biệt thông qua `systemd-run`, áp đặt:
   - **Cố định CPU:** Gắn chặt vào duy nhất 1 lõi (`cpu_id = 0`) để loại bỏ nhiễu di chuyển luồng giữa các lõi.
   - **Trần bộ nhớ cứng 8 GiB (`8.589.934.592 bytes`), không dùng swap (`memory.swap.max = 0`), tối đa 64 tiến trình con:** Nhờ vậy, nếu thuật toán tiêu tốn vượt 8 GiB, nhân Linux sẽ ngắt ngay tiến trình (`exit_code = -9`, `oom_kill = 1`) và ghi trạng thái **OOM** sạch sẽ thay vì làm treo toàn bộ máy chủ.
   - **Giới hạn thời gian (timeout):** Tầng Pre-RA đặt ngưỡng 4.000 giây (~66,7 phút); tầng Full-RA đặt 300–600 giây cho từng nhóm.
3. **Tại sao cần chạy nhiều lượt lặp lại xen kẽ?** Bộ nhớ đệm hệ thống, trạng thái phân mảnh cấp phát bộ nhớ của Python và dao động nhỏ từ nhân hệ điều hành có thể làm thời gian chạy đơn lẻ dao động nhẹ. Chúng tôi thực hiện chạy cặp đối xứng xáo trộn ngẫu nhiên theo hạt giống cố định: **10 lượt lặp** cho nhóm bài Pre-RA nhanh (`bit-count1`, `reverse-bits1`, `stringsearch1`, `sha-transform1`), **6 cặp hợp lệ** trên `gsm1` trước khi hết cửa sổ thời gian quy định, và **3 lượt lặp** cho từng cấu hình thanh ghi (`R = 4` và `R = 10`) của nhóm Full-RA nhỏ và `sha-transform1`. Các bài quá lớn hoặc bị OOM được chạy tối thiểu 1–2 lượt để xác minh hành vi nhất quán mà không đốt lãng phí thời gian. Mọi báo cáo tổng hợp dùng **trung vị (median)** và **độ trải tứ phân vị (IQR)** để chống nhiễu ngoại lai.
4. **Cơ chế kiểm chứng nghiệm độc lập và khắc phục lỗ hổng kiểm định (`H-02`):** Mọi lượt `MAPPED` đều xuất tệp chứng chỉ nghiệm (`placement-witness.json`). Trình kiểm chứng ban đầu (`check_ra_witness.py`) xác nhận tốt tính hợp lệ đặt-định tuyến trừu tượng nhưng từng có lỗ hổng nghiệm thu yếu: chấp nhận chuỗi ký tự tùy tiện (ví dụ `"INVALID_REGISTER_TOKEN"`), dùng chung bộ cấp phát nội bộ cho Research và gộp cả hai phía về một nhãn trạng thái `VALID_PRE_RA_WITNESS`. Trong đợt khắc phục hậu kiểm toán, chúng tôi đã giữ nguyên mã nguồn gốc không sửa và xây dựng trình kiểm chứng độc lập siết chặt mới (`strict_ra_validator.py`) kèm **24 bài thử đối kháng** (chặn 24/24 trường hợp sai thanh ghi, sai hướng lân cận, trùng khoảng sống vật lý, sai chu kỳ rẽ nhánh, thiếu `LWD`/sai toán hạng `SWD`, sai hằng số, hợp ngữ/toán hạng giả `NOP`/`GARBAGE`/`BNE INVALID`/`LAND ROUT, ROUT, ZERO`, bỏ sót thanh ghi khi `ROUT` bị ghi đè, và giải độc lập tô màu chu kỳ vòng bằng Python thuần cho `M_abstract`). Kết quả xác nhận **139/139 nghiệm gốc hợp lệ dưới phạm vi từng công cụ** (`24 VALID_ORIGINAL_PHYSICAL_RA_AND_ASM`, `18 VALID_ABSTRACT_M_ABSTRACT_RA`, `97 VALID_ABSTRACT_PRE_RA`), đồng thời làm rõ 12/18 nghiệm Research Full-RA (`bit-count1` và `sha-transform1`) không thỏa điều kiện nhánh ở chu kỳ cuối `II - 1`. Ngoài ra, lỗi đứt liên kết `raw_trials.csv` (`M-02`) đã được lập lại thành chỉ mục sạch `remediated_artifact_index.csv` khớp 100% SHA-256 của 145/145 lượt chạy qua `manifest_url`.

### 5.3. Các chỉ số được đo và ý nghĩa

- **`II` đạt được (Initiation Interval — chu kỳ):** Khoảng cách giữa hai lần lặp kế tiếp; càng nhỏ càng tốt trên các cặp đôi bên cùng đạt kiểm chứng.
- **Thời gian tường thực thi (`wall_s` — giây):** Tổng thời gian đo từ khi kích hoạt bộ chuyển đổi thuật toán cho tới khi kết thúc (không tính thời gian chạy bộ kiểm chứng ngoài). Không dùng để kết luận "tăng tốc" do hai họ thuật toán giải theo cơ chế khác nhau.
- **Đỉnh bộ nhớ RAM (`peak_rss_KiB` / `MiB`):** Mức tiêu thụ RAM vật lý lớn nhất do Linux `cgroup v2 memory.peak` ghi lại.
- **Quy mô công thức SAT (`variables`, `clauses`, `sat_calls`, `horizon`):** Cho biết chi phí mã hóa bài toán thành logic CNF của Research Stage 4.

---

## Chương 6. Kết quả nghiên cứu

Đây là chương trung tâm tổng hợp toàn bộ 145 lượt chạy thực nghiệm đo được. Chúng tôi trình bày riêng biệt hai tầng mô hình (**Full-RA so với Original** và **Pre-RA so với Lite**) trước khi đi sâu phân tích 4 khía cạnh chất lượng nghiệm, thời gian, bộ nhớ và tỷ lệ giải thành công.

### 6.1. So sánh với SAT-MapIt Original (Có cấp phát thanh ghi đầy đủ — Full-RA)

Trong đợt thử nghiệm Full-RA, hai đối thủ (`SAT-MapIt Original` commit `4c2b0945` và `Research Stage 4` `solve_minimum_ii`) được chạy trên cả hai mức thanh ghi **`R = 4`** và **`R = 10`**. Bảng dưới đây trình bày đầy đủ cả kết quả giải thành công lẫn các trường hợp tràn RAM hoặc chưa chạy:

| Benchmark | Số thanh ghi (`R`) | `MII` nền | Original: `II` | Original: Thời gian (s) | Original: RAM (MiB) | Research: `II` | Research: Thời gian (s) | Research: RAM (MiB) | Đánh giá khoa học |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **`bit-count1`** | 4 | 3 | **4** (3/3) | 0,760 | 40,92 | **3** (3/3) | 3,070 | 354,57 | **Quan sát khác hợp đồng** (`Res II=3` ở `M_abstract`, `beq` cyc=1; `Orig II=4` do C3 chặn `beq` ở `II=3` trước Z3) |
| **`bit-count1`** | 10 | 3 | **4** (3/3) | 0,762 | 40,91 | **3** (3/3) | 3,114 | 354,58 | **Quan sát khác hợp đồng** (`Res II=3` ở `M_abstract`, `beq` cyc=1; `Orig II=4` do C3 chặn `beq` ở `II=3` trước Z3) |
| **`reverse-bits1`** | 4 | 3 | **3** (3/3) | 0,361 | 39,21 | **3** (3/3) | 14,388 | 1.603,46 | **Hòa `II = 3`** (Research tốn 23,5× RAM Pre-RA) |
| **`reverse-bits1`** | 10 | 3 | **3** (3/3) | 0,359 | 39,21 | **3** (3/3) | 14,347 | 1.603,36 | **Hòa `II = 3`** (Research tốn 23,5× RAM Pre-RA) |
| **`sha-transform1`** | 4 | 2 | **3** (3/3) | 7,327 | 75,58 | **3** (3/3 thực thi · 3/4 hàng đợi) | 10,487 | 724,50 | **Hòa `II = 3`** (Research chứng minh `II=2` UNSAT; thời gian xấp xỉ) |
| **`sha-transform1`** | 10 | 2 | **3** (3/3) | 7,176 | 75,59 | **3** (3/3 thực thi · 3/4 hàng đợi) | 10,535 | 724,62 | **Hòa `II = 3`** (Research chứng minh `II=2` UNSAT; thời gian xấp xỉ) |
| **`stringsearch1`** | 4 | 2 | **2** (1/1) | 3,317 | 67,45 | **OOM** (0/1) | *70,937\** | **8.192,00** | **Original đạt; Research hết 8 GiB RAM** |
| **`stringsearch1`** | 10 | 2 | **2** (1/1) | 3,369 | 67,43 | **OOM** (0/1 thực thi · 0/2 hàng đợi) | *71,499\** | **8.192,00** | **Original đạt; Research hết 8 GiB RAM** |
| **`sha11`** | 4 | 8 | **8** (1/1) | 9,481 | 140,29 | **OOM** (0/1 thực thi · 0/2 hàng đợi) | *76,501\** | **8.192,00** | **Original đạt; Research hết 8 GiB RAM** |
| **`sha11`** | 10 | 8 | **8** (1/1) | 9,642 | 140,27 | **OOM** (0/1 thực thi · 0/2 hàng đợi) | *76,586\** | **8.192,00** | **Original đạt; Research hết 8 GiB RAM** |
| **`gsm1`** | 4 | 3 | **4** (1/1) | 4,218 | 57,00 | **Chưa chạy** (0/0 · 0/1 hàng đợi) | — | — | **Original đạt; Research chưa chạy Full-RA** |
| **`gsm1`** | 10 | 3 | **4** (1/1) | 4,218 | 57,00 | **Chưa chạy** (0/0 · 0/1 hàng đợi) | — | — | **Original đạt; Research chưa chạy Full-RA** |

*(Ghi chú rõ ràng về mẫu số: Với các hàng có lượt `NOT_RUN` trong một hàng đợi từng dừng do OOM trước đó hoặc hết giờ, chúng tôi tách bạch số lượt ĐẠT / ĐÃ THỰC THI so với TỔNG HÀNG ĐỢI. Thời gian gắn ký hiệu hoa thị ở bảng trên là thời điểm tiến trình chạm trần RAM 8 GiB.)*

### 6.2. So sánh với SAT-MapIt-Lite (Không cấp phát thanh ghi — Pre-RA)

Ở tầng Pre-RA (chỉ xét đặt vị trí và định tuyến trên lưới, bỏ qua cấp phát thanh ghi), nhóm nghiên cứu dùng bộ công thức `offset_time_domains` chuẩn hóa trực tiếp để so sánh với `SAT-MapIt-Lite` (`65f042e4`):

| Benchmark | `MII` nền | Lite: `II` (đạt/chạy [hàng đợi]) | Lite: Thời gian (s) | Lite: RAM (MiB) | Research Pre-RA: `II` (đạt/chạy [hàng đợi]) | Research: Thời gian (s) | Research: RAM (MiB) | Biến / Mệnh đề SAT | Đánh giá |
|---|---:|---|---:|---:|---|---:|---:|---|---|
| **`bit-count1`** | 3 | **3** (10/10 [10]) | 0,460 | 39,43 | **3** (10/10 [10]) | **0,210** | **25,68** | 448 / 67.477 | Hòa `II = 3`; Research nhanh & nhẹ trên bài rất nhỏ |
| **`reverse-bits1`** | 3 | **3** (10/10 [10]) | **0,309** | **38,33** | **3** (10/10 [10]) | 0,562 | 68,34 | 880 / 255.471 | Hòa `II = 3` (nhờ offset chỉ dùng 68,3 MiB) |
| **`stringsearch1`** | 2 | **2** (10/10 [10]) | 3,267 | 65,40 | **2** (10/10 [10]) | **1,213** | 142,88 | 1.712 / 580.212 | Hòa `II = 2` (Stage 4 hoàn thành hợp lệ; ca Pilot Stage 2 trước đó từng bị ngắt OOM) |
| **`sha-transform1`** | 2 | **3** (11/11 [20]) | **7,070** | **71,34** | **3** (10/10 [20]) | 11,029 | 744,08 | 3.216 / 3.032.290 | Hòa `II = 3`; Research chứng minh `II = 2` vô nghiệm |
| **`gsm1`** | 3 | **4** (6/6 [19]) | **4,368** | **54,15** | **4** (6/6 [19]) | 896,543 | 1.500,52 | 3.104 / 6.016.634 | Hòa `II = 4`; Research tốn 896,543s so với 4,368s của Lite (`runtime_comparable=false`) |
| **`sha11`** | 8 | **8** (1/1 [10]) | **9,230** | **142,26** | **OOM** (0/1 [10]) | *76,857\** | **8.192,00** | 18.096 / OOM | Lite giải được ở `II = 8`; Research hết 8 GiB RAM |

*(Ghi chú: Ở `gsm1`, mỗi bên đã chạy 6/19 ô và còn lại 13/19 ô `NOT_RUN` khi kết thúc theo giới hạn đồng hồ; ở `sha-transform1` là 11/20 ở Lite và 10/20 ở Research; ở `sha11` mỗi bên chạy 1/10 và dừng 9/10 sau ca OOM. Toàn bộ được giữ nguyên trong sổ cái Excel.)*

### 6.3. Phân tích chuyên sâu: Chất lượng nghiệm `II` và Ý nghĩa thực tế

Kết quả quan trọng nhất về chất lượng nghiệm nằm ở **`bit-count1`** trong so sánh Full-RA:

> **Diễn giải khoa học chính xác kết quả trên `bit-count1` (R = 4 và R = 10):**  
> Trên benchmark `bit-count1`, tập số liệu gốc ghi nhận `SAT-MapIt Original` trả về **`II = 4 chu kỳ`**, còn `Research Stage 4` trả về **`II = 3 chu kỳ`** (về mặt số học thô, 3 nhỏ hơn 4 là 25%, tương ứng thông lượng lý thuyết 4/3 = +33,33% *nếu* hai lịch trình cùng chạy trên phần cứng vật lý giống hệt nhau).  
>  
> **Tại sao kết luận mới chỉ dừng ở "quan sát khác hợp đồng mô hình" chứ chưa thể công bố thắng lợi cùng mô hình?** Kiểm toán độc lập kết hợp tái lập mã nguồn gốc trên VM `cgra` chứng minh ba sự thật không thể bỏ qua:  
> 1. **`Original` không hề thất bại ở bước RA hay Z3 `II = 3`:** Lệnh rẽ nhánh `beq` (nút 5) bị `Original` khóa buộc nằm tại chu kỳ cuối `cd == II - 1` (`mapper.py:289`). Ở `II = 3`, cửa sổ KMS đặt nút 5 vào chu kỳ `0 ≠ 2`, nên hàm `addConstraint3` loại cạnh `4→5` ngay khi lập mô hình (`z3_calls = 0`) trước khi giải SAT.  
> 2. **`Research` không bị ràng buộc nhánh-ở-cuối và không sinh hợp ngữ đích đơn:** Tất cả 6 nghiệm `bit-count1` của Research đều đạt `mappings_tested = 1, mappings_blocked = 0` dưới mô hình trừu tượng `M_abstract` (không có vòng lặp chặn CEGAR nào được kích hoạt trên bài này), đồng thời đặt `beq` ở **`cycle = 1 ≠ 2`**. Thử nghiệm tịnh tiến pha toàn cục `t' = t + 1` đưa được 6/6 nghiệm về `cycle = 2` ở mức đồ thị trừu tượng, nhưng mới chỉ là phép kiểm tra chẩn đoán vì `M_abstract` không xác thực được ISA đích đơn vật lý (`ROUT + IR` đồng thời) hay tập lệnh hợp ngữ `printAssembly()`.  
> 3. **Kết luận khoa học bắt buộc:** Giữ nguyên số liệu quan sát `II = 3` (Research `M_abstract`) và `II = 4` (Original ISA đầy đủ); không quy kết cơ chế blocking clause tạo ra mức giảm 25% và tạm khóa mọi tuyên bố ưu thế phần cứng cho đến khi đánh giá cả hai trên cùng mô hình vật lý có `beq` cuối kernel.

![Hình 4. Minh họa dòng thời gian II=4 vs II=3 trên bit-count1](figures/fig4_ii_timeline_bitcount1.png)

Trên các bài toán giải được còn lại:
- **`reverse-bits1` (`II = 3`), `sha-transform1` (`II = 3`), `stringsearch1` (Pre-RA `II = 2`), `gsm1` (Pre-RA `II = 4`):** Cả tác giả và chúng ta đều đạt cùng một giá trị `II`. Đáng chú ý, trên `sha-transform1`, hồ sơ thực nghiệm của **Research** (cả Pre-RA và Full-RA) ghi nhận hai lượt gọi bộ giải gồm `II = 2` vô nghiệm (`UNSAT`) rồi `II = 3` khả thi (`SAT`), khẳng định `II = 3` là giá trị tối ưu toàn cục trong mô hình `M_abstract`; còn ở phía `Lite` và `Original`, nhật ký cho thấy cả hai trả về `II = 3` nhưng không xuất metadata chứng minh tính vô nghiệm của `II = 2`.

![Hình 5. Biểu đồ so sánh II đạt được trên cả 6 benchmark](figures/fig5_ii_comparison.png)

### 6.4. Thời gian tìm nghiệm quan sát được (không suy diễn Speedup)

Trên phương diện thời gian biên dịch (Hình 6), phương pháp của tác giả (`Original` và `Lite`) ổn định vượt trội nhờ biểu diễn bài toán bằng lý thuyết số nguyên trên cửa sổ KMS nhỏ gọn trong `Z3`: toàn bộ 6 bài toán đều hoàn tất trong khoảng **0,31 giây đến 9,64 giây**.

Ngược lại, phương pháp `Research Stage 4` có phổ thời gian rất phân cực:
- Ở bài cực nhỏ (`bit-count1` Pre-RA: **0,210 giây**; `stringsearch1` Pre-RA: **1,213 giây**), bộ giải SAT CNF tỏ ra cực kỳ nhanh nhẹn (thậm chí nhanh hơn số giây tường của `Lite` ở hai điểm này khi đo cả chi phí khởi tạo `Python + Z3`).
- Ở bài vừa dùng đúng nhánh offset (`sha-transform1` Pre-RA: **11,029 giây**; Full-RA: **10,487–10,535 giây**, trong đó phần giải SAT thuần chỉ chiếm ~3,6 giây và tô màu thanh ghi chỉ chiếm **0,0002 giây**), thời gian nằm ở ngưỡng rất thực tế, xấp xỉ tác giả (~7,1–7,3 giây).
- Nhưng khi số lượng mệnh đề phình lớn (`gsm1` Pre-RA cần dựng 6,02 triệu danh sách mệnh đề bằng Python), thời gian vọt lên **896,54 giây (~14,9 phút)** — trong khi `Lite` hoàn tất trong **4,37 giây** (tuy nhiên cần nhớ `runtime_comparable = false` do hai bên dùng họ bộ giải khác nhau). Một phát hiện quan trọng khác ở `reverse-bits1` Full-RA là thời gian vọt từ **0,562 giây** (Pre-RA) lên **14,35–14,39 giây** (Full-RA), dù telemetry nội bộ cho thấy phần giải SAT thuần chỉ mất 0,46 giây và `horizon` nhảy lên `31` (thay vì `12` ở Pre-RA); phần thời gian chênh lệch còn lại được suy luận xuất phát từ chi phí Python dựng ma trận mệnh đề cho khung `legacy horizon = 31`.

![Hình 6. Thời gian thực thi quan sát được trên VM cgra](figures/fig6_runtime_comparison.png)

### 6.5. Mức sử dụng bộ nhớ RAM (Cgroup v2 Peak RSS)

Tất cả các cấu hình của tác giả (`Original` và `Lite`) giữ mức tiêu thụ RAM rất tiết kiệm và tuyến tính nhẹ nhàng theo kích thước đồ thị: từ **38,33 MiB** (`reverse-bits1` Lite) đến tối đa **142,26 MiB** (`sha11` Lite).

Ở phía `Research Stage 4`, hành vi bộ nhớ là bức tranh rõ ràng nhất giải thích giới hạn thuật toán hiện tại (Hình 7):
- Khi đi qua nhánh `offset_time_domains` trên đồ thị vừa phải (`bit-count1` Pre-RA: **25,68 MiB**; `reverse-bits1` Pre-RA: **68,34 MiB**; `stringsearch1` Pre-RA: **142,88 MiB**; `sha-transform1`: **724,5–744,1 MiB**), bộ nhớ nằm gọn dưới 1 GiB.
- **Khi đi qua nhánh legacy hoặc gặp mật độ cạnh lớn:** `gsm1` đạt trung vị đỉnh RAM **1.500,52 MiB (~1,46 GiB)** và cực đại quan sát được **1.500,94 MiB**; `reverse-bits1` Full-RA vọt lên **1.603,46 MiB (~1,57 GiB)** so với **68,34 MiB** ở Pre-RA; và toàn bộ **5 cấu hình sản xuất** (`stringsearch1 R=4`, `stringsearch1 R=10`, `sha11 Pre-RA`, `sha11 R=4`, `sha11 R=10`, cộng thêm **1 lượt Pilot Stage 2** thành 6 ca OOM trong sổ cái) chạm cứng **trần 8.192 MiB (8 GiB)** dẫn đến OOM.

### 6.6. Khả năng giải thành công và Bức tranh đầy đủ 18 nhóm cấu hình sản xuất

Thay vì chỉ đếm riêng các cặp cùng có nghiệm, bảng tổng hợp khoa học đầy đủ cả **18 nhóm cấu hình sản xuất** ghi nhận như sau:
- **`SAT-MapIt Original` (`4c2b0945`) & `SAT-MapIt-Lite` (`65f042e4`):** Giải thành công và đạt kiểm chứng trên toàn bộ **12/12 nhóm Full-RA** (24/24 lượt chạy) và **6/6 nhóm Pre-RA** (48/48 lượt đã chạy). Riêng tầng Full-RA của Original đáp ứng trọn vẹn cả điều kiện rẽ nhánh chu kỳ cuối trên 24/24 nghiệm và kiểm định hợp ngữ cứng (`VALID_ORIGINAL_PHYSICAL_RA_AND_ASM`).
- **`Research Stage 4` (`120fe154`) trong 18 nhóm sản xuất:**
  - **2 nhóm quan sát khác hợp đồng (`II=3` vs `II=4`, chưa chứng minh tương đương ISA):** `bit-count1` Full-RA ở `R=4` và `R=10` (6/6 lượt đặt `beq` ở `cycle = 1 ≠ 2`).
  - **9 nhóm hòa `II`:** 5/6 bài Pre-RA (`bit-count1`, `reverse-bits1`, `stringsearch1`, `sha-transform1`, `gsm1`) + 4 cấu hình Full-RA (`reverse-bits1 R=4, 10` và `sha-transform1 R=4, 10`, trong đó `reverse-bits1` thỏa nhánh cuối 6/6, `sha-transform1` đặt nhánh sai chu kỳ cuối 0/6).
  - **5 nhóm thất bại bộ nhớ (OOM 8 GiB):** `stringsearch1 Full-RA (R=4, 10)` và `sha11 (Pre-RA, R=4, R=10)`.
  - **2 nhóm chưa chạy (`NOT_RUN`):** `gsm1 Full-RA (R=4, 10)` do cạn ngân sách thời gian.

---

## Chương 7. Phân tích hạn chế và nguyên nhân sự cố

Trong phần này, chúng tôi tách biệt rõ ràng **bằng chứng trực tiếp đo được** (nhật ký nhân Linux, tệp `result.json`, `adapter-result.json`) với **giải thích cơ chế suy ra từ mã nguồn (`src/`)**.

### 7.1. Hết RAM (OOM) là gì và tại sao chỉ 25 nodes lại tốn quá 8 GiB RAM?

**Hết RAM (Out of Memory — OOM)** xảy ra khi tổng bộ nhớ mà tiến trình Python yêu cầu để chứa các đối tượng dữ liệu vượt quá giới hạn vật lý cho phép (trong thực nghiệm của chúng ta là trần cứng 8 GiB không cho hoán đổi ra ổ cứng).

Nhiều người mới tiếp cận dễ ngạc nhiên: *đồ thị `sha11` chỉ có vỏn vẹn 25 phép toán (nodes) và 33 cạnh (edges) — một cấu trúc bé xíu — tại sao lại có thể làm đầy 8 GiB RAM?* Câu trả lời nằm ở **tổ hợp bùng nổ bậc ba theo chân trời thời gian (`horizon`) trong cách mã hóa điều kiện bảo toàn dữ liệu `C3`**:

1. **Bằng chứng thực nghiệm đo được:** Trên `sha11` (cả Pre-RA lẫn Full-RA R=4, R=10), hệ điều hành ghi nhận tiến trình bị ngắt sau `76,501 – 76,857 giây` với `exit_code = -9`, `oom_kill = 1`, `memory.peak = 8.589.934.592 bytes`. Vì tiến trình bị ngắt trước khi giải xong, tệp `adapter-result.json` không kịp xuất ra.
2. **Giải thích suy từ mã nguồn:** `sha11` chứa một vòng phụ thuộc hồi quy ép chỉ số `RecMII = 8` (`MII = 8`). Vì `offset_time_domains` chỉ dùng phép truyền độ lệch một lần trên cây khung (cộng thêm độ trễ `II - 1 = 7` cho mỗi bước đường đi dài nhất), chân trời thời gian `off_H` giãn ra tới **88 chu kỳ**, tổng số ô thời gian hợp lệ trên 25 nút lên đến **1.131 ô** (~45 lựa chọn thời gian cho mỗi phép toán), tạo thành **18.096 biến vị trí**. Khi hàm `encode_C3` (`src/cgra_corrected.py`) liệt kê tường minh mọi bộ ba xung đột `(t_u, t_v, PE)` dọc theo 33 cạnh nhằm bảo đảm dữ liệu không bị ghi đè trước khi đọc, nó cố gắng tạo **hàng chục triệu danh sách `list[int]` trong bộ nhớ Python** (mỗi đối tượng danh sách trong Python tốn thêm hàng trăm byte quản lý con trỏ), làm đầy 8 GiB RAM trước cả khi bộ giải C++ `Glucose3` kịp chạy.

### 7.2. Tại sao `gsm1` chỉ có 14 nodes nhưng mất gần 15 phút (`896,54 giây`)?

Khác với `stringsearch1` (15 nodes, giải trong 1,21 giây), `gsm1` có 14 nodes nhưng lại có **20 cạnh chằng chịt** và **`RecMII = 3`**.
- **Bằng chứng thực nghiệm đo được:** Tại `II = 3`, Stage 4 dựng **1.961.450 mệnh đề** và chạy bộ giải SAT chứng minh vô nghiệm (`UNSAT`, `unsat_calls = 1`). Sau đó hệ thống tăng lên `II = 4`, nơi số ô miền mở rộng lên `194`, tạo **3.104 biến** và **6.016.634 mệnh đề**, tiêu tốn trung vị **896,543 giây** và trung vị **1.500,52 MiB** RAM (cực đại quan sát được **1.500,94 MiB**).
- **Ý nghĩa:** Theo giải thích từ mã nguồn, phần lớn thời gian gần 15 phút được suy luận phát sinh từ chi phí **Python thuần cấp phát, lưu giữ và truyền hơn 6 triệu đối tượng `list[int]`** qua giao diện PySAT, khác biệt hoàn toàn với mô hình biến nguyên súc tích của Z3 (hoàn tất trong 4,37 giây).

### 7.3. Tại sao `stringsearch1` thành công dễ dàng ở Pre-RA nhưng gặp OOM ở Full-RA?

Đây là một phát hiện chẩn đoán thực sự giá trị của đợt nghiên cứu này:
- **Bằng chứng thực nghiệm đo được và profiler pha (`M-03`):** Trên `stringsearch1` Pre-RA (`1,213 giây`, `142,88 MiB`, 10/10 thành công), bộ điều hợp gọi thẳng `offset_time_domains` (`horizon = 16`, 580.212 mệnh đề). Ngược lại, trên Full-RA (`solve_minimum_ii` → `solve_fixed_ii_with_ra`), cả hai cấu hình `R=4` và `R=10` đều chạm trần 8 GiB OOM ở `70,937s` và `71,499s` (`adapter-result.json` không kịp ghi). Nhờ bổ sung phép đo profiler trực tiếp không sửa mã nguồn trên `cgra`, chúng tôi đã ghi nhận thực tế:
  1. `bit-count1` (`R=4`): đi vào hàm `build_fixed_ii_problem` cũ (`horizon=21`), dựng `1.491.973` mệnh đề mất `2,346s` (chỉ `0,073s` giải SAT trên tổng `2,969s`).
  2. `reverse-bits1` (`R=4`): đi vào `build_fixed_ii_problem` (`horizon=31`), dựng **`6.909.247` mệnh đề** mất **`11,380s`** (chỉ **`0,591s`** giải SAT trên tổng `14,355s`; `1.610,6 MiB`).
  3. `sha-transform1` (`R=4`): vượt ngưỡng `20.000` (`39.200`), đi vào `offset_time_domains`, dựng `3.032.290` mệnh đề ở `II=3` mất `4,690s` (`1,609s` giải SAT, tổng `8,302s`).
  4. `stringsearch1` (`R=4`): **được ghi log trực tiếp ngay tại điểm rẽ nhánh** ở `II = 2`: đã thực sự đi vào `build_fixed_ii_problem` cũ với `legacy_horizon = 58` (tích `58 × 15 × 16 = 13.920 ≤ 20.000`), xác nhận nguyên nhân dẫn tới quá tải bộ nhớ trước ngưỡng OOM 8 GiB. *(Ghi chú: chi tiết pha nội bộ trên `gsm1` và `sha11` tại lúc chạm OOM chưa được tách profiler riêng.)*

![Hình 8. Quy mô công thức SAT và cơ chế gây nghẽn ở ngưỡng 20.000](figures/fig8_scaling_bottleneck.png)

### 7.4. Tại sao chưa thể đưa ra kết luận tăng tốc độ (Speedup) chính thức?

Khái niệm "thuật toán A nhanh gấp X lần thuật toán B" chỉ có ý nghĩa khoa học khi cả hai cùng thực hiện một bài toán tìm kiếm tương đương (hoặc một phép tối ưu thuật toán trên cùng bộ giải và cùng phạm vi chứng minh). Hiện tại:
1. Tác giả dùng `Z3` heuristic KMS chỉ tìm **nghiệm đầu tiên** (không chứng minh vô nghiệm khi sang `II` lớn hơn trong trường hợp quay lui RA, và bỏ qua RA hoàn toàn ở `Lite`).
2. Chúng ta dùng `PySAT Glucose3` để tìm **nghiệm tối ưu toàn cục có chứng minh UNSAT** và thêm vòng lặp `blocking clause` cho `M_abstract`.
Do đó, giữ `runtime_comparable = false` và không báo cáo tỷ lệ `speedup` là quyết định kỷ luật học thuật bắt buộc để tránh kết luận sai lệch.

---

## Chương 8. Kết luận và Định hướng Tiếp theo

### 8.1. Tổng kết đóng góp và vị thế hiện tại

| Hạng mục đánh giá | Tốt hơn tác giả ở đâu? | Tương đương tác giả ở đâu? | Kém hơn tác giả ở đâu? | Chưa đủ bằng chứng / Tạm khóa |
|---|---|---|---|---|
| **Chất lượng lịch trình (`II`)** | Chưa đủ bằng chứng khẳng định thắng vật lý cùng mô hình trên `bit-count1` (`II=3` vs `4` khác hợp đồng `beq` và `M_abstract`). | **5/5 bài Pre-RA** và **`reverse-bits1`, `sha-transform1` Full-RA** (`II=3`; riêng `reverse-bits1` đạt cả điều kiện nhánh cuối `II-1`). | Chưa giải được `stringsearch1` (Full-RA) và `sha11` dưới trần 8 GiB trong khi tác giả giải được ở `II=2` và `II=8`. | `bit-count1` (`II=3` chưa kiểm chứng hợp ngữ vật lý + `beq` cuối); `gsm1` Full-RA (`NOT_RUN`); 44 cấu hình DATE 2023 & `PathSeeker` (`BLOCKED`). |
| **Chứng minh tối ưu & Kiểm định** | Có metadata chứng minh `UNSAT` (như `sha-transform1 II=2`, `gsm1 II=3`) và bộ kiểm chứng chặt mới `strict_ra_validator` (chặn 24/24 mẫu đối kháng). | Tái lập đối chứng xác nhận Original không rò rỉ trạng thái solver khi C3 thất bại (`0/12` sai lệch). | Tác giả không xuất chứng chỉ UNSAT, nhưng 24/24 nghiệm Original vượt qua kiểm định hợp ngữ vật lý đầy đủ (`Kernel` + `LWD`/`SWD`), còn Research `M_abstract` không ép `beq` cuối (12/18 chưa đạt). | Chưa có bộ đánh giá trên một mô hình phần cứng chung (gộp `beq` cuối + đích đơn + hợp ngữ). |
| **Thời gian & RAM** | Đo phân tách pha xác nhận trực tiếp nguyên nhân dựng 6,91M mệnh đề ở `reverse-bits1` và rẽ nhánh legacy trên `stringsearch1 R=4`. | Thời gian ổn định ở `sha-transform1` (~10,5s vs ~7,2s). | Rất chậm ở `gsm1` (896,54s vs 4,37s), tốn RAM lớn ở bài trung bình/lớn (lên tới 1,61 GiB và 5 cấu hình sản xuất OOM 8 GiB). | Chưa đủ điều kiện tính tỷ số speedup chính thức (`runtime_comparable = false`). |

### 8.2. Thứ tự ưu tiên bắt buộc trước khi tối ưu thuật toán (`v2`)

Tuân thủ nguyên tắc kỷ luật khoa học, **tuyệt đối không chuyển sang tối ưu thuật toán cho đến khi khép lại điều kiện hợp lệ của mô hình so sánh chung**, và giữ nguyên nhánh `Stage 4 (120fe154)`:

1. **Ưu tiên 1 (Điều kiện tiên quyết — Chuẩn hóa mô hình vật lý chung):** Tích hợp ràng buộc **lệnh rẽ nhánh `beq` ở chu kỳ cuối `II - 1`** và bài toán cấp phát thanh ghi đích đơn vật lý (`M_isa_general` / kiểm định sinh hợp ngữ) vào một cấu hình đối chứng tách riêng để trả lời dứt khoát câu hỏi: *trên cùng tập ràng buộc vật lý như Original, Research có thực sự giải được `bit-count1` ở `II = 3` hay không?*
2. **Ưu tiên 2 (Phiên bản `v2` tách riêng — Hạ ngưỡng `LEGACY_DOMAIN_PLACEMENTS = 0`):** Khắc phục sự cố `build_fixed_ii_problem` cho `stringsearch1` và `reverse-bits1` Full-RA sau khi ưu tiên 1 hoàn thành.
3. **Ưu tiên 3 (Giải nút thắt bộ nhớ `sha11` và tốc độ `gsm1` ở `v2`):** Thay thế cách dựng danh sách mệnh đề `C3` bậc ba $O(H^3)$ trong Python bằng biến phụ trợ trạng thái sống (`Tseitin`) + truyền trực tiếp tới PySAT và chạy bổ sung `gsm1` Full-RA trên VM `cgra`.
4. **Ưu tiên 4 (Mở rộng chuẩn RAMP/CCF):** Tích hợp các đồ thị chuẩn mới từ kho `CCF / RAMP` sau khi thống nhất hợp đồng chuyển đổi LLVM-IR.
