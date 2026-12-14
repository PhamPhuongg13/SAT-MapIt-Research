"""Validate the handoff catalog and produce the Stage 6 registry and reports."""
import argparse
from collections import Counter
import csv
import hashlib
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
BASE = "e35462f9ba4d458ac224666489dc3434b60a2dec"
CANDIDATE = "0007360774b13d4d9da9f976f0dccb7c1338b6a9"
D12_SHA = "19d83907cb750d9408d7e47156f78c19bea0b8cd"
DIAGNOSTIC = {
    "D11": ("ALGORITHM", "PARTIAL", "Mã hóa cặp cấm đã qua review phép chiếu và pilot A0.", "Tích hợp encoder và benchmark ALL18."),
    "D12": ("ALGORITHM", "PARTIAL", "Mã hóa support đã qua review phép chiếu và pilot A0.", "Tích hợp encoder và benchmark ALL18."),
    "A05": ("BASELINE", "ALREADY_IMPLEMENTED", "Đã duyệt SCC bằng hai lượt DFS lặp và giới hạn liệt kê chu trình trong từng SCC.", "Thử riêng tác động cache và condensation DAG."),
    "B05": ("ALGORITHM", "PARTIAL", "Ứng viên opt-in khớp oracle và có pilot đo tại chỗ.", "Thêm chứng chỉ chu trình và nghiệm thu phép đo đầu-cuối."),
    "C03": ("BASELINE", "PARTIAL", "V1 đã có miền theo nút. Probe tách ảnh hưởng điều kiện chọn nhánh.", "Kiểm chứng đối kháng đầy đủ và benchmark cặp cùng hợp đồng."),
    "G01": ("BASELINE", "ALREADY_IMPLEMENTED", "V1 tạo blocking clause khi bộ cấp phát chứng minh bất khả thi, rồi thử lại cùng II.", "Dùng làm đối chứng khi thử cắt xung đột nhỏ hơn."),
    "L01": ("MODEL_EXTENSION", "PARTIAL", "Fixture xác nhận 5/5 đột biến hợp ngữ lọt qua validator.", "Xây oracle ngữ nghĩa cho tập lệnh được hỗ trợ."),
    "L02": ("MODEL_EXTENSION", "PARTIAL", "Đột biến đảo điều kiện nhánh được validator chấp nhận.", "Kiểm tra điều kiện, toán hạng và đích nhánh cùng provenance."),
    "L03": ("MODEL_EXTENSION", "PARTIAL", "Validator chấp nhận thanh ghi R999 và nguồn ZERO thay cho ROUT.", "Ràng buộc số thanh ghi và kiểm tra luồng giá trị."),
    "M01": ("BASELINE", "ALREADY_IMPLEMENTED", "V1 xét II tăng dần và dừng khi gặp II chưa giải quyết.", "Dùng làm đối chứng để đánh giá thời gian chứng minh."),
}
FOUND = {
    "A05": "src/minimum_ii_domain.py — _strong_components, recurrence_cycles",
    "B05": "src/cgra_min_ii_verified.py — compute_rec_ii, compute_mii, solve_minimum_ii",
    "C03": "src/minimum_ii_domain.py — offset_time_domains",
    "G01": "src/cgra_min_ii_verified.py — _search_mappings, build_blocking_clause",
    "L01": "raw/asm-mutations.json",
    "L02": "raw/asm-mutations.json",
    "L03": "raw/asm-mutations.json",
    "M01": "src/cgra_min_ii_verified.py — solve_minimum_ii",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoff", type=Path)
    args = parser.parse_args()
    raw = args.handoff.read_bytes()
    section = raw.decode().split("## 9. COMPLETE", 1)[1].split("## 10. Deferred", 1)[0]
    heading = re.compile(r"^### ([A-M][0-9]{2}) \[([SA])\] — (.+)$", re.M)
    matches = list(heading.finditer(section))
    ids = {m[1] for m in matches}
    counts = Counter(m[2] for m in matches)
    if len(matches) != 115 or len(ids) != 115 or counts != {"S": 40, "A": 75}:
        raise ValueError(f"Catalog discrepancy {len(matches)} {len(ids)} {counts}")
    (ROOT / "EXPERIMENT_SPECIFICATIONS.md").write_text(
        "# Đặc tả 115 hướng S/A\n\n" + section[section.index("\n") + 1:]
    )
    (ROOT / "raw/handoff.sha256").write_text(hashlib.sha256(raw).hexdigest() + "\n")
    rows = []
    for index, match in enumerate(matches):
        code, priority, title = match.groups()
        body = section[match.end():matches[index + 1].start() if index + 1 < len(matches) else len(section)].strip()
        measured = re.search(r"^- \*\*Đo:\*\* (.*)$", body, re.M)
        if not measured:
            raise ValueError(f"Missing scope {code}")
        scope = measured[1]
        category, status, note, next_action = DIAGNOSTIC.get(
            code, ("", "NOT_STARTED", "Chưa có phép thử cho hướng này.", "Đối chiếu mã nguồn, chốt hợp đồng và kiểm thử theo đặc tả.")
        )
        path = f"experiments/{code}.md"
        sha = CANDIDATE if code == "B05" else D12_SHA if code in {"D11", "D12"} else ""
        evidence = FOUND.get(code, "")
        gate = "G4_APPROVED_SCALAR_ONLY" if code == "B05" else "G4_APPROVED_PROJECTION_ONLY" if sha else ""
        proof = "B05" if code == "B05" else "D11-D12"
        report = (
            f"# {code} [{priority}] — {title}\n\n"
            f"**{status} · UNRANKED**\n\n{note}\n\n"
            f"Mốc V1 `{BASE}`.\n\n"
            + (f"Ứng viên `{sha}`. Xem [chứng minh](../proofs/{proof}.md), [review](../reviews/{proof}.md) và [báo cáo](../MASTER_REPORT_VI.md).\n\n" if sha else "")
            + (f"Bằng chứng `{evidence}`.\n\n" if evidence else "")
            + "Độ phủ production 0 lượt. Phạm vi dự kiến theo đặc tả dưới đây.\n\n"
            f"## Thiết kế và tiêu chí kiểm tra\n\n{body}\n\n"
            f"## Bước kiểm chứng tiếp theo\n\n{next_action}\n"
        )
        (ROOT / path).write_text(report)
        rows.append(dict(id=code, priority=priority, title=title, category=category, dependencies="",
                         existing_feature=evidence, hypothesis=body.splitlines()[0], scope=scope,
                         flags=("recurrence_method=relaxation" if code == "B05" else "mode=forbidden" if code == "D11" else "mode=support" if code == "D12" else ""), candidate_sha=sha,
                         proof_id=(proof if sha else ""), gate_status=gate,
                         planned_production="", attempted_production=0, valid_production=0,
                         comparable_production=0, report=path, status=status, rank_eligibility="UNRANKED",
                         blocker="Chưa đạt release production", next_action=next_action))
    with (ROOT / "EXPERIMENT_REGISTRY.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Verified {len(ids)} distinct approaches: {dict(counts)}")


if __name__ == "__main__":
    main()
