# Bộ điều phối hàng đợi Stage 5B

**DRAFT, chưa được nghiệm thu.** Hiện không có release sản xuất trong thư mục này. Không dùng hồ sơ Stage 5A, log smoke test hoặc một workbook tham chiếu để cấp quyền chạy.

`supervisor.py` mặc định chỉ kiểm tra release và không khởi chạy tiến trình. Dispatcher yêu cầu lệnh `--execute`, SHA-256 của đúng release đã được reviewer phê duyệt, và subtree cgroup v2 hiện có được delegate cho người vận hành trên VM `cgra`. Không thay đổi quyền hệ thống để đáp ứng điều kiện đó. Cgroup yêu cầu memory và pids controllers, `cgroup.kill`, `memory.peak`, `cpu.stat`, giới hạn RAM 8 GiB, swap 0, tối đa 64 tác vụ và một CPU được pin. Môi trường thiết lập giới hạn thread thông dụng, còn số thread thực tế của solver thuộc kiểm tra pilot và contract. Workspace phải là `~/CGRA-Research`; supervisor dùng cùng `logs/.review-run.lock` với các mapper và restore runner. Watchdog giữ descriptor của lease đến khi cgroup rỗng.

## Định dạng release

- Trường cấp cao gồm `schema_version=1`, `status=APPROVED_FOR_PRODUCTION`, `vm_hostname=cgra`, `window_started_at`, `hard_deadline`, `cpu_id`, `gates` và `trials`. Timestamp phải có UTC offset. Với cửa sổ owner cấp cho phiên này, deadline không được vượt 270 phút từ lúc bắt đầu. Supervisor giữ 20 phút cuối để dừng jobs và ghi checkpoint.
- `G0` đến `G5` yêu cầu `decision=APPROVED`, reviewer, đường dẫn bằng chứng tương đối và SHA-256. G2 và G4 yêu cầu điểm từ 90 và zero HIGH/CRITICAL. Kết quả này phải đến từ quy trình review độc lập. Mã kiểm tra tính nhất quán và digest, không xác thực danh tính reviewer thay cho GitHub hay quy trình nghiệm thu.
- Mỗi trial khai `trial_id` duy nhất, cohort, mapper, `candidate_id`, `contract_id`, argv dạng mảng với digest đã review, `exec_chain`, schema `adapter_invocation` đóng (native ELF hoặc Python script dùng đúng interpreter và `-I -S -B`, cấm `-m` và shebang), timeout, seed policy, `verified_files` cho executable/adapter/input và `verified_trees` cho toàn bộ code/dependency roots. `exec_chain` chỉ liệt kê executable và script paths; cờ Python được kiểm tra riêng. Preflight không khởi chạy interpreter. Python import roots là metadata được review và băm, sau đó được kiểm tra lại từ tree hashes trước dispatch; reviewer của release phải xác nhận danh sách root đầy đủ. Không hỗ trợ đường dẫn tương đối trong lệnh. Graph và architecture path/digest phải khớp chính xác với duy nhất một argv option và independent row review. Row-review evidence file được pin bằng SHA-256 và bind graph/config hashes, argv, adapter/mapper revisions, binary digests và interpreter digest. Hai cohort DATE đòi bằng chứng nhận diện input paper. Cohort kết quả công bố bị từ chối. PathSeeker cần bằng chứng implementation chính thức.
- Các tham số thư mục trong `argv` như `--mapper-root`, `--dependency-root` và `--reference-root` phải trỏ đến đường dẫn tuyệt đối được liệt kê chính xác trong `verified_trees`. Với adapter Python, `mapper_binary` phải có SHA-256 trong `verified_files` và là ELF hoặc nằm trong cây đã pin.
- Trial có thể khai báo `witness_validator` với `kind=python_script`, `interpreter` (ELF), `entrypoint` (script không có shebang và nằm trong cây đã pin), SHA-256 tương ứng trong `interpreter_sha256` và `entrypoint_sha256`, `exec_chain=[interpreter, entrypoint]`, `argv` bắt đầu bằng `[interpreter, "-I", "-S", "-B", entrypoint]` và `reviewed_argv_sha256` của JSON chuẩn hóa. Mọi đường dẫn trong `argv` phải được pin, cấm `-m`. `row_review.validator_argv_sha256` và `row_review.validator_sha256` phải khớp digest của lệnh và script. `witness_option` là cờ chưa có trong `argv` (ví dụ `--witness`), `timeout_seconds` là số nguyên từ 1 đến 120.
- Adapter ghi `adapter-result.json` với `trial_id`, `status` và, nếu áp dụng, `ii`. Khi có validator, supervisor truyền file thường `placement-witness.json` qua `witness_option` cho các claim `MAPPED`, `FEASIBLE_UNPROVEN` và `PROVEN_OPTIMAL`. Chỉ khi validator thoát với mã 0 và trả JSON có `status=VALID_PRE_RA_WITNESS` cùng II kiểu số nguyên khớp II của adapter (nếu có), supervisor mới giữ claim, ghi `validated_ii` và đặt `comparison_eligible=true` cho witness pre-RA. Lỗi witness hoặc validator cho kết quả `INVALID_WITNESS` với `comparison_eligible=false`. Các claim `II_LIMIT`, `UNSUPPORTED` và `UNKNOWN` có `validation=NOT_APPLICABLE`. Claim `PROVEN_INFEASIBLE` và các claim mapping khi thiếu validator được hạ thành `MAPPING_CLAIM_UNVERIFIED` với `validation=NOT_EVALUATED` và `comparison_eligible=false`.

## Checkpoint và giới hạn vận hành

Workspace dùng lease `logs/.review-run.lock` chung với smoke runner. Marker `.active_dispatch.json` được lưu bền vững trước khi mapper chạy; mọi smoke/restore/supervisor entry points kiểm tra marker dưới cùng lease và từ chối nếu cgroup còn populated. Marker chỉ được làm sạch khi cgroup chứng minh `populated=0`; trạng thái thiếu/không hợp lệ và đường dẫn không canonical đều bị từ chối. Watchdog giữ descriptor lease đến khi cgroup rỗng. Kết quả nằm trong `results/overnight/q-<release-sha256>/<trial-id>/`. Dispatcher ghi trạng thái RUNNING bền vững trước khi spawn, lưu raw stdout và stderr riêng, manifest, cgroup counters, hash raw logs và kết quả JSON trước khi cập nhật checkpoint. Phiên sau với cùng release nhận lại kết quả đã ghi hoặc giữ phiên dang dở ở `INTERRUPTED`, bỏ qua attempt đó và tiếp tục các hàng chưa chạy mà không retry ngầm. Nếu có lỗi tính hợp lệ, cần review và release mới để tiếp tục. Deadline và việc dừng sớm 20 phút cho phép bảo toàn hàng đợi chưa chạy. Dispatcher kiểm tra trạng thái `cgroup.events populated` để phát hiện cả process thuộc cgroup con. Runtime thực thi được tách khỏi thời gian cleanup; hai giá trị vẫn cần kiểm định trong pilot trước khi dùng như benchmark metric.

CPU time và peak memory là số đo ở cấp cgroup, gồm các tiến trình của adapter chạy trong đó. Validator chạy sau khi cgroup của adapter đã được dọn dẹp. Supervisor lưu log validator riêng và ghi SHA-256 của witness, mã thoát và thời gian chạy validator trong kết quả và checkpoint. Các số đo của adapter chưa đủ để công bố runtime so sánh nếu adapter đưa giai đoạn chuẩn bị vào cùng cửa sổ với mapper. Pilot phải kiểm tra ranh giới đo, CPU affinity, số thread, VM contention, timeout, kill cả descendant thực tế, và phục hồi sau gián đoạn. Supervisor không tạo workbook sản xuất.

Các test source chỉ dùng dữ liệu schema giả lập và chưa thay thế thử nghiệm tiến trình/cgroup thật. Test suite đã chạy trên VM `cgra`; kết quả và giới hạn được ghi trong `SUPERVISOR_TEST_REPORT.md`. Không có trial, build mapper hoặc pilot nào được thực thi. Workspace hiện không cấp cgroup delegation nên dispatcher từ chối fail-closed.

## Nghiệm thu Stage 6

Bộ kiểm kiểu dữ liệu, lineage, atomic write, checkpoint và subprocess giả lập chạy được trên macOS hoặc Linux. Trên VM có thể gọi bằng Python chuẩn để dùng các test portable mà không cài thêm gói.

```sh
python3 docs/overnight/supervisor/test_supervisor.py
```

Bài test Linux riêng chạy trong một transient systemd user service mới và kiểm tra kernel thật. Chỉ chạy khi VM đã được cấp quyền bật để nghiệm thu, đã xác nhận đúng identity, và đã có cơ chế dừng VM độc lập. Kiểm tra chỉ dùng tác vụ tổng hợp. Ca OOM bị giới hạn ở 64 MiB. Các ca còn lại kiểm chính sách 8 GiB, swap 0, 64 PID và một CPU. Service có giới hạn 60 giây. Script kiểm tra đúng một process ở cgroup cha trước khi chuyển process đó sang nhánh control và bật controller cho nhánh trials. Cgroup cha và nhánh con thuộc riêng service này.

```sh
base="$PWD/docs/overnight/supervisor"
systemd-run --user --unit=stage6-supervisor-integration --wait --pipe --collect \
  -p Delegate=yes -p RuntimeMaxSec=60s \
  "$base/delegated_scope.sh" /usr/bin/python3 "$base/test_linux_integration.py"
```

Nếu tài khoản hiện tại không có memory/pids controller ở service con, bước kiểm tra sẽ dừng khi chưa khởi chạy fixture. Kiểm tra quyền hiện hữu trước khi chọn cơ chế khác. Lệnh trên không thay đổi IAM, firewall hoặc cấu hình systemd bền vững.

Khi đã có release được duyệt, trường `flush_reserve_seconds` trong release Stage 6 là `1800`. Manifest ghi giá trị đã dùng. Lệnh production vẫn phải dùng cờ `--execute`, checksum và đầy đủ release gates. Để resume cùng một release, dùng lại cùng tên transient service và cùng canonical workspace. Kết quả thô và checkpoint nằm dưới workspace, tách khỏi cgroup dùng một lần. Test mất dispatcher chủ động giết đúng process điều khiển fixture, đợi watchdog dọn cây rồi kiểm trạng thái resume và log đã lưu.

## Sealing a Stage 6 production release

Store the review bundle in one directory. `plan.json` includes exactly
`window_started_at`, `hard_deadline`, `cpu_id`, `candidate_author`,
`runner_revision`, `runner_sha256` (the actual supervisor file), and the
`trials` records pinned by the supervisor schema. Preserve the plan bytes
once the reviews start. Each certificate `reviews/G0.json` through
`reviews/G5.json` records `schema_version: 1`,
`scope: "STAGE6_PRODUCTION"`, its `gate`, the `plan_sha256`, the reviewer's
`decision` and `reviewer`, and `artifacts` with bundle-relative `path`
and `sha256` for independent evidence. The two scored gates include
`score`, `high` and `critical`. Approval and scores come from the reviewer,
and the assembler reads their existing certificates without generating them.

```sh
python3 docs/overnight/supervisor/assemble_stage6_release.py \
  /absolute/bundle/plan.json /absolute/bundle/reviews /absolute/bundle/release.json
```

The command seals a new release only after the supervisor's full check-only
parser accepts it. The JSON and exact release hash do not launch a job. At
dispatch the supervisor checks the plan, binary lineage, existing reviewed
artifacts and bound approvals again. Certificates identify review records
but do not authenticate reviewer identities like a cryptographic signature.

## Drafting the C03/D12 production batch

`draft_stage6_rows.py draft --help` lists all inputs. Run it using the
reviewed adapter checkout on the VM, and point `--python` to the actual Linux
interpreter and `--dependency-root` to the reviewed purelib tree. A new bundle
directory receives the draft and source-only tree snapshots exported from the
pinned Git objects. The planner checks the Original revision and all 42 role
file hashes. Each round has 60 rows: six A0 V1/D12 pairs using the historical
offset domain, and twelve A1 blocks of V1/C03/D12/combined. A1 covers R=4
and R=10. The seed orders blocks and variants; it does not change solver
parameters. The exact immutable Stage 4 source is used for V1.

Before binding the draft, an independent reviewer supplies a JSON certificate
with `scope: "STAGE6_ROW_COMPARABILITY"`, `decision: "APPROVED"`,
`rows_sha256`, `reviewer` and `review_id` for the exact ordered draft. Store
the certificate inside the release bundle. `draft_stage6_rows.py bind --help`
shows the final reviewed run window fields. Binding produces the plan for the
six separate gate reviews. It does not seal or run the queue.

The adapter measures the full minimum-II task. The independent A0 validator
checks absolute placement feasibility. The A1 validator additionally checks
the supplied concrete register allocation and channel assignments against
independently reconstructed live ranges and interference. The A1 witness
status is `VALID_M_ABSTRACT_RA_WITNESS`. Neither validator independently
solves the lower-II queries. The adapter preserves the mapper's exact
minimum-II claim in its raw result. The runner's validated `MAPPED` outcome
certifies the returned witness under the specified abstract contract.
