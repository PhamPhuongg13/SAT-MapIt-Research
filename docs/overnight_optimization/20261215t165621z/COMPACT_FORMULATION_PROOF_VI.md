# Chứng minh công thức compact O4/O5/O6

## Mô hình và mệnh đề cần chứng minh

Cố định II. C1 chọn đúng một literal placement hợp lệ `X[u,p,c,i]` cho mỗi thao tác; C2 giới hạn mỗi slot tuần hoàn `(p,c)` ở tối đa một thao tác. Thời gian mở cuộn là `t = c − (i+1)II`. Với cạnh có hướng `e=(u,v,d)`, đặt `Δ=t_v−t_u+d·II`. C3 của O0 đòi hỏi PE đích là PE nguồn hoặc láng giềng đi ra, `1 ≤ Δ ≤ II`, và với truyền khác PE không có writer trên PE nguồn ở các bước `1 ≤ s < Δ`. Ta chứng minh mỗi công thức compact có cùng tập phép gán khi chiếu lên X.

## O4 · PE và thời điểm bằng nhau

Với mỗi nhóm X có cùng PE hoặc cùng giờ, định nghĩa biến kênh `A ↔ OR(X trong nhóm)` bằng `¬A ∨ X₁ ∨ … ∨ Xₙ` và `¬Xⱼ ∨ A` cho từng X. C1 buộc hai kênh cùng phản ánh một placement. Với mỗi PE nguồn, yêu cầu OR các PE đích hợp lệ. Với mỗi giờ nguồn `k`, yêu cầu OR các giờ đích trong `[k+1−d·II, k+II−d·II]`. OR rỗng cho mệnh đề cấm giá trị nguồn. Hai điều kiện ghép lại chính xác vì cùng một X đích xác định cả PE lẫn giờ. Giữ nguyên guard bảo toàn theo cặp và occupancy dùng chung của O0. Mỗi X hợp lệ mở rộng bằng cách gán kênh theo X. Chiếu ngược từ mô hình SAT cho đúng topology, timing và bảo toàn.

## O5 · Ngưỡng thời gian

Trên các giờ khả dụng `k₁<…<kₘ`, đặt `T[u,k]=[t_u≥k]`. Dùng `T[u,kⱼ₊₁] ⇒ T[u,kⱼ]`. X tại `kⱼ` buộc ngưỡng tại `kⱼ` đúng và ngưỡng kế tiếp sai nếu tồn tại. Suy ra mọi ngưỡng lấy đúng giá trị. Truy vấn giữa hai giờ dùng giờ khả dụng tiếp theo; truy vấn dưới miền hoặc trên miền tương ứng là hằng đúng hoặc sai. Nếu miền X rỗng, C1 đã bác bỏ II.

- Với mỗi giờ nguồn `k`, thêm `T[u,k] ⇒ T[v,k+1−d·II]`. Tại `k=t_u`, suy ra `Δ≥1`.
- Với mỗi giờ đích `k`, thêm `T[v,k] ⇒ T[u,k+d·II−II]`. Tại `k=t_v`, suy ra `Δ≤II`.
- Nếu cửa sổ đúng, mọi tiền đề đúng đều có `k` không lớn hơn giờ đã chọn. Tính đơn điệu của ngưỡng bảo đảm các hệ quả tương ứng. Topology và bảo toàn theo cặp giữ như O4.

## O6 · Bảo toàn bằng ngưỡng

Với X nguồn tại PE `p`, cycle `c`, giờ `t_u`, xét slot `(p,(c+s) mod II)` cho từng `s=1,…,II−1`. Thêm mệnh đề
`¬X_src ∨ PE[v,p] ∨ ¬T[v,t_u+s+1−d·II] ∨ ¬OCC[p,(c+s) mod II]`.
PE ngoài miền được hiểu là sai. Điều kiện ngưỡng tương đương `Δ ≥ s+1`, hay `s<Δ` vì thời gian nguyên. Slot rỗng bỏ qua; slot một writer dùng chính X của writer; nhiều writer dùng biến OCC với từng `writer ⇒ OCC`.

Nếu mô hình vi phạm bảo toàn O0 thì có X nguồn, đích khác PE, ngưỡng đúng và writer ở slot bị cấm. Writer buộc occupancy đúng, làm mệnh đề sai. Ngược lại, mỗi placement hợp lệ của O0 mở rộng bằng các kênh chính xác và `OCC=OR(writers)`. Mệnh đề O6 chỉ có thể sai khi chính một writer như vậy tồn tại. Writer ở endpoint không bị chặn bởi guard này. Nguồn nằm ở bước 0 và đích khác PE. Với II=1, dãy bước rỗng. Với cạnh tự thân, đích cùng PE. Cạnh song song có khoảng cách khác nhau giữ các ngưỡng riêng.

## Mã giả

```text
emit C1 and C2
cursor ← max(cursor_after_C1_C2, max_primary_id + 1)
channel PE from legal X
if variant == O4: channel equality times from legal X
else: channel monotone thresholds from legal X
for each distinct directed (u, v, d):
    emit directed PE supports
    emit equality-window supports (O4) or two threshold bounds (O5/O6)
    if variant is O4 or O5:
        emit eager pair preservation
    else:
        for each legal X_src and step s in 1 .. II-1:
            slot ← (p_src, (c_src+s) mod II)
            if slot has writers:
                use singleton writer or shared OCC with writer implications
                emit preservation guard
```

## Ví dụ có vòng modulo

II=4, nguồn ở PE A với `t_u=3`, đích ở láng giềng B với `t_v=2`, cạnh có `d=1`. Khi đó `Δ=3`. O4 đòi `t_v∈[0,3]`; O5 cho cùng cửa sổ. O6 cấm writer trên A ở cycle 0 và 1. Tại `s=3`, ngưỡng là `T[v,3]`, sai vì `t_v=2`. Nếu đích ở A, literal kênh PE làm guard đúng và quy tắc bảo toàn khác PE không áp dụng. Các giờ trong ví dụ có thể tịnh tiến cùng nhau theo bội số II.

## Hệ quả và đối chiếu

Tập X hợp lệ tại mỗi II trùng nhau, nên với cùng điều kiện cấp phát thanh ghi, tập II khả thi và II tối thiểu cũng trùng. Thứ tự mô hình SAT, số lần cấp phát và kết quả dưới giới hạn thời gian có thể khác. Dossier ghi 115 kiểm thử O4/O5/O6, gồm liệt kê phép chiếu X và đối chiếu bộ kiểm tra thời gian tuyệt đối; review Wave 1 ghi 117 kiểm thử mục tiêu và 0 phát hiện correctness. [Dossier compact](dossiers/O4_O5_O6.md) · [Review Wave 1](dossiers/C11_WAVE1_REVIEW.md)
