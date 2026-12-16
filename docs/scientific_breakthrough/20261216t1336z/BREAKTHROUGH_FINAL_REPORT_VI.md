# Báo cáo tổng kết nghiên cứu · BT-WP05

## 1. Trạng thái kế thừa và mốc đối chứng là gì?

BT-WP05 bắt đầu từ `2c397e5b6b62269e80ba8de8e68f8291687df8db` trên `bt/wp05`. O6 là đối chứng cho mô hình CGRA truyền trực tiếp, độ trễ đơn vị và thanh ghi A1 trừu tượng. Wave 1 xác nhận minimum II A1/R4 bằng 8 cho `long_preservation-24` và 9 cho `scale_24` bằng witness kiểm tra độc lập và loại các II thấp hơn ở mức bộ giải. Oracle độc lập hết ngân sách tại 12 trong 15 II thấp của hai fixture. Kết luận giới hạn ở mô hình đã kiểm toán. Stage 6 lịch sử ghi `PARTIAL_COMPLETION`. [Khôi phục trạng thái](STATE_RECOVERY_AND_REMEDIATION_VI.md) · [Dữ liệu lower-II](LOWER_II_EVIDENCE.json)

## 2. Direction A có giải quyết được nút thắt tìm kiếm thời gian không?

Lõi UNSAT của O6 dưới giả định thời gian có thể loại nhiều vector trong một lát cắt. Trên `high_fanout`, MUS giải được II=3 ở cả hai mô hình, còn ablation chặn vector đầy đủ dừng ở II=2 sau hơn 1.800 vector mỗi mô hình. Tối tiểu hóa lõi chiếm khoảng 96% thời gian giải MUS ở ca đó. Trên toàn bộ bảy đầu vào chuẩn Wave 1, MUS giải 8/14 lượt A0/A1, chặn vector đầy đủ 6/14, và O6 12/14. Đây là bằng chứng về tác dụng của lõi trong phân rã, với chi phí tối tiểu hóa đủ lớn để ảnh hưởng thứ hạng. [Direction A](DIRECTION_A_BENDERS_VI.md) · [Số liệu A](results_direction_a.json)

## 3. Direction B giải được high fanout bằng lập luận nào?

Một ghi đè trên PE nguồn giới hạn đồng thời độ trễ đọc của mọi PE kề. Với 23 lá và tối đa bốn PE kề, cận `ceil(23/4)=6` loại cả II=5 của `high_fanout-24`. Xếp lá vào các pha của bốn PE kề đạt cận; các cạnh qua OR. Wave 1 đo A1/R4 cho B ở II=6 sau 0,00124 giây thời gian giải với `tracemalloc`. O6 tìm minimum II chạm giới hạn wall 15 giây. Khi cấp sẵn II=6, O6 trả witness hợp lệ sau 7,206 giây trong probe riêng. Phép dựng chỉ áp dụng cho sao thuần có liên kết khác PE, còn cận ghi đè có phạm vi rộng hơn. [Direction B](DIRECTION_B_HIGH_FANOUT_VI.md) · [Số liệu B](results_direction_b.json)

## 4. Direction C chứng nhận được gì, và có giảm số lượt giải không?

C chứng nhận tiền tố II bất khả thi bằng ResMII, RecMII, sai phân hai phía và sức chứa PE có hướng. Trong phép đo Wave 1, C chứng nhận 480 cặp đầu vào–II và bỏ thêm 0 lượt II mà vòng ngoài O6 thực sự thử. Trên 15 cặp cùng tối ưu đã chứng minh, tổng thời gian tăng 0,9%. C có giá trị như lớp cung cấp chứng chỉ có thể kiểm tra lại. Dữ liệu chưa cho thấy lợi ích hiệu năng khi bọc O6 mặc định. [Direction C](DIRECTION_C_CERTIFIED_BOUNDS_VI.md) · [Số liệu C](results_direction_c.json)

## 5. Bảy tổ hợp có giữ tính đúng đắn và minimum II không?

Cả bảy tổ hợp tương thích trong hợp đồng A0/A1 đã nêu. Có thể lấy max của các cận tiền tố hợp lệ rồi tìm theo thứ tự II, hoặc trả witness sao tại cận đã chứng minh. A sử dụng O6 dưới giả định và giữ trạng thái chưa giải quyết nếu hết ngân sách. C có thể lặp tiền xử lý của O6 và A dư thừa trên nhánh dựng sao. 96 đối chiếu bounded trên bốn đồ thị nhỏ khớp oracle. Mọi witness kiểm thử được xác thực placement và, với A1, cấp phát. Bộ BT cục bộ đạt 351 ca. [Kiến trúc D](DIRECTION_D_UNIFIED_ARCHITECTURE_VI.md) · [Test đối chiếu](../../../tests/minimum_ii/test_bt_direction_d_combined.py)

## 6. So sánh matched địa phương cho thấy gì?

Phép đo gồm 176 lượt trong tiến trình độc lập, watchdog 5 giây mỗi lượt. Bảng tính cả A0 và A1/R4. Mỗi ô có dạng khả thi / hết miền / UNKNOWN / watchdog.

| Cấu hình | Bảy ca chuẩn (14 lượt) | Bốn ca V3 dev/val (8 lượt) |
| --- | ---: | ---: |
| O6 | 12 / 0 / 0 / 2 | 6 / 2 / 0 / 0 |
| O6+A | 6 / 0 / 8 / 0 | 4 / 2 / 2 / 0 |
| O6+B | 14 / 0 / 0 / 0 | 6 / 2 / 0 / 0 |
| O6+C | 12 / 0 / 0 / 2 | 6 / 2 / 0 / 0 |
| O6+A+B | 10 / 0 / 4 / 0 | 6 / 2 / 0 / 0 |
| O6+A+C | 8 / 0 / 6 / 0 | 4 / 2 / 2 / 0 |
| O6+B+C | 14 / 0 / 0 / 0 | 6 / 2 / 0 / 0 |
| O6+A+B+C | 10 / 0 / 4 / 0 | 6 / 2 / 0 / 0 |

Đã kiểm tra lại 130 witness từ JSON. Mọi cặp cùng kết luận khả thi đồng ý về II. Không có cặp khả thi đối nghịch với hết miền trên cùng đầu vào và mô hình. Ở `high_fanout-24`, O6 chạm watchdog ở A0 lẫn A1, còn O6+B chứng nhận II=6 ở cả hai. Thời gian giải O6+B trên ca này lần lượt là 0.000193 giây ở A0 và 0.000247 giây ở A1. Trạng thái hết miền của ca V3 có trần II=1 chỉ bác bỏ II=1. [Kết quả và witness Direction D](results_direction_d.json)

## 7. Chọn finalist nào, và đóng góp khoa học nằm ở đâu?

Chọn **O6 + B** làm finalist duy nhất trong các ứng viên mới. Giữ **O6** làm đối chứng. B có chứng minh cận dựa trên ghi đè, witness đạt cận trên lớp sao thuần và fallback O6 trên đồ thị khác. O6+B và O6+B+C có cùng 20 lượt khả thi và 2 lượt hết miền trên 22 lượt mỗi cấu hình. Thêm A vào B làm mất bốn kết luận trong ngân sách, ở hai fixture `long_preservation-24` và `scale_24` trong cả A0 lẫn A1. O6+B giữ độ bao phủ cao nhất mà chỉ cần thêm một cơ chế. A và C cho phép nghiên cứu riêng về lát cắt và chứng chỉ, nhưng bằng chứng hiện tại chưa đủ để ưu tiên thêm chúng vào finalist. Đóng góp có phạm vi chặt nhất là tìm được minimum II=6 của sao 24 nút bằng một chứng minh sức chứa và phép dựng, trong khi O6 tìm tối ưu bị chặn ở II thấp hơn trong phép đo. D mở đường kiểm thử các cơ chế trong cùng một giao diện mà vẫn giữ ý nghĩa kết luận của từng cơ chế. Một lượt mỗi ô trên máy cục bộ chưa đủ để suy ra tốc độ tổng quát, mức dùng bộ nhớ hay độ ổn định qua kiến trúc. [Direction B](DIRECTION_B_HIGH_FANOUT_VI.md) · [Kiến trúc D](DIRECTION_D_UNIFIED_ARCHITECTURE_VI.md) · [Kết quả matched](results_direction_d.json)

## 8. Cần xác minh gì trước khi mở rộng kết luận?

Chủ sở hữu cần duyệt kế hoạch Linux, cấu hình VM `cgra`, ngân sách và phạm vi dữ liệu. Sau khi cấu hình được chốt trên dev/val, holdout đóng băng chỉ dùng cho đánh giá cuối nếu được duyệt. Những việc còn lại gồm lặp phép đo O6 và O6+B, thu thời gian và RSS, kiểm tra witness và điều tra phiên bản chạy Linux trên bộ hồi quy dự kiến. BT-WP05 chạy cục bộ. Phạm vi benchmark mới gồm ca chuẩn và V3 dev/val. [Kế hoạch Linux](LINUX_VM_BENCHMARK_PLAN_FOR_APPROVAL_VI.md) · [Registry](RESEARCH_REGISTRY_BREAKTHROUGH.csv) · [Checkpoint](CHECKPOINT_BREAKTHROUGH.md)
