# Báo cáo tổng quát hóa ánh xạ B3-P

B3-P được viết để nhận node ID tùy ý, cạnh có distance nguyên không âm, topology directed qua bảng `connections`, và tùy chọn giới hạn thanh ghi. Tìm kiếm sắp xếp động theo số láng giềng đã gán, duyệt PE trước rồi phase, và chỉ kết luận khả thi khi witness vượt qua kiểm tra lịch. ID nút không bị giả định liên tục hoặc bắt đầu từ 0.

Kiểm tra bao đóng trên cạnh đã gán cho phép phát hiện mâu thuẫn thời gian sớm; potential DSU kiểm tra nhất quán lift khi đóng chu trình. Slot dùng phase modulo II nên thành phần disconnected được căn chỉnh khi nối vào nhánh hiện tại. Các phép thử hiện tại bao gồm ID rời rạc, topology có hướng, đồ thị disconnected, recurrence nhiều distance trong mẫu, PE isolated và hết hạn deadline.

Các họ hub-chain, multi-hub, shared-consumer, SCC, connected near-star và các hoán vị node/edge chưa chạy do không có manifest/input B3 được nêu trong yêu cầu. Các thuộc tính thời gian/hiệu năng trên những họ này vẫn là giả thuyết nghiên cứu, chưa phải kết quả.
