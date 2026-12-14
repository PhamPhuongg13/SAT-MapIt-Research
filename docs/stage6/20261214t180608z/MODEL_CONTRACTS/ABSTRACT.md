# Hợp đồng trừu tượng Stage 6

A0 giữ tập nút DFG, các cạnh (nguồn, đích, distance nguyên không âm) và latency đơn vị. Với placement (PE, t) cho mỗi nút, C2 cấm hai nút cùng PE và cùng t mod II. C3 yêu cầu 1 ≤ tᵥ − tᵤ + d·II ≤ II. PE bằng nhau hoặc có liên kết theo chiều nguồn đến đích. Nếu khác PE, đầu ra tại nguồn phải còn trong các pha giữa hai đầu mút. Không dùng routing trung gian. Dịch đồng loạt một thành phần liên thông yếu theo bội II giữ pha và độ trễ cạnh. H ở legacy và miền offset dùng chứng minh hữu hạn Stage 4.

A1 thêm R thanh ghi trên PE theo M_abstract. Khi allocator trả proven infeasible, SAT loại đúng phép đặt đã thử và tiếp tục ở cùng II. Timeout hoặc UNKNOWN giữ trạng thái chưa giải quyết. Các probe A1 đo tại fixed II. B05 chỉ thay cách tính RecMII trước search.

P cần ISA, các toán hạng có thứ tự, hằng, live-in/out, branch, prologue/epilogue và bằng chứng ngữ nghĩa. R, H, T và Q là những phạm vi mở rộng hoặc giảm chứng minh, chưa có thử nghiệm đủ điều kiện production trong đợt này.
