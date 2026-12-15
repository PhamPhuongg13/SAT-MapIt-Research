# Batch production dự thảo

A1 exact minimum-II dùng torus 4×4 và R ∈ {4,10}. Sáu DFG và bốn biến thể V1, offset, support và offset+support. A0 dùng offset làm miền chung cho V1, forbidden-pair, support và adaptive C3. Cùng solver g3, II cap, seed và chính sách chứng minh. Phải ghim đúng dataset, runner, adapter và validator.

Mỗi block chạy tuần tự và luân phiên thứ tự cố định. Một lượt làm screening, ít nhất ba matched rounds làm xác nhận. Đặt cap wall chung sau pilot, trước khi seal. Cap 8 GiB, swap 0, 64 pids, CPU affinity một CPU. Ghi số biến, mệnh đề, literal, solver propagations/conflicts, wall cùng scope và peak bộ nhớ cấp cgroup. Giữ timeout và OOM trong mẫu số, không biến censored thành speedup.

Với block đủ bốn lượt, y = log₂ thời gian hoặc log₂ bộ nhớ. Hiệu ứng offset tại V1 C3 là y10−y00. Hiệu ứng support tại domain mặc định là y01−y00. Tương tác là y11−y10−y01+y00. Báo thêm hiệu ứng có điều kiện theo domain hoặc encoder. Các ca thiếu hoặc không hợp lệ phải được ghi rõ.

B05, C06/C07 và tổ hợp tiếp theo sử dụng các ablation riêng. Batch này chưa sealed. Cần exact-SHA Linux replay, review adapter/witness, release đủ hash, watchdog giới hạn rõ và quyền dừng đúng instance.
