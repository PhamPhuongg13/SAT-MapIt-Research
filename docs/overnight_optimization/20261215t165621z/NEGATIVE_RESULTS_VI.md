# Kết quả âm và ứng viên bị lấn át

| Ứng viên | Kết luận trên tập đo |
|---|---|
| O1 | `NEGATIVE_RESULT`. Các tập ID sống sót khớp O0, nhưng tiền xử lý và đỉnh cấp phát Python của pha này tăng ở cả ba tải. Với scale_24, tiền xử lý tăng từ 160,35 lên 430,47 ms và tổng thời gian từ 16,070 lên 25,499 s. [Bảng O1/O2](tables/o12_prop_bench.json) |
| O2 | `NEGATIVE_RESULT`. Chỉ mục dùng chung bảo toàn thứ tự mệnh đề trong kiểm thử. Trên scale_24, tiền xử lý lên 569,02 ms, đỉnh cấp phát Python của pha này lên 8,41 MiB so với 2,59 MiB của O0, tổng thời gian 19,788 s. [Bảng O1/O2](tables/o12_prop_bench.json) |
| O3 | `NEGATIVE_RESULT`. Cả A/B/C đều tăng số mệnh đề, biến phụ và đỉnh cấp phát Python trên hai tải. C giảm literal 4,7% và 3,5%. A nhanh hơn O0 trong một lượt sha11 có tracing (5,729 so với 6,699 s), nhưng chậm hơn trên long_pres_16 (1,192 so với 0,681 s). [Bảng O3](tables/o3_range_bench.json) |
| O4 | `DOMINATED` bởi O6 trong phép đo compact. Trên sha11, O4 giảm literal so với O0 nhưng thêm mệnh đề và tăng thời gian từ 10,329 lên 15,878 s. [Bảng compact](tables/o456_compact_bench.json) |
| O5 | `DOMINATED` bởi O6 trong phép đo compact. sha11 mất 18,398 s. O5 giữ bảo toàn theo cặp, còn biến thứ tự thời gian được tái sử dụng trong O6. [Bảng compact](tables/o456_compact_bench.json) |

Ở scale_24, O0/O4/O5 chạm giới hạn 60 s của lượt compact có tracing. O6 hoàn thành ở II 9 trong 11,444 s. So sánh này dùng giới hạn chạy và số liệu của đúng lượt compact. O12/O13 được hoãn theo ngân sách. [Bảng compact](tables/o456_compact_bench.json)
