# Audit nguồn nghiên cứu

Checkpoint nghiên cứu `cc016549128d23517f533ad74268f087105d1b3b` là `origin/main` khi bắt đầu. Checkout ban đầu ở `c8f33507d3b45d12390f8e89620b85dea0c3c08e`. So sánh hai commit cho sáu tệp báo cáo/hình Stage 1–3 thay đổi, phần source và tests giống nhau. Stage 4 dùng worktree trên checkpoint, cô lập thay đổi local ở `src/cgra_original.py` và PDF chưa track. Đọc báo cáo/đặc tả Stage 1–3 và `src/register_allocator.py` tại checkpoint.

Paper đối chiếu bản arXiv v2 §3.3 (Eq. 2), §4.1 (ASAP/ALAP/MS/KMS), §4.2 (SAT register-oblivious), §4.3 (post-SAT graph coloring), và §5.5. Landing page DOI không mở được qua web tool. Bản HTML arXiv có toàn văn các đoạn đã dùng. [Paper §4.3](https://arxiv.org/html/2402.12834v2#S4.SS3).

Official source đã đọc từ clone tại `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`. Line refs dưới đây đều thuộc commit này.

| File / function | Actual behavior | Điều kiện cần để chứng minh minimum và tác động |
|---|---|---|
| `mapper.py:63–66` / `computeResII` | Chia số node cho `CGRA_x*CGRA_Y` bằng float rồi `math.ceil`. | Bound đúng theo số học nguyên; float có thể sai với số lớn. Stage 4 có regression số học trên helper local. |
| `mapper.py:68–82`, `DFG.py:142–228` / `computeRecII`, `getSCCs`, `strongConnect`, `getPathDelay`, `getStartingII` | SCC singleton bị bỏ qua. Với SCC lớn hơn, walk bắt đầu ở đích cạnh distance dương, bỏ successor tên phi, và dùng latency path lớn nhất. Distance không làm mẫu số. Start là max của hai số tính được. | Cần ceiling latency/distance trên directed cycles và max với 1. MII-CE-004 gọi pinned method và quan sát REC 3 trong khi exact bound và minimum bằng 2. Singleton omission quan sát trong source và có thể được ResII che ở self-loop unit-latency. |
| `mapper.py:186–226,528–537,633–646` / `generateKMS`, `findMapping` | Fold mobility schedule giới hạn từ MS và thử ở II hiện tại. Tăng II nếu không encode được toàn bộ dependency. | Miền bị giới hạn có thể bỏ hết feasible mapping. Test MII-CE-002 tái lập restricted horizon và so với full search. |
| `mapper.py:648–704` / `findMapping` | Chỉ nhánh `self.s.check() == sat` đọc model. Nhánh else reset solver và tăng II. | Nhánh else gộp UNSAT và UNKNOWN. UNKNOWN không chứng minh rằng II hiện tại bất khả thi. Đây là kết luận source control flow, không phải quan sát một benchmark thực sự trả UNKNOWN. |
| `mapper.py:648–669,706–750` / `findMapping` | `solution=True` ở SAT đầu tiên kết thúc vòng lặp. Sau đó đặt `self.II` và tạo prologue/epilogue/PKE. Hai đoạn model enumeration đều là comment. Không có max II trong vòng lặp. | Minimum RA-aware cần cả witness và bằng chứng cho mọi II nhỏ hơn. Vòng official có thể tiếp tục vô hạn nếu không gặp SAT. |
| `main.py:81–96`; `mapper.py:1181–1205` / `generateMapping`; `RegisterAllocator.py:42–111,123–153,305–316` / `allocateRegisters`, `assignRegisters` | CLI gọi `findMapping` trước, rồi gọi `generateMapping`, nơi RA được chạy. Một số nhánh gọi `exit(0)`, gồm nhánh heuristic max-degree ở 73–80. | Thiếu retry tại cùng II và thiếu phân loại proof. CLI đã pin có đường thoát tiến trình sau lỗi allocation. §4.3 mô tả một quy trình khác: tăng II rồi tìm lại khi coloring fails. |

[mapper.py](https://github.com/CristianTirelli/SAT-MapIt/blob/82c30993b087fb1b836f7e5d485bcc6db04b6fe7/mapper/mapper.py) · [main.py](https://github.com/CristianTirelli/SAT-MapIt/blob/82c30993b087fb1b836f7e5d485bcc6db04b6fe7/mapper/main.py) · [DFG.py](https://github.com/CristianTirelli/SAT-MapIt/blob/82c30993b087fb1b836f7e5d485bcc6db04b6fe7/mapper/DFG.py) · [RegisterAllocator.py](https://github.com/CristianTirelli/SAT-MapIt/blob/82c30993b087fb1b836f7e5d485bcc6db04b6fe7/mapper/RegisterAllocator.py).

## Phân loại ảnh hưởng

- **Paper.** Register-oblivious SAT rồi exact RA là phép phân rã hợp lệ nếu xét đủ mapping. Quy tắc tiến II sau một coloring failure không đủ để chứng minh minimum. MII-CE-001 là phản ví dụ trong mô hình nghiên cứu, với mapping order được điều khiển.
- **Official implementation.** Phân biệt chạy một SAT model rồi RA có thể exit, phạm vi KMS, heuristic coloring và recurrence path delay. Evidence dành riêng cho code hoặc từng API đã gọi, không phải một lần chạy official tự nhiên chọn mapping A.
- **Baseline nghiên cứu.** Stage 2 và 3 là thành phần theo contract riêng. Stage 1 dùng float ở hai scalar lower-bound helpers. Stage 4 dùng ceiling nguyên và giữ mã cũ nguyên vẹn. TIMEOUT/UNKNOWN, projected blocking, skipping và search cap là các regression targets của phép hợp thành, không mặc định là lỗi quan sát của Stage 3.
