# Từ điển dữ liệu

- `EXPERIMENT_REGISTRY.csv` có một hàng mỗi mã. Các bộ đếm production không tính local. Trống trong planned biểu thị chưa đóng băng ma trận cho ứng viên.
- `raw_trials.csv/jsonl` ghi 15 lần chạy fixed-II trên Mac. EXITED mô tả tiến trình, không đồng nghĩa nghiệm hợp lệ. TIMEOUT không mang thông tin SAT/UNSAT.
- `raw/b05-bound-local.csv` ghi từng phép đo RecMII theo thứ tự ghép cặp, đơn vị ns. `comparison_runtime.csv` dùng µs cho trung vị và IQR, quartile nội suy inclusive.
- `comparison_ii.csv` giữ II cố định. Ô minimum_ii trống vì các probe không chạy proof search cho II tối thiểu.
- `phase_metrics.csv` dùng giây. RSS ở báo cáo chẩn đoán Mac tính bằng byte.
- `witness_validation.csv` ghi oracle A0 trên witness trả về. Blank là không có witness để chấm.
- `COMPARABILITY_MATRIX.csv` ghi điều kiện diễn giải theo cohort.
- `raw/historical_index_check.csv` đối chiếu file với index Stage 5, dùng hash lịch sử khi có.
