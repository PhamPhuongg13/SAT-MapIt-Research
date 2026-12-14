# Tái lập chẩn đoán

Baseline V1 là `e35462f9ba4d458ac224666489dc3434b60a2dec`. Mốc tích hợp tài liệu là `ea3a2170929dbcc556d63525ec7ca5ada1b9a5df`. B05 là `0007360774b13d4d9da9f976f0dccb7c1338b6a9`. D11/D12 là `19d83907cb750d9408d7e47156f78c19bea0b8cd`. Dùng Python và package versions trong raw/local-pip-freeze.txt. Các lệnh dưới chạy từ repo bằng Python đã kích hoạt venv. Đặt đường dẫn Original ở đúng pin `4c2b09452f6cfccd708449da9a2630a39fd32833`.

```sh
campaign=docs/stage6/20261214t180608z
PYTHONPATH=. python "$campaign/scripts/c3_pilot.py" "$ORIGINAL" bit-count1 support
PYTHONPATH=. python "$campaign/scripts/domain_probe.py" "$ORIGINAL" bit-count1 offset
PYTHONPATH=. python "$campaign/scripts/b05_pilot.py" "$ORIGINAL" /tmp/b05-fresh.csv
PYTHONPATH=. python "$campaign/reviews/b05_independent_oracle.py"
PYTHONPATH=".:$campaign/scripts" python "$campaign/reviews/d12_independent_oracle.py"
python docs/overnight/independent_review/remediation/recheck_asm_binding.py --benchmark-dir "$ORIGINAL/benchmarks/BitCount"
```

Fixture ASM trả 1 khi ít nhất một mutation lọt qua. Với pytest, đặt SAT_MAPIT_OFFICIAL_DIR là checkout Original riêng ở `82c30993b087fb1b836f7e5d485bcc6db04b6fe7` và SAT_MAPIT_LITE_DIR ở Lite `65f042e4f1e8cf488b366cbc58a5daeea9a308f4`, rồi chạy `python -m pytest -q -p no:cacheprovider tests`. Source input của B05 pilot gồm node/edge phần kernel với latency đã kiểm. Số nanosecond được ghi trực tiếp bằng perf_counter_ns.
