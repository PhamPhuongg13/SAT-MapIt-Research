# Báo cáo tổng quát hóa ánh xạ

Đã chạy B3-P trên `scale_24`, `long_preservation-24`, `high_fanout-24`, `sparse_recurrence-24`, cùng họ hub-chain, multi-hub, shared-consumer, high-fanout SCC và register-pressure. Mỗi đồ thị được chạy lần nữa sau remap node ID và đảo thứ tự cạnh. Cả 18 lời gọi constructive-only (fallback tắt) dừng tại II=1 với `UNKNOWN`; chúng không phải minimum-II end-to-end sweeps vì wrapper dừng khi gặp II chưa phân định. Đây không phải bằng chứng bất khả thi và không có witness nào để xác thực.

Bản kiểm tra `near_star-24` và cạnh nối thêm cũng trả `UNKNOWN` ở R=0/R=4, II=5. Sáu kernel tác giả được chấp nhận qua bộ đọc strict tạo được witness R=4 đã kiểm tra độc lập; bốn trong sáu kết quả dùng O6 same-II fallback. `isqrt321` bị validator từ chối do duplicate ordered edge pair.

Probe độc lập lịch sử được cung cấp có 13 accepted R=4 cases trong 18 case, trong đó register-pressure tìm witness ở II=4 sau lower bound II=2. Năm archive cases chưa giải quyết trong budget. Những kết quả này không thuộc B3-P hiện tại. Xem `results_b3p.json` để biết từng số đo, validator counts và ca unresolved.

Đã chạy O6 frozen/O6+B trong worker subprocess với 0,65 giây budget và hard timeout 1,3 giây, tách riêng fixed-II với end-to-end. Trong 29 minimum-II trials mỗi phương pháp, B3-P/O6/O6+B có 12/15/16 witness được xác thực; 13/2/2 status UNKNOWN hoặc SEARCH_LIMIT_REACHED; và 4/12/11 outer timeouts. Trong 13 fixed-II trials, có 11/11/13 witness được xác thực và 2/2/0 timeouts. Kết quả từng họ, hoán vị, II và validator counts nằm trong JSON.
