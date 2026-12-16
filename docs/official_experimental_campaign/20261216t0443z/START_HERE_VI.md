# Bắt đầu — campaign EXP-WP03

1. Xác nhận checkout đúng commit đã ghim và nhánh `exp/wp03`.
2. Xác minh SHA-256 của 7 JSON trong `inputs/` theo `EXPERIMENT_INPUT_MANIFEST.json`; không sửa các payload này.
3. Chạy `python scripts/official_campaign_vm_runner.py --campaign-dir docs/official_experimental_campaign/20261216t0443z --phase env` trên VM Linux để ghi môi trường và trạng thái cô lập.
4. Chạy regression trước; xem `EXPERIMENT_FAILURE_LEDGER.csv` và kiểm tra toàn bộ witness trước khi chạy `main`.
5. Chỉ chạy holdout sau khi ma trận cấu hình và phân tích dev/val đã được khóa. Dùng `--phase holdout` đúng một lần.

Lệnh kiểm tra kế hoạch không chạy solver:

```sh
python scripts/official_campaign_vm_runner.py --dry-run --phase all
```

Lệnh chạy chính với lease 105 phút:

```sh
python scripts/official_campaign_vm_runner.py --campaign-dir docs/official_experimental_campaign/20261216t0443z --phase main --lease-minutes 105
```

Đọc `OFFICIAL_EXPERIMENT_PROTOCOL_VI.md` trước khi diễn giải số liệu. Nếu lease hết giữa chừng, runner dừng sau trial hiện tại và giữ lại log để tiếp tục/đối chiếu; không tính trial chưa chạy là kết quả.
