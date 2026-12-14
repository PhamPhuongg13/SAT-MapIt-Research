# Xác minh trạng thái VM cgra

**VM đã tắt. Compute Engine trả TERMINATED.**

- Instance ID 3830561019432142323, project project-91efc1a9-daf9-4db1-89e, zone us-central1-b.
- Đợt Stage 6 này không gửi yêu cầu start hoặc stop. API ghi lần stop trước là 17:41:06 UTC ngày 14/12, tương ứng 00:41:06 ICT ngày 15/12.
- Trạng thái được đọc lại ngay trước khi chốt. [Bản phản hồi API](raw/vm-status.json) và [giờ xác minh UTC](raw/vm-status-checked-utc.txt).
- Lệnh kiểm chứng `gcloud compute instances describe cgra --project=project-91efc1a9-daf9-4db1-89e --zone=us-central1-b --format=json(id,name,status,lastStopTimestamp,lastStartTimestamp)`.
- Dữ liệu Stage 6 nằm trong thư mục của báo cáo trên nhánh chiến dịch. [SHA256SUMS](SHA256SUMS).
