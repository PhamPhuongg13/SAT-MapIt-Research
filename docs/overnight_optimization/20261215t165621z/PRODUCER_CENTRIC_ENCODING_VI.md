# O15–O16 · Khoảng cách ghi kế tiếp và gom theo producer

## Định nghĩa và bảo toàn phép chiếu

Gọi `X[u,p,c,i]` là literal chọn placement của node `u`, trên PE `p`, chu kỳ modulo `c`, và quotient thời gian `i`. Phần topology và thời gian dùng nguyên C3 O5 đã có, nên phần mới chỉ mã hóa preservation.

Với `1 ≤ k < II`, định nghĩa `W[p,c,k]` là không có writer nào trong `k` slot tuần hoàn ngay sau `(p,c)`: `(p,(c+1) mod II), …, (p,(c+k) mod II)`. Mệnh đề `W → ¬writer` cho từng writer và `W ∨ writer₁ ∨ … ∨ writerₙ` buộc `W` đúng chính xác khi toàn bộ prefix rỗng. Nếu không có writer thì `W` là đúng. Một biến được dùng chung cho cùng `(p,c,k)`.

Một cạnh cross-PE từ placement nguồn `x` tới placement đích `y` có độ trễ `δ` cần các slot trung gian không ghi: với mọi `k < δ`, `x ∧ y → W[p,c,k]`. Đây tương đương kiểm tra từng slot trong O6: nếu một writer tồn tại trong prefix, cả O6 lẫn O15 đều loại đúng cặp placement đó. Cạnh cùng PE không cần preservation. `II=1` không có prefix trung gian; wraparound lấy chu kỳ modulo II. Các cạnh song song cùng bộ ba loại trùng không đổi điều kiện; khoảng cách khác nhau vẫn được xét riêng.

O15 phát trực tiếp implication theo từng cặp placement nguồn–đích và dùng chung các `W`. O16 gom các điều kiện đích cho cùng placement producer `x` và độ dài prefix `k` vào `Required[x,k]`. Với mỗi support, phát `x ∧ y → Required[x,k]`; sau đó `Required` cấm từng writer trong prefix đó. Bản kết hợp O15+O16 thay các phủ định writer riêng bằng `Required[x,k] → W[p,c,k]`. Vì vậy một consumer thực sự được chọn luôn kích hoạt nghĩa vụ preservation.

### Hướng implication và tính đúng

Định nghĩa `Required ↔ OR(supports)` là lựa chọn chính tắc, nhưng ở đây hướng ngược `Required → OR(supports)` không cần thiết và sai nếu bị dùng một mình: solver có thể đặt `Required=false` dù support được chọn. Hướng được mã hóa là `support → Required`; O16 nối `Required` tới từng phủ định writer, còn O15+O16 nối nó tới `W`. Cả hai giữ ràng buộc cần thiết. Auxiliaries có thể được mở rộng bằng cách đặt `Required` đúng khi có support (hoặc false nếu không có support); mọi mô hình placement hợp lệ của O0/O6 vì thế vẫn có một mở rộng aux. Mặt khác, mọi mô hình của encoding buộc mỗi support được chọn kéo theo `W`, nên không có placement sai nào được thêm vào. Đây là tương đương phép chiếu lên các literal `X`, dù `Required` không bị ép phải false khi không có support.

## Kiểm thử Tier-0

`tests/minimum_ii/test_overnight_o15_o16.py` đối chiếu toàn bộ tập phép chiếu primary-X với O0 trên II 1–4. Các miền placement thưa, cạnh tự thân/song song, phụ thuộc distance khác nhau, producer nhiều consumer, same-PE consumer và prefix wraparound đều được đưa vào. Một kiểm tra polarity riêng bảo đảm support được chọn không thể để `Required` false; các biến prefix được định nghĩa hai chiều.

## Benchmark

Runner: `tables/run_o15_o16_bench.py`. Nó chạy O0, O6, O15, O16 và O15+O16 trên sha11 A1/R4, `long_pres_16`, `scale_24` và đồ thị high-fanout A1/R4; mỗi dòng chạy trong tiến trình riêng với cap 60 giây.

### Kết quả đo

Các lượt chạy dùng Python 3.15, Glucose3 và input sha11 tại bộ benchmark cục bộ. Thời gian là giây wall-clock cho lượt tìm minimum-II; mỗi biến thể chạy tiến trình riêng. Mọi hàng đều tìm cùng II tối thiểu.

| Ca | II | O0 (s) | O6 (s) | O15 (s) | O16 (s) | O15+O16 (s) |
|---|---:|---:|---:|---:|---:|---:|
| sha11 | 8 | 0,453 | 0,253 | 0,539 | 12,722 | 0,843 |
| long_pres_16 | 6 | 0,051 | 0,023 | 0,065 | 0,343 | 0,090 |
| scale_24 | 9 | 12,577 | 1,188 | 4,190 | timeout (60 s) | 5,945 |
| high_fanout | 3 | 0,046 | 0,005 | 0,006 | 0,007 | 0,006 |

Trong cohort này các biến thể đều giữ II tối thiểu. O15/O16 chậm hơn O6 ở ba ca chính; O16 chạm cap ở `scale_24`. Phần gom `Required` chưa giảm wall time so với O15. Đây là các lượt đơn lẻ, không tracing; số liệu mô tả chứ chưa đủ để kết luận về độ ổn định hiệu năng. Chi tiết đầu vào và kết quả máy đọc được lưu trong `tables/o15_o16_bench.json`.
