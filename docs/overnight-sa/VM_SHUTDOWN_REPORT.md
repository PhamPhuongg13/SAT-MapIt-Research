# Tắt VM cgra

- Project: project-91efc1a9-daf9-4db1-89e
- Zone: us-central1-b
- Instance ID: 3830561019432142323
- Kiểm tra workload lần cuối: 2026-12-14T17:39:59Z. Một phiên SSH preflight; không thấy benchmark, supervisor, pytest hoặc Codex đang chạy; systemd báo No jobs running.
- Phương thức: Google Cloud Console → Stop, giữ shutdown thông thường. Trạng thái lần lượt là Stopping và Stopped; nút Start/Resume đã bật. Thời điểm ghi nhận báo cáo: 2026-12-14T17:41:33.999Z.
- Stopped tương ứng trạng thái TERMINATED sau thao tác Stop. `gcloud` trên VM không có Compute authentication scope để đọc trực tiếp trạng thái API.
- Đã lưu registry và kết quả Stage 4 vào GitHub trước khi yêu cầu dừng. Log regression nằm trên đĩa VM. Không có raw trials mới.
- Bằng chứng: [Trang instance](https://console.cloud.google.com/compute/instancesDetail/zones/us-central1-b/instances/cgra?project=project-91efc1a9-daf9-4db1-89e) · [Vòng đời Compute Engine](https://docs.cloud.google.com/compute/docs/instances/instance-lifecycle)
