# BT-WP02 · Phân rã chính xác bằng xung đột

Mã nền `8c0a7d9d5413c94923a905285be4183356a4a37e`, nhánh `bt/wp02`. A0 kiểm tra ánh xạ trước cấp phát thanh ghi. A1 còn yêu cầu cấp phát thanh ghi tuần hoàn theo mô hình `M_abstract`.

## 1. Tổng quan tài liệu

- Hooker phân bổ công việc bằng MILP, lập lịch bằng CP rồi suy ra các lát cắt logic từ bài toán con. BT-WP02 dùng cùng nguyên lý suy diễn nhưng đặt quyết định thời gian trong SAT master và dùng tính bất khả thi của ánh xạ làm căn cứ sinh mệnh đề. [Hooker, Operations Research 55(3), 2007](https://doi.org/10.1287/opre.1060.0371)
- DPLL(T) giao các tổ hợp literal cho bộ giải lý thuyết, chẳng hạn bộ kiểm tra chu trình âm cho difference logic. Ở đây hệ hiệu nguyên được giải để thu miền hữu hạn và mã hóa tiếp thành CNF. Phần đóng vai trò sinh lemma theo giả định là bộ giải không gian O6, có thêm các lát cắt RA đã chứng nhận. [Nieuwenhuis và Oliveras, CAV 2005](https://doi.org/10.1007/11513988_33)
- Mono-MapIt tách SMT lập lịch khỏi tìm monomorphism không gian và đưa các điều kiện về tài nguyên, kết nối vào mô hình thời gian. BT-WP02 giữ phần kiểm tra đầy đủ O6 và phản hồi xung đột về master, kể cả xung đột phụ thuộc vào bảo toàn giá trị hoặc thanh ghi. SAT-MapIt là một mốc so sánh cho cách dùng trực tiếp lịch và mô hình kiến trúc để xây công thức ánh xạ SAT. [Mono-MapIt, DATE 2025](https://doi.org/10.23919/DATE64628.2025.10992940), [SAT-MapIt](https://arxiv.org/abs/2512.02884)

## 2. Nút thắt của tìm kiếm thời gian hiện tại

Với cạnh `(u,v,d)` và khoảng khởi tạo `I`, đặt độ trễ `Δ = t_v − t_u + dI`. Điều kiện `1 ≤ Δ ≤ I` tương đương hai bất đẳng thức hiệu `t_v − t_u ≤ (1−d)I` và `t_u − t_v ≤ dI−1`. Cả hai chỉ ràng buộc thời gian. Sức chứa theo pha, liên kết PE, việc giữ giá trị khi ghi đè OR và tô màu thanh ghi cần quyết định không gian.

Trong `src/cgra_exact_search_marathon.py`, mỗi vector thời gian bị bác bỏ sinh một mệnh đề độ rộng `n` và thường dẫn đến dựng lại công thức O6. Nếu xung đột do một tập nút `S` quyết định, một lát cắt trên `S` có thể loại tới `∏_{v∉S}|D_v|` cách hoàn chỉnh trước khi tính đến các ràng buộc khác. Chặn vector đầy đủ loại đúng một vector. Tổng số ứng viên trước lọc có thể lên tới `∏_v |D_v|`. Chi phí lặp lại bao gồm tạo mệnh đề, giải SAT và các lần kiểm tra RA.

- `high_fanout` có một nguồn và 11 đích. Ở một pha, ngay cả khi còn đủ PE toàn cục, các đích đồng thời của nguồn chỉ có thể dùng PE nguồn hoặc các láng giềng đi ra. Mọi quyết định thời gian ở ngoài tập đích gây quá tải đó có thể thay đổi mà xung đột vẫn tồn tại.
- `scale_24` đồng thời có cạnh phụ thuộc, cạnh tranh khe PE/pha và ràng buộc giữ giá trị. Kiểm tra đủ sức chứa tổng cộng hoặc từng cặp thời gian vẫn có thể để lọt nhiều lịch cùng vi phạm một mẫu ghi đè.
- `dense_dependency` tăng số ràng buộc giữ giá trị và số cạnh cần mã hóa trong mỗi lần dựng O6. Miền thời gian chặt hơn nhờ các cạnh dày có thể giúp master, trong khi chi phí dựng và chứng minh UNSAT không gian vẫn cao.

Dữ liệu lịch sử ghi `UNKNOWN` cho `high_fanout`, `scale_24` và `dense_dependency-64/-96`; `dense_dependency-128` bị watchdog ngắt. Cấu hình lịch sử cho phép bốn phép kiểm tra thời gian và ngân sách thời gian 2 giây mỗi II. Các bản ghi cho thấy tình trạng hết ngân sách, còn ba cơ chế trên là phân tích từ công thức và cấu trúc bài toán. Dữ liệu lịch sử dùng môi trường và ngân sách khác thí nghiệm ở mục 6. [Bảng chiến dịch](../../official_experimental_campaign/20261216t0443z/MATCHED_BENCHMARK_RESULTS.csv)

## 3. Thiết kế ứng viên

Mỗi II dùng một master với literal one-hot `x(v,t)` cho thời gian tuyệt đối thuộc miền hiệu nguyên đã rút gọn. Pha là `(t−H) mod I` trong biểu diễn gập với horizon `H`. Hoàn nguyên thời gian cho ra pha vật lý `t mod I`. Các cung hiệu dư thừa được bỏ nếu đường đi qua cung còn lại đã suy ra được bất đẳng thức tương ứng.

Bài toán con giữ một bộ giải SAT gia tăng với C1, C2 và C3 của O6. Mỗi selector `a(v,t)` kéo theo tuyển các literal đặt nút `v` ở thời điểm `t`. C1 chọn đúng một vị trí nên khi selector được giả định, thời gian và pha của nút được cố định. ID selector và biến phụ O6 thuộc các khoảng riêng. Khi SAT, bộ giải giải mã và kiểm tra ánh xạ, rồi gọi RA trong A1. Khi RA chứng minh không tô màu được, lát cắt không gian giữ các producer, consumer và phép ghi đè cần để tái lập giao thoa trên PE thất bại. Nếu hàm lát cắt chỉ có chứng cứ cho toàn bộ ánh xạ PE–thời gian, nó loại đúng ánh xạ đó trong bài toán con.

Khi UNSAT, Glucose trả lõi trên selector. Xóa thử từng literal và giữ việc xóa khi lần giải tiếp tục trả UNSAT. Nếu Glucose thiếu lõi, giải lại với tập giả định rỗng để xác nhận mâu thuẫn vô điều kiện. Lõi cuối được đổi về mệnh đề phủ định tương ứng trong master. Bộ giải không gian giữ các mệnh đề đã học và lát cắt RA giữa các lần đổi giả định.

## 4. Tính đúng và tính đầy đủ

**Miền.** Nếu có ánh xạ hợp lệ, dịch toàn cục để thời gian nhỏ nhất của thành phần chuẩn bằng 0. Có thể dịch các thành phần còn lại theo bội của `I` để cực tiểu của mỗi thành phần thuộc `[0,I−1]`. Các phép dịch giữ pha, độ trễ cạnh và giao thoa thanh ghi tuần hoàn. Miền của `tight_offset_time_domains` bao phủ các biểu diễn đó. RecMII và ResMII là cận dưới cần thiết. Chu trình âm bác bỏ hệ bất đẳng thức ở II đang xét.

**Lát cắt.** Gọi `F` là C1–C3 cùng các lát cắt RA hợp lệ đã thêm. Nếu `F ∧ ∧C` UNSAT với lõi selector `C`, mọi lịch chứa `C` đều không có nghiệm không gian thỏa `F`. Do đó master có thể thêm `∨_{a∈C} ¬x_a`. Khi bỏ một literal làm công thức SAT, việc bỏ thêm các giả định khác cũng giữ SAT. Một lượt xóa thử cho lõi tối tiểu theo bao hàm. Lõi rỗng chứng minh UNSAT cho toàn bộ II. Mỗi lát cắt RA giữ đủ literal để tái tạo các khoảng sống và cạnh giao thoa bất khả tô màu, hoặc cấm riêng ánh xạ đã bị chứng minh bất khả thi. Vì vậy việc chiếu lõi từ `F` vẫn an toàn đối với nghiệm A1.

**Dừng và minimum-II.** Mỗi lát cắt loại ít nhất ứng viên vừa xét. Cả hai không gian hữu hạn nên nếu đủ thời gian, mỗi II kết thúc bằng chứng thực khả thi hoặc chứng minh loại trừ. II được xét tăng dần. Kết quả khả thi đầu tiên là minimum-II trong khoảng yêu cầu. `SEARCH_LIMIT_REACHED` biểu thị cạn khoảng đã chứng minh. Hết ngân sách hoặc RA chưa quyết định trả `UNKNOWN` cùng `unresolved_ii`; chương trình dừng tại II đó.

## 5. Cài đặt và kiểm thử

API `solve_benders_min_ii` tái sử dụng mã miền difference-logic, bộ mã hóa master của marathon, O6 và bộ cấp phát đã kiểm chứng. Ngân sách wall bao phủ toàn lần tìm kiếm. SAT nhận ngắt theo deadline; các đoạn dựng miền/CNF và RA kiểm tra thời gian tại điểm kiểm soát. Vì các lời gọi native, dựng miền và tô màu không đều có cơ chế hủy tức thời, độ trễ trả về có thể vượt deadline. Sau deadline kết quả là `UNKNOWN`.

Bộ test cố định seed `20261216`, gồm 5 ca đối kháng và 32 đồ thị ngẫu nhiên, mỗi đồ thị chạy A0 và A1. Có 74 đối chiếu với oracle vét cạn, 0 sai lệch, với cận trên II = 4. Các nghiệm qua `strict_ra_validator.validate_abstract_placement`; nghiệm A1 còn qua `stage6_validator.check_allocation` để dựng lại các khoảng sống, giao thoa, màu và kênh truyền. Các test riêng kiểm tra lõi tối tiểu theo từng phép xóa, lát cắt không gian ngắn hơn vector thời gian, lát cắt RA, timeout wall và timeout RA.

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python \
  -m pytest -q -p no:cacheprovider tests/minimum_ii/test_bt_direction_a_benders.py
```

## 6. So sánh thực nghiệm với O6

Chạy tuần tự trên máy cục bộ, mỗi cấu hình một tiến trình độc lập, mỗi ô một lần chạy và `PYTHONHASHSEED=0`. Bảy JSON thuộc thư mục inputs của chiến dịch chính thức. Mỗi input cung cấp trần II và số thanh ghi cho A1. Baseline dùng `solve_compact_min_ii(..., variant="O6")` với cấu hình lọc và phá đối xứng mặc định. RA có ngân sách 5 giây; Benders có ngân sách wall 10 giây. Watchdog 11 giây cho cả ba biến thể bao gồm khởi tạo tiến trình, nhập mô-đun và kiểm chứng. Mọi nghiệm thành công được kiểm tra bằng cùng validator như mục 5. [Kết quả và SHA-256 đầu vào](results_direction_a.json)

Trong JSON, `solve_seconds` đo phần gọi bộ giải; `worker_wall_seconds` đo toàn tiến trình. Benders tách thời gian dựng/giải master, dựng/giải và giải mã O6, trích và tối tiểu hóa lõi, và cấp phát/lát cắt RA. Baseline không có master hoặc tối tiểu hóa lõi thời gian; mục spatial của baseline là thời gian toàn bộ ngoài RA, gồm cả tiền xử lý. Nếu watchdog ngắt worker, hàng đó chỉ có thời gian toàn tiến trình.

Mỗi ô ghi II và thời gian giải tính bằng giây. Với `U@k`, II đầu tiên chưa quyết định là `k`. `WD` là timeout của watchdog, với thời gian toàn tiến trình.

| Input | O6 A0 | MUS A0 | Full A0 | O6 A1 | MUS A1 | Full A1 |
|---|---:|---:|---:|---:|---:|---:|
| `high_fanout-24` | WD / 11.005 | WD / 11.006 | U@2 / 10.004 | WD / 11.005 | U@3 / 10.393 | U@2 / 10.001 |
| `high_fanout` | 3 / 0.005 | 3 / 7.737 | U@2 / 10.004 | 3 / 0.005 | 3 / 7.802 | U@2 / 10.004 |
| `long_pres_16` | 6 / 0.027 | 6 / 0.022 | 6 / 0.022 | 6 / 0.025 | 6 / 0.022 | 6 / 0.022 |
| `long_preservation-24` | 8 / 2.298 | U@2 / 10.010 | U@2 / 10.013 | 8 / 2.209 | U@2 / 10.021 | U@2 / 10.037 |
| `scale_24` | 9 / 1.375 | U@9 / 10.015 | U@5 / 10.001 | 9 / 1.371 | U@9 / 10.012 | U@5 / 10.001 |
| `sha11` | 8 / 0.270 | 8 / 0.284 | 8 / 0.291 | 8 / 0.269 | 8 / 0.277 | 8 / 0.278 |
| `sparse_recurrence-24` | 24 / 0.004 | 24 / 0.009 | 24 / 0.009 | 24 / 0.005 | 24 / 0.015 | 24 / 0.009 |

O6 xác nhận 12/14 lượt A0/A1, MUS 8/14 và full 6/14. Các phương pháp đồng ý về II trên mọi lượt cùng trả nghiệm. O6 giải cả hai mô hình của `long_preservation-24` và `scale_24` trong ngân sách, còn hai biến thể Benders dừng với `UNKNOWN`. Cả ba biến thể chưa giải được `high_fanout-24`.

## 7. Ablation

Ablation `full` chọn đúng vector selector hiện tại làm lát cắt sau mỗi lần UNSAT. Nó giữ cùng miền, O6 gia tăng và lát cắt RA như `mus`, qua đó cô lập tác động của việc thu nhỏ mệnh đề thời gian. Kiểm chứng độc lập vẫn chạy cho mọi nghiệm. Các histogram `raw_core_sizes` và `nogood_sizes` chỉ đếm các lần học hoàn tất; chi phí dở dang vẫn được cộng vào thời gian của pha tương ứng nếu worker trả kết quả.

- `high_fanout` là ca cải thiện rõ giữa hai biến thể Benders. Trong mỗi mô hình, MUS học 10 lát cắt độ rộng 5 và 2 lát cắt rỗng rồi trả II = 3. Full đã chặn hơn 1.800 vector độ rộng 12 mà vẫn dừng tại II = 2. Tổng thời gian tối tiểu hóa lõi chiếm khoảng 96% thời gian giải MUS ở ca này. O6 xác nhận II = 3 sau khoảng 5 ms thời gian giải.
- Ở `scale_24`, MUS chứng minh loại được các II thấp hơn và tiến đến II = 9, trong khi full dừng ở II = 5. Cả hai lượt MUS dành khoảng 9,1 giây để xử lý lõi. Ở `long_preservation-24` chi phí lõi cũng chiếm phần lớn ngân sách và cả hai biến thể đều dừng tại II = 2.
- Các lượt Benders A1 trả nghiệm ở bộ bảy input không cần học lát cắt RA. Tác dụng của lát cắt RA được kiểm tra bằng ca đối kháng trong test, nơi cấu hình 0 thanh ghi làm các ánh xạ O6 thất bại.

## 8. Giới hạn và đóng góp

MUS tối tiểu theo bao hàm có thể gồm toàn bộ giả định nếu mọi quyết định đều cần cho chứng minh. Quá trình xóa thử có thể gọi SAT một lần cho mỗi literal lõi. Công thức O6 cũng phải bao phủ mọi thời điểm thay vì chỉ một lịch. Phép chiếu qua thời gian tuyệt đối có thể bỏ lỡ một bất biến mạnh hơn theo pha hoặc theo độ trễ tương đối. Bảy input, mỗi cấu hình một lần, chỉ cho phép so sánh có kiểm soát trong ngân sách của lần chạy này. Các ca holdout `dense_dependency` được dùng để phân tích lịch sử; chúng nằm ngoài bộ bảy input đo mới. A1 ở đây là mô hình thanh ghi trừu tượng tuần hoàn.

Đóng góp của gói là kết hợp miền thời gian hữu hạn của CGRA, trình mã hóa O6 gia tăng, lát cắt RA và MUS thời gian trong cùng một phép tìm II có chứng minh. LBBD, SAT assumptions, MUS và tách không gian–thời gian đều có tiền lệ. Bằng chứng cho mỗi lát cắt dựa trên trạng thái UNSAT của bộ giải được kiểm tra bằng các phép giải lại khi tối tiểu hóa; benchmark không xuất chứng thư DRAT độc lập cho từng lát cắt.
