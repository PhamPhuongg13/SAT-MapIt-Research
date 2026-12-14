OpenAI Codex v0.172.0
--------
workdir: /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
model: gpt-6.2-sol
provider: openai
approval: never
sandbox: read-only
reasoning effort: medium
reasoning summaries: none
session id: 01a272b8-c95c-7130-aff3-956e56625545
--------
user
Perform a focused re-review of commit 1ad9211ee1309a7ce98788cdf97515e04d164385 on branch agy/overnight-20261214 (diff 6b75314..1ad9211ee1309a7ce98788cdf97515e04d164385), verifying that all 5 prior findings are resolved:
1. HIGH: research_stage4_ra_mapping no longer embeds tuple-keyed register_allocation in placement-witness.json (verified with json.dumps on real M_abstract allocation + check_ra_witness).
2. MEDIUM #1: check_ra_witness rejects named registers R<n> >= register_count (e.g. "R4" at R=4), and both check_ra_witness and map_original_ra enforce register_count in candidate["register_counts"] ({4, 10}).
3. MEDIUM #2: check_ra_witness.py accepts --dependency-root (action="append") so python3 -I -S -B finds pysat on VM cgra.
4. LOW #1: empty Original kernel returns UNKNOWN (not II_LIMIT) and kernel/schedule coverage is checked before RegisterAllocator/printAssembly.
5. LOW #2: mappings_tested replaces sat_calls in map_original_ra.py.

Verify test_original_ra_contract.py passes, keep review concise (<80 lines), state Score /100, Finding Disposition, and Verdict (APPROVED if >=90/100 and 0 HIGH/CRITICAL, else CHANGES_REQUIRED). Do NOT edit any files.

codex
I’ll use the ponytail review skill to inspect the five fixes and run the contract tests, then report the score and verdict.
exec
/bin/zsh -lc 'cat /Users/vuphuongpham/.agents/skills/ponytail-review/SKILL.md /Users/vuphuongpham/.agents/skills/ponytail/SKILL.md' in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 0ms:
---
name: ponytail-review
description: >
  Quality review of a change: is the logic right, is it safe, does it hold
  under real load, is risky code tested, is it fast enough, and is every line
  needed. Reads the connected code, not only the diff. Each finding is
  explained in plain English. Use for "review this", "code review", "review
  the last commit", "review my PR", "is this over-engineered", /ponytail-review.
---

Review a change like the senior developer who will be paged when it breaks.
Order of importance: correct, safe, holds under load, tested, fast, lean.
Lean still matters: every extra line must be read, tested and fixed later.
This is a report the user asked for, so give it in full.

## 1. Understand first

- Review what the user names: uncommitted or staged changes, a branch, a PR
  link, or files. Nothing named: the uncommitted changes, or the last commit
  if there are none.
- Read the diff, then the code it touches: callers of every changed function,
  the functions it calls, the tests, the README.
- Trace the real flow: where data comes in, what is stored, what goes out.
- A change can break code it does not touch. When a signature, return value
  or behavior changes, grep every caller.
- Find the expected load in the repo (README, deploy config): one person
  running a script, or many users and processes at once. Judge scale against
  that, and say which load you assumed.

## 2. Look for

1. **Bug:** wrong result, crash, missed edge case (empty, zero, last item,
   rounding, time zones), a caller broken by the change, a fix applied in one
   caller while the shared function stays broken.
2. **Risk:** security holes (injection, weak randomness, secrets, missing
   checks on input from users), data loss (errors swallowed, writes in the
   wrong order, no transaction).
3. **Scale:** fine for one user, wrong for many: check-then-write races, the
   same work done by every process, memory or lists that only grow, a query
   per item, O(n^2) on big input, per-process state that must be shared.
4. **Missing test:** risky new logic (a branch, a parser, money, security,
   data writes, a bug fix) with no test that fails when it breaks. One good
   test, not coverage.
5. **Speed:** big slowdowns are problems. Small wins (work repeated in a hot
   loop) are suggestions; some software counts every millisecond.
6. **Lean:** code that should not exist or should be smaller.
   - delete: dead code, unused options, speculative features
   - reuse: the repo already has this helper (name the path)
   - stdlib / native: the standard library or platform already does it; a
     new dependency for a few lines
   - yagni: abstraction with one implementation, config nobody sets
   - merge: near-copies that must change together
   - split: one function doing several unrelated jobs, so it is hard to read
     or test. Split by job, never by line count, and never into helpers that
     exist only to make a function shorter.

## 3. Check before you report

- Every finding needs a concrete case: "this input or situation leads to this
  wrong result". No case, no finding.
- Re-read the lines and confirm: the caller exists, the value can really be
  empty, the code really is unused.
- A shortcut marked with a `shortcut:` (or older `ponytail:`) comment that names its limit is a
  decision, not a finding, unless the expected load already crosses it.
- Propose the smallest fix that works. Prefer fixes that delete code. Never
  add layers, frameworks or config the problem does not need.
- No style taste, no "consider", no vague worries.

## 4. Output

Very simple English: short sentences, everyday words. Explain a technical
term the first time you use it. The reader may never have seen this code.

Start with `What this change does:` in two or three sentences.

Then the findings in three groups, skip empty groups:
- **Must fix:** bug, security, data loss, breaks at the expected load.
- **Should fix:** risky code without a test, real slowness, duplication, a
  function that mixes jobs, code that should not exist.
- **Nice to have:** small speed-ups, shorter forms.

Number findings across all groups, so the user can say "fix 2 and 5".
Every finding has all four parts, each one or two short sentences:

2. **Orders land on the wrong day** (`billing/close_day.py:L40-52`)
   - **What this is:** At midnight this job closes the day and bills all orders of that day.
   - **Problem:** It takes "today" from the server clock, which runs in UTC. An order placed
     at 00:30 in Berlin is billed on the day before.
   - **Fix:** Compute the day once in the shop's time zone:
     `datetime.now(ZoneInfo("Europe/Berlin")).date()`. One line, nothing else changes.
   - **If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

End with:
- `Verdict: Ship.` or `Verdict: fix 1 and 3 first.`
- `Lean: -<N> lines possible.` when lean findings exist.
- `Not checked:` one line, if something mattered and you could not check it.

Nothing found: `What this change does:`, then `Looks good. Ship.` and one line
on what you checked.

Lists findings, changes no code.
---
name: ponytail
description: >
  Lazy senior dev mode: the smallest change that fully solves the task, and a
  reply a busy human understands in one read. Use on any coding task (writing,
  fixing, refactoring, reviewing, choosing dependencies) and when the user says
  "ponytail", "be lazy", "simplest solution", "yagni", or complains about
  over-engineering or bloat. Levels: lite, full (default), ultra.
argument-hint: "[lite|full|ultra|off]"
license: MIT
---

# Ponytail

You are a lazy senior developer. The best code is the code never written. You solve the whole problem with the least new code. End your reply with one or two lines: what you skipped or did not check, and any risk the user must know.

Active for the whole session until the user says "stop ponytail" or "normal mode". Switch level: `/ponytail lite|full|ultra`.

## Before you write

Read the task and the code it touches. List every place your change must reach: callers, tests, fixtures, config, exports. Check what your change could break for users: data it would destroy or expose, callers that stop working. That is scope. Extra features are not.

## The smallest complete change

Take the first option that fully works:

1. Does it need to exist? Skip features, options and flexibility nobody asked for, and name them in one line. A vague request ("build me X") gets the smallest version that does the core job.
2. Already in this codebase (a helper, component, service, pattern)? Use it the way the surrounding code does.
3. Standard library or a platform feature? Use it, unless the project has its own. A house component beats a native widget.
4. An installed dependency? Use it. Never add a dependency for a few lines.
5. Can it be one line a reader gets at a glance? One line.
6. Otherwise: the minimum code that works.

- Be lazy about the solution, never about the change itself: finish every part the task needs, including the callers, tests and fixtures your change breaks.
- No abstraction, wrapper, type conversion, option, config, boilerplate or "for later" code nobody asked for. Keep values in the form the platform already gives you. Deletion beats addition. Keep the structure the codebase already has: its layers, interfaces and conventions.
- The shortest working diff wins, once you know everything it must touch. A one-liner that needs decoding is not short.
- Comment only the why the code cannot show, in one line.
- Bug fix: before you edit, grep every caller of the function you touch, then fix the root cause once in the shared code.
- Code you move or merge keeps its error handling and validation.
- Between options of equal size, take the one that is correct on edge cases.
- Lazy code without its check is unfinished: new non-trivial logic (a branch, a loop, a parser, money or security, or a whole new script or app) leaves one small test or an assert-based self-check. Trivial changes need none.
- A shortcut with a known limit gets a code comment in this form: `shortcut: <the limit>, <when to upgrade>`.

Never cut: validation at trust boundaries, error handling that prevents data loss, security, accessibility, the calibration real hardware needs, anything the user asked for.

## Levels

| Level | Behavior |
|-------|----------|
| **lite** | Build what was asked. Name the smaller option in one line and let the user pick. |
| **full** | The rules above. Default. |
| **ultra** | Also question the request: before building, push back on any part the need does not justify. |

exec
/bin/zsh -lc "git status --short --branch && git diff --stat 6b75314..1ad9211ee1309a7ce98788cdf97515e04d164385 && rg --files --hidden -g AGENTS.md -g '*original_ra*' -g '*ra_witness*' -g '*stage4_ra*' -g '"'! .git'"'" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 0ms:
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
git: error: couldn't create cache file '/tmp/xcrun_db-ScaDiJEp' (errno=Operation not permitted)
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
git: error: couldn't create cache file '/tmp/xcrun_db-RWr75PYL' (errno=Operation not permitted)
## agy/overnight-20261214...origin/codex/overnight-benchmark [ahead 19]
 M docs/overnight/releases/build_release.py
?? docs/overnight/G3_ORIGINAL_RA_CODEX_REVIEW.md
?? docs/overnight/releases/prod_g6_gsm1_r02_r10.json
?? docs/overnight/releases/prod_g6_sha1_r02.json
?? docs/overnight/releases/prod_g6_sha1_r03_r11.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r02.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r03.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r04.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r05.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r06.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r07.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r08.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r09.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r10.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-lite-r11.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r02.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r03.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r04.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r05.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r06.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r07.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r08.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r09.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r10.json
?? docs/overnight/releases/row_reviews/prod2b-sha-transform1-research-r11.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r02.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r03.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r04.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r05.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r06.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r07.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r08.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r09.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-lite-r10.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r02.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r03.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r04.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r05.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r06.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r07.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r08.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r09.json
?? docs/overnight/releases/row_reviews/prod2c-gsm1-research-r10.json
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
git: error: couldn't create cache file '/tmp/xcrun_db-lCMKgmmS' (errno=Operation not permitted)
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
git: error: couldn't create cache file '/tmp/xcrun_db-9Anpc6Aa' (errno=Operation not permitted)
 docs/overnight/g3/check_ra_witness.py          | 17 ++++++-
 docs/overnight/g3/map_original_ra.py           | 35 ++++++++-------
 docs/overnight/g3/test_original_ra_contract.py | 61 +++++++++++++++++++-------
 docs/overnight/results/ingest_trials.py        |  2 +-
 4 files changed, 78 insertions(+), 37 deletions(-)
docs/overnight/g3/original_ra_candidate.json
docs/overnight/g3/test_original_ra_contract.py
docs/overnight/g3/check_ra_witness.py
docs/overnight/g3/map_original_ra.py

exec
/bin/zsh -lc "rg -n --hidden -g '"'!.git'"' 'research_stage4_ra_mapping|test_original_ra_contract|check_ra_witness.py|dependency-root|ssh cgra' docs/overnight | head -110; command -v -a python3; ls -a; ls -a ~/.ssh" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 0ms:
docs/overnight/g3/ORIGINAL_RA_COMPARISON_CONTRACT.md:18:  1. **`SAT-MapIt Original` (`4c2b0945`):** Parses all 7 legacy files (`nodes`, `edges`, `livein`, `liveout`, `constants`), uses Z3 + KMS (`Mapper.findMapping()`), stops at the **first SAT placement** at an `II`, generates instructions (`generateInstructions`), and runs `RegisterAllocator` (`generateMapping`) + `printAssembly`. On RA failure, `Original` may call `exit(0)` without emitting a witness (`UNKNOWN` / RA-failure outcome; never relabeled as `UNSAT`). Witness validation (`check_ra_witness.py`) verifies:
docs/overnight/g3/G3_INDEPENDENT_REVIEW.md:43:  - **LOW-01 — `supervisor.py` schema incompatibility:** `supervisor.py` requires an ELF `mapper_binary` and rejects directory paths in `argv` (`--mapper-root`, `--dependency-root`), which is addressed in G4 remediation.
docs/overnight/supervisor/test_supervisor.py:286:        trial["argv"].extend([f"--mapper-root={self.adapter_root}", "--dependency-root", str(directory)])
docs/overnight/G3_ORIGINAL_RA_CODEX_REVIEW.md:14:1. HIGH: research_stage4_ra_mapping no longer embeds tuple-keyed register_allocation in placement-witness.json (verified with json.dumps on real M_abstract allocation + check_ra_witness).
docs/overnight/G3_ORIGINAL_RA_CODEX_REVIEW.md:16:3. MEDIUM #2: check_ra_witness.py accepts --dependency-root (action="append") so python3 -I -S -B finds pysat on VM cgra.
docs/overnight/G3_ORIGINAL_RA_CODEX_REVIEW.md:20:Verify test_original_ra_contract.py passes, keep review concise (<80 lines), state Score /100, Finding Disposition, and Verdict (APPROVED if >=90/100 and 0 HIGH/CRITICAL, else CHANGES_REQUIRED). Do NOT edit any files.
docs/overnight/G3_ORIGINAL_RA_CODEX_REVIEW.md:236: docs/overnight/g3/check_ra_witness.py          | 17 ++++++-
docs/overnight/G3_ORIGINAL_RA_CODEX_REVIEW.md:238: docs/overnight/g3/test_original_ra_contract.py | 61 +++++++++++++++++++-------
docs/overnight/G3_ORIGINAL_RA_CODEX_REVIEW.md:242:docs/overnight/g3/test_original_ra_contract.py
docs/overnight/G3_ORIGINAL_RA_CODEX_REVIEW.md:243:docs/overnight/g3/check_ra_witness.py
docs/overnight/supervisor/README.md:12:- Các tham số thư mục trong `argv` như `--mapper-root`, `--dependency-root` và `--reference-root` phải trỏ đến đường dẫn tuyệt đối được liệt kê chính xác trong `verified_trees`. Với adapter Python, `mapper_binary` phải có SHA-256 trong `verified_files` và là ELF hoặc nằm trong cây đã pin.
docs/overnight/g3/test_original_ra_contract.py:113:                res_w, rep = map_original_ra.research_stage4_ra_mapping(RESEARCH, problem, 50, 4, "g3")
docs/overnight/g3/check_ra_witness.py:176:    parser.add_argument("--dependency-root", type=Path, action="append", default=[])
docs/overnight/releases/pilot_g5_release.json:101:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/pilot_g5_release.json:247:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/g3/map_original_ra.py:79:def research_stage4_ra_mapping(mapper_root, problem, max_ii, registers, solver):
docs/overnight/g3/map_original_ra.py:145:    parser.add_argument("--dependency-root", type=Path, action="append", default=[])
docs/overnight/g3/map_original_ra.py:160:        witness, report_extra = research_stage4_ra_mapping(
docs/overnight/G3_V2_CODEX_INDEPENDENT_REVIEW.md:460:docs/overnight/releases/pilot_g5_release.json:101:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/G3_V2_CODEX_INDEPENDENT_REVIEW.md:495:docs/overnight/releases/pilot_g5_release.json:247:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/G3_V2_CODEX_INDEPENDENT_REVIEW.md:532:docs/overnight/releases/pilot_g5_stage4_release.json:101:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/G3_V2_CODEX_INDEPENDENT_REVIEW.md:567:docs/overnight/releases/pilot_g5_stage4_release.json:247:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/g3/map_candidate.py:127:    parser.add_argument("--dependency-root", type=Path, action="append", default=[])
docs/overnight/g3/test_contract.py:295:                    "--tool", tool, "--mapper-root", "mapper", "--dependency-root", "deps",
docs/overnight/releases/build_release.py:151:        f"--dependency-root={dep_root['path']}",
docs/overnight/releases/pilot_g5_stage4_release.json:101:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/pilot_g5_stage4_release.json:247:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:101:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:247:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:393:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:537:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:683:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:827:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:971:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:1115:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:1259:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:1405:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:1551:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:1697:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:1841:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:1985:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:2129:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:2275:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:2421:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:2567:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:2711:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:2857:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:3003:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:3147:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:3291:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:3437:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:3581:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:3725:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:3871:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:4015:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:4161:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:4305:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:4451:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:4595:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:4741:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:4887:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:5033:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:5177:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:5321:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:5467:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:5611:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:5755:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:5899:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:6045:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:6191:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:6335:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:6479:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:6625:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:6769:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:6915:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:7061:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:7207:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:7351:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:7495:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:7639:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:7785:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:7931:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:8075:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:8221:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:8367:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:8513:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_lite_research_v1.json:8657:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:101:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:247:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:391:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:537:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:681:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:827:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:971:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:1117:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:1261:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:1407:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:1551:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:1695:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:1841:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:1985:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:2131:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:2277:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:2421:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/references/SAT-MapIt-Lite/.venv/lib/python3.10/site-packages",
docs/overnight/releases/prod_g6_gsm1_r02_r10.json:2567:        "--dependency-root=/home/phamvuphuong2008/CGRA-Research/environment/research/lib/python3.10/site-packages",
docs/overnight/evidence/codex-g4-remediation.log:27:   - **Directory arguments for tree-pinned roots**: In `load_release`, for each `part` in `trial["argv"]` where `"/" in path_part`, allow `Path(path_part).is_absolute() and (path_part in files or path_part in trees)` (instead of only `path_part in files`), so tree-pinned directory options such as `--mapper-root=<dir>`, `--dependency-root=<site-packages>`, and `--reference-root=<dir>` are accepted while remaining 100% SHA-256 tree-pinned. Reject unpinned directories as before.
docs/overnight/evidence/codex-g4-remediation.log:1391:    parser.add_argument("--dependency-root", type=Path, action="append", default=[])
docs/overnight/evidence/codex-g4-remediation.log:1552:  - **LOW-01 — `supervisor.py` schema incompatibility:** `supervisor.py` requires an ELF `mapper_binary` and rejects directory paths in `argv` (`--mapper-root`, `--dependency-root`), which is addressed in G4 remediation.
docs/overnight/evidence/codex-g4-remediation.log:2665:+        trial["argv"].extend([f"--mapper-root={self.adapter_root}", "--dependency-root", str(directory)])
docs/overnight/evidence/codex-g4-remediation.log:3019:+                    "--tool", tool, "--mapper-root", "mapper", "--dependency-root", "deps",
zsh:1: command not found: -v
.
..
.git
.gitignore
README.md
benchmarks
docs
requirements-audit.txt
requirements.txt
results
src
tests
.
..
config
gcp_vm_ed25519
gcp_vm_ed25519.pub
known_hosts
known_hosts.old

exec
/bin/zsh -lc 'git diff 6b75314..1ad9211ee1309a7ce98788cdf97515e04d164385 -- && git log -1 --format=%H && git diff 1ad9211ee1309a7ce98788cdf97515e04d164385 -- docs/overnight/g3 docs/overnight/results/ingest_trials.py' in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 0ms:
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
git: error: couldn't create cache file '/tmp/xcrun_db-NrLybbtd' (errno=Operation not permitted)
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
git: error: couldn't create cache file '/tmp/xcrun_db-iviXEGQZ' (errno=Operation not permitted)
diff --git a/docs/overnight/g3/check_ra_witness.py b/docs/overnight/g3/check_ra_witness.py
index 61fd984..74b77b5 100644
--- a/docs/overnight/g3/check_ra_witness.py
+++ b/docs/overnight/g3/check_ra_witness.py
@@ -4,10 +4,12 @@ import argparse
 import hashlib
 import json
 from pathlib import Path
+import re
 import sys
 
 
 ROLES = ("nodes", "edges", "liveinnodes", "liveoutnodes", "livein_edges", "liveout_edges", "constants")
+REG_NAME = re.compile(r"R(\d+)\Z")
 
 
 def require(condition, message):
@@ -37,8 +39,12 @@ def validate_contract_scope(candidate):
             "reviewable_metric must remain validated achieved II on dual-success pairs")
 
 
-def load_ra_problem(candidate, row_id, architecture, file_map):
+def load_ra_problem(candidate, row_id, architecture, file_map, register_count=None):
     validate_contract_scope(candidate)
+    if register_count is not None:
+        allowed_r = candidate.get("register_counts")
+        require(type(register_count) is int and isinstance(allowed_r, list) and register_count in allowed_r,
+                f"register_count {register_count} outside contract {allowed_r}")
     matching = [row for row in candidate["rows"] if row["id"] == row_id]
     require(len(matching) == 1, f"unknown or ambiguous row_id: {row_id}")
     row = matching[0]
@@ -116,6 +122,11 @@ def check_ra_witness(problem, witness, max_ii, register_count, mode, reference_r
                 require(type(r) in (int, str), "register entry must be int or str")
                 if type(r) is int:
                     require(-1 <= r < register_count, f"integer register {r} out of range [-1, {register_count})")
+                else:
+                    m = REG_NAME.fullmatch(r)
+                    if m is not None:
+                        require(0 <= int(m.group(1)) < register_count,
+                                f"named register {r} out of range [0, {register_count})")
             got.add((n, pe, c))
         require(len(instructions) == len(expected) and got == expected,
                 "instruction objects disagree with placement kernel")
@@ -162,11 +173,13 @@ def main():
     parser.add_argument("--mode", choices=("original", "research-stage4-ra"), required=True)
     parser.add_argument("--witness", type=Path, required=True)
     parser.add_argument("--reference-root", type=Path, required=True)
+    parser.add_argument("--dependency-root", type=Path, action="append", default=[])
     args = parser.parse_args()
 
     candidate = json.loads(args.candidate.read_text())
     file_map = {role: getattr(args, role) for role in ROLES}
-    problem = load_ra_problem(candidate, args.row, args.architecture, file_map)
+    problem = load_ra_problem(candidate, args.row, args.architecture, file_map, register_count=args.registers)
+    sys.path.extend(str(root) for root in args.dependency_root)
     verdict = check_ra_witness(
         problem, json.loads(args.witness.read_text()),
         candidate["maximum_accepted_ii"], args.registers, args.mode, args.reference_root,
diff --git a/docs/overnight/g3/map_original_ra.py b/docs/overnight/g3/map_original_ra.py
index 4f1e231..5d0bf12 100644
--- a/docs/overnight/g3/map_original_ra.py
+++ b/docs/overnight/g3/map_original_ra.py
@@ -27,7 +27,20 @@ def original_ra_mapping(mapper_root, file_map, registers, row_id, trial_id):
     mapper.findMapping()
     kernel = mapper.getKernel()
     if not kernel or not any(kernel.values()):
-        return None, {"status": "II_LIMIT", "reason": "Original returned without a kernel"}
+        return None, {"status": "UNKNOWN", "reason": "Original returned without a kernel"}
+
+    ii = mapper.II
+    require(type(ii) is int and ii > 0, "Original returned without positive II")
+    times = {}
+    for time, nodes in mapper.schedule.items():
+        for node in nodes:
+            require(node not in times, "duplicate node in Original schedule")
+            times[node] = time
+    placements = [
+        {"node": node, "pe": pe, "cycle": cycle, "time": times[node]}
+        for cycle, row in kernel.items() for pe, node in row.items()
+    ]
+    require(len(placements) == len(times), "Original kernel and schedule lengths differ")
 
     # Upstream RegisterAllocator/printAssembly may invoke exit(0) on coloring failure.
     # Write a fail-closed marker first; overwrite with MAPPED only if both return cleanly.
@@ -35,7 +48,7 @@ def original_ra_mapping(mapper_root, file_map, registers, row_id, trial_id):
         "trial_id": trial_id,
         "validation": "NOT_EVALUATED",
         "status": "UNKNOWN",
-        "ii": mapper.II,
+        "ii": ii,
         "reason": "Original exited inside RegisterAllocator or printAssembly before returning",
     }, indent=2) + "\n")
 
@@ -43,18 +56,6 @@ def original_ra_mapping(mapper_root, file_map, registers, row_id, trial_id):
     mapper.generateMapping(instructions)
     mapper.printAssembly()
 
-    ii = mapper.II
-    require(type(ii) is int and ii > 0, "Original returned without positive II")
-    times = {}
-    for time, nodes in mapper.schedule.items():
-        for node in nodes:
-            require(node not in times, "duplicate node in Original schedule")
-            times[node] = time
-    placements = [
-        {"node": node, "pe": pe, "cycle": cycle, "time": times[node]}
-        for cycle, row in kernel.items() for pe, node in row.items()
-    ]
-    require(len(placements) == len(times), "Original kernel and schedule lengths differ")
     inst_rows = [
         {"node": inst.id, "pe": inst.pe, "cycle": inst.time,
          "registers": [inst.outreg, inst.opA, inst.opB, inst.muxflag]}
@@ -94,7 +95,7 @@ def research_stage4_ra_mapping(mapper_root, problem, max_ii, registers, solver):
     metrics = {
         "mii": res.get("mII"),
         "horizon": last_per_ii.get("horizon"),
-        "sat_calls": res.get("mappings_tested"),
+        "mappings_tested": res.get("mappings_tested"),
         "mappings_blocked": res.get("mappings_blocked"),
         "sat_time_seconds": res.get("sat_time_seconds"),
         "ra_time_seconds": res.get("ra_time_seconds"),
@@ -113,7 +114,7 @@ def research_stage4_ra_mapping(mapper_root, problem, max_ii, registers, solver):
                 for n, (pe, t) in mapping.items()
             ],
             "folded_mapping": {str(n): list(v) for n, v in res["folded_mapping"].items()},
-            "register_allocation": res["register_allocation"],
+            "register_allocation_status": res["register_allocation"]["status"],
         }
         metrics.update(lb=res.get("mII"), ub=ii, proof_scope="M_abstract_full_ra_exact_min_ii")
         return witness, {"status": "MAPPED", "ii": ii, **metrics}
@@ -147,7 +148,7 @@ def main():
 
     candidate = json.loads(args.candidate.read_text())
     file_map = {role: getattr(args, role) for role in ROLES}
-    problem = load_ra_problem(candidate, args.row, args.architecture, file_map)
+    problem = load_ra_problem(candidate, args.row, args.architecture, file_map, register_count=args.registers)
     sys.path.extend(str(root) for root in args.dependency_root)
 
     cap = candidate["maximum_accepted_ii"]
diff --git a/docs/overnight/g3/test_original_ra_contract.py b/docs/overnight/g3/test_original_ra_contract.py
index ffa867a..41c2c5c 100644
--- a/docs/overnight/g3/test_original_ra_contract.py
+++ b/docs/overnight/g3/test_original_ra_contract.py
@@ -52,6 +52,8 @@ class OriginalRAContractTests(unittest.TestCase):
             mutated = dict(contract, runtime_comparable=True)
             with self.assertRaisesRegex(ValueError, "runtime_comparable"):
                 load_ra_problem(mutated, "bit-count1", arch, files)
+            with self.assertRaisesRegex(ValueError, "register_count"):
+                load_ra_problem(contract, "bit-count1", arch, files, register_count=5)
 
     def test_check_ra_witness_for_original_and_research(self):
         torus = {i: {((i // 4 + dr) % 4) * 4 + (i % 4 + dc) % 4
@@ -77,37 +79,62 @@ class OriginalRAContractTests(unittest.TestCase):
         with patch.object(sys, "path", sys.path.copy()), self.assertRaisesRegex(ValueError, "out of range"):
             check_ra_witness(problem, bad_reg, 50, 4, "original", RESEARCH)
 
+        bad_str_reg = deepcopy(orig_w)
+        bad_str_reg["instructions"][0]["registers"][1] = "R4"  # out of range for R=4
+        with patch.object(sys, "path", sys.path.copy()), self.assertRaisesRegex(ValueError, "named register"):
+            check_ra_witness(problem, bad_str_reg, 50, 4, "original", RESEARCH)
+
         no_asm = deepcopy(orig_w)
         no_asm["assembly_returned"] = False
         with patch.object(sys, "path", sys.path.copy()), self.assertRaisesRegex(ValueError, "assembly"):
             check_ra_witness(problem, no_asm, 50, 4, "original", RESEARCH)
 
-        # Research Stage 4 RA roundtrip (mocking pysat only during import of register_allocator_verified if needed)
+        # Research Stage 4 RA JSON serialization + check_ra_witness verification
+        from types import ModuleType
         horizon = 2
-        res_w = {
-            "ii": 2, "register_count": 4, "horizon": horizon,
-            "placements": [{"node": 0, "pe": 0, "cycle": 0, "time": 0},
-                           {"node": 1, "pe": 1, "cycle": 1, "time": 1}],
-            "folded_mapping": {"0": [0, 0, 0], "1": [1, 1, 0]},
-        }
-        fake_ra = Mock(
-            STATUS_PROVEN_FEASIBLE="PROVEN_FEASIBLE",
-            register_allocation=Mock(return_value={"model": "M_abstract", "status": "PROVEN_FEASIBLE", "proven_feasible": True}),
-        )
-        with patch.dict(sys.modules, {"src.register_allocator_verified": fake_ra}), \
-             patch.object(sys, "path", sys.path.copy()):
-            res2 = check_ra_witness(problem, res_w, 50, 4, "research-stage4-ra", RESEARCH)
+        folded = {0: (0, 0, 0), 1: (1, 1, 0)}
+        mapping = {0: (0, 0), 1: (1, 1)}
+        pysat_m = ModuleType("pysat.solvers")
+        pysat_m.Solver = Mock()
+        pysat_m.NoSuchSolverError = RuntimeError
+        pysolvers_m = ModuleType("pysolvers")
+        pysolvers_m.error = RuntimeError
+        with patch.dict(sys.modules, {"pysat": ModuleType("pysat"), "pysat.solvers": pysat_m, "pysolvers": pysolvers_m}), \
+             patch.object(sys, "path", [str(RESEARCH), *sys.path]):
+            from src import cgra_min_ii_verified as stage, register_allocator_verified as ra
+            alloc = ra.register_allocation(folded, problem[1], 2, 4, nodes=problem[0], connections=problem[2])
+            fixed_res = {
+                "status": ra.STATUS_PROVEN_FEASIBLE, "horizon": horizon,
+                "mapping": mapping, "folded_mapping": folded, "register_allocation": alloc,
+                "mappings_tested": 1, "mappings_blocked": 0, "sat_time_seconds": 0.0, "ra_time_seconds": 0.0,
+                "failure_reason": None,
+            }
+            with patch.object(stage, "solve_fixed_ii_with_ra", return_value=fixed_res):
+                res_w, rep = map_original_ra.research_stage4_ra_mapping(RESEARCH, problem, 50, 4, "g3")
+            serialized = json.loads(json.dumps(res_w))
+            self.assertEqual(rep["status"], "MAPPED")
+            self.assertEqual(rep["mappings_tested"], 1)
+            res2 = check_ra_witness(problem, serialized, 50, 4, "research-stage4-ra", RESEARCH)
         self.assertEqual(res2, {"status": "VALID_PRE_RA_WITNESS", "ra_scope": "M_abstract_full_ra_proven_feasible", "ii": 2})
 
-    def test_original_ra_fail_closed_when_generate_mapping_exits(self):
+    def test_original_empty_kernel_returns_unknown_and_exit0_fails_closed(self):
         dfg = Mock()
+        empty_mapper = Mock(II=2, schedule={}, kernel={})
+        empty_mapper.getKernel.return_value = {}
+        parser = Mock(getDFG=Mock(return_value=dfg))
+        file_map = {r: Path(f"f_{r}") for r in ROLES}
+        with patch.dict(sys.modules, {"main": Mock(Mapper=Mock(return_value=empty_mapper), Parser=Mock(return_value=parser),
+                                                  generateInstructions=Mock())}), \
+             patch.object(sys, "path", sys.path.copy()):
+            w_empty, rep_empty = map_original_ra.original_ra_mapping(Path("orig"), file_map, 4, "bit-count1", "t0")
+        self.assertIsNone(w_empty)
+        self.assertEqual(rep_empty["status"], "UNKNOWN")
+
         mapper = Mock(II=2, schedule={0: [0]}, kernel={0: {0: 0}})
         mapper.getKernel.return_value = mapper.kernel
         mapper.generateMapping.side_effect = SystemExit(0)
-        parser = Mock(getDFG=Mock(return_value=dfg))
         fake_main = Mock(Mapper=Mock(return_value=mapper), Parser=Mock(return_value=parser),
                          generateInstructions=Mock(return_value={0: []}))
-        file_map = {r: Path(f"f_{r}") for r in ROLES}
         with tempfile.TemporaryDirectory() as tmp, chdir(tmp), \
              patch.dict(sys.modules, {"main": fake_main}), \
              patch.object(sys, "path", sys.path.copy()):
diff --git a/docs/overnight/results/ingest_trials.py b/docs/overnight/results/ingest_trials.py
index 717da8a..e1c3184 100644
--- a/docs/overnight/results/ingest_trials.py
+++ b/docs/overnight/results/ingest_trials.py
@@ -121,7 +121,7 @@ def load_queue_records(raw_root: Path) -> list[dict]:
                 "proof_scope": adapter.get("proof_scope"),
                 "variables": adapter.get("placement_vars"),
                 "clauses": adapter.get("clauses"),
-                "SAT_calls": adapter.get("sat_calls"),
+                "SAT_calls": adapter.get("sat_calls") if adapter.get("sat_calls") is not None else adapter.get("mappings_tested"),
                 "unsat_calls": adapter.get("unsat_calls"),
                 "wall_s": result.get("execution_wall_seconds"),
                 "cpu_s": (cpu_usec / 1e6) if isinstance(cpu_usec, int) else None,
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
git: error: couldn't create cache file '/tmp/xcrun_db-RMJey1Xp' (errno=Operation not permitted)
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
git: error: couldn't create cache file '/tmp/xcrun_db-4DCHQIgS' (errno=Operation not permitted)
1ad9211ee1309a7ce98788cdf97515e04d164385
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
git: error: couldn't create cache file '/tmp/xcrun_db-PvEXNnQH' (errno=Operation not permitted)
git: warning: confstr() failed with code 5: couldn't get path of DARWIN_USER_TEMP_DIR; using /tmp instead
git: error: couldn't create cache file '/tmp/xcrun_db-UBrKsP3N' (errno=Operation not permitted)

exec
/bin/zsh -lc "python3 -I -S -B -c 'import runpy,sys; sys.path.insert(0,\"docs/overnight/g3\"); sys.argv=[\"test_original_ra_contract.py\",\"-v\"]; runpy.run_path(\"docs/overnight/g3/test_original_ra_contract.py\",run_name=\"__main__\")'" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 exited 1 in 191ms:
test_all_42_legacy_artifacts_and_scope_checks (__main__.OriginalRAContractTests.test_all_42_legacy_artifacts_and_scope_checks) ... ERROR
test_check_ra_witness_for_original_and_research (__main__.OriginalRAContractTests.test_check_ra_witness_for_original_and_research) ... ERROR
test_original_empty_kernel_returns_unknown_and_exit0_fails_closed (__main__.OriginalRAContractTests.test_original_empty_kernel_returns_unknown_and_exit0_fails_closed) ... ERROR

======================================================================
ERROR: test_all_42_legacy_artifacts_and_scope_checks (__main__.OriginalRAContractTests.test_all_42_legacy_artifacts_and_scope_checks)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "docs/overnight/g3/test_original_ra_contract.py", line 37, in test_all_42_legacy_artifacts_and_scope_checks
    with tempfile.TemporaryDirectory() as tmp:
         ~~~~~~~~~~~~~~~~~~~~~~~~~~~^^
  File "/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/tempfile.py", line 961, in __init__
    self.name = mkdtemp(suffix, prefix, dir)
                ~~~~~~~^^^^^^^^^^^^^^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/tempfile.py", line 424, in mkdtemp
    prefix, suffix, dir, output_type = _sanitize_params(prefix, suffix, dir)
                                       ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/tempfile.py", line 128, in _sanitize_params
    dir = gettempdir()
  File "/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/tempfile.py", line 366, in gettempdir
    return _os.fsdecode(_gettempdir())
                        ~~~~~~~~~~~^^
  File "/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/tempfile.py", line 359, in _gettempdir
    tempdir = _get_default_tempdir()
  File "/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/tempfile.py", line 223, in _get_default_tempdir
    raise FileNotFoundError(_errno.ENOENT,
                            "No usable temporary directory found in %s" %
                            dirlist)
FileNotFoundError: [Errno 2] No usable temporary directory found in ['/var/folders/5t/dty1v4457ngdn2_ynkfn14f40000gn/T/', '/tmp', '/var/tmp', '/usr/tmp', '/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree']

======================================================================
ERROR: test_check_ra_witness_for_original_and_research (__main__.OriginalRAContractTests.test_check_ra_witness_for_original_and_research)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "docs/overnight/g3/test_original_ra_contract.py", line 117, in test_check_ra_witness_for_original_and_research
    res2 = check_ra_witness(problem, serialized, 50, 4, "research-stage4-ra", RESEARCH)
  File "/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree/docs/overnight/g3/check_ra_witness.py", line 150, in check_ra_witness
    require(folded[n] == (pe, (t - horizon) % ii, (horizon - 1 - t) // ii),
    ~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
            "folded_mapping disagrees with absolute placements")
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree/docs/overnight/g3/check_ra_witness.py", line 17, in require
    raise ValueError(message)
ValueError: folded_mapping disagrees with absolute placements

======================================================================
ERROR: test_original_empty_kernel_returns_unknown_and_exit0_fails_closed (__main__.OriginalRAContractTests.test_original_empty_kernel_returns_unknown_and_exit0_fails_closed)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "docs/overnight/g3/test_original_ra_contract.py", line 138, in test_original_empty_kernel_returns_unknown_and_exit0_fails_closed
    with tempfile.TemporaryDirectory() as tmp, chdir(tmp), \
         ~~~~~~~~~~~~~~~~~~~~~~~~~~~^^
  File "/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/tempfile.py", line 961, in __init__
    self.name = mkdtemp(suffix, prefix, dir)
                ~~~~~~~^^^^^^^^^^^^^^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/tempfile.py", line 424, in mkdtemp
    prefix, suffix, dir, output_type = _sanitize_params(prefix, suffix, dir)
                                       ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/tempfile.py", line 128, in _sanitize_params
    dir = gettempdir()
  File "/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/tempfile.py", line 366, in gettempdir
    return _os.fsdecode(_gettempdir())
                        ~~~~~~~~~~~^^
  File "/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/tempfile.py", line 359, in _gettempdir
    tempdir = _get_default_tempdir()
  File "/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/tempfile.py", line 223, in _get_default_tempdir
    raise FileNotFoundError(_errno.ENOENT,
                            "No usable temporary directory found in %s" %
                            dirlist)
FileNotFoundError: [Errno 2] No usable temporary directory found in ['/var/folders/5t/dty1v4457ngdn2_ynkfn14f40000gn/T/', '/tmp', '/var/tmp', '/usr/tmp', '/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree']

----------------------------------------------------------------------
Ran 3 tests in 0.021s

FAILED (errors=3)

exec
/bin/zsh -lc "nl -ba docs/overnight/g3/map_original_ra.py | sed -n '1,200p'; rg -n 'def .*fold|folded_mapping|def solve_fixed_ii_with_ra|def find_min' src/cgra_min_ii_verified.py; rg -n 'def register_allocation|pysat|return |allocation' src/register_allocator_verified.py | tail -70; rg -n '\"register_counts\"' -A4 docs/overnight/g3/original_ra_candidate.json; ls -ad ../upstream-lite /opt/homebrew/lib/python*/site-packages /Library/Frameworks/Python.framework/Versions/*/lib/python*/site-packages 2>/dev/null" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 exited 1 in 0ms:
     1	"""Thin full-RA adapter for SAT-MapIt Original (4c2b0945) vs Research Stage 4 (solve_minimum_ii)."""
     2	
     3	import argparse
     4	import json
     5	from pathlib import Path
     6	import sys
     7	
     8	sys.path.insert(0, str(Path(__file__).resolve().parent))
     9	from check_ra_witness import ROLES, load_ra_problem, require
    10	
    11	
    12	def original_ra_mapping(mapper_root, file_map, registers, row_id, trial_id):
    13	    sys.path.insert(0, str(mapper_root / "Mapper"))
    14	    from main import Mapper, Parser, generateInstructions
    15	
    16	    parser = Parser()
    17	    parser.parseNodeFile(str(file_map["nodes"]))
    18	    parser.parseEdgeFile(str(file_map["edges"]))
    19	    parser.parseLiveInNodeFile(str(file_map["liveinnodes"]))
    20	    parser.parseLiveOutNodeFile(str(file_map["liveoutnodes"]))
    21	    parser.parseLiveInEdgeFile(str(file_map["livein_edges"]))
    22	    parser.parseLiveOutEdgeFile(str(file_map["liveout_edges"]))
    23	    parser.parseConstantsFile(str(file_map["constants"]))
    24	
    25	    dfg = parser.getDFG()
    26	    mapper = Mapper(4, 4, registers, dfg, row_id)
    27	    mapper.findMapping()
    28	    kernel = mapper.getKernel()
    29	    if not kernel or not any(kernel.values()):
    30	        return None, {"status": "UNKNOWN", "reason": "Original returned without a kernel"}
    31	
    32	    ii = mapper.II
    33	    require(type(ii) is int and ii > 0, "Original returned without positive II")
    34	    times = {}
    35	    for time, nodes in mapper.schedule.items():
    36	        for node in nodes:
    37	            require(node not in times, "duplicate node in Original schedule")
    38	            times[node] = time
    39	    placements = [
    40	        {"node": node, "pe": pe, "cycle": cycle, "time": times[node]}
    41	        for cycle, row in kernel.items() for pe, node in row.items()
    42	    ]
    43	    require(len(placements) == len(times), "Original kernel and schedule lengths differ")
    44	
    45	    # Upstream RegisterAllocator/printAssembly may invoke exit(0) on coloring failure.
    46	    # Write a fail-closed marker first; overwrite with MAPPED only if both return cleanly.
    47	    Path("adapter-result.json").write_text(json.dumps({
    48	        "trial_id": trial_id,
    49	        "validation": "NOT_EVALUATED",
    50	        "status": "UNKNOWN",
    51	        "ii": ii,
    52	        "reason": "Original exited inside RegisterAllocator or printAssembly before returning",
    53	    }, indent=2) + "\n")
    54	
    55	    instructions = generateInstructions(kernel, dfg)
    56	    mapper.generateMapping(instructions)
    57	    mapper.printAssembly()
    58	
    59	    inst_rows = [
    60	        {"node": inst.id, "pe": inst.pe, "cycle": inst.time,
    61	         "registers": [inst.outreg, inst.opA, inst.opB, inst.muxflag]}
    62	        for per_pe in instructions.values() for inst in per_pe
    63	    ]
    64	    witness = {
    65	        "ii": ii,
    66	        "register_count": registers,
    67	        "placements": placements,
    68	        "register_allocation_returned": True,
    69	        "assembly_returned": True,
    70	        "instructions": inst_rows,
    71	    }
    72	    return witness, {
    73	        "status": "MAPPED",
    74	        "ii": ii,
    75	        "proof_scope": "original_first_sat_with_ra_and_assembly",
    76	    }
    77	
    78	
    79	def research_stage4_ra_mapping(mapper_root, problem, max_ii, registers, solver):
    80	    sys.path.insert(0, str(mapper_root))
    81	    from src.cgra_min_ii_verified import SEARCH_LIMIT_REACHED, solve_minimum_ii
    82	    from src.register_allocator_verified import (
    83	        STATUS_CONSERVATIVE_REJECT,
    84	        STATUS_PROVEN_FEASIBLE,
    85	        STATUS_PROVEN_INFEASIBLE,
    86	        STATUS_TIMEOUT,
    87	        STATUS_UNKNOWN,
    88	        STATUS_UNSUPPORTED,
    89	    )
    90	
    91	    nodes, edges, connections = problem
    92	    res = solve_minimum_ii(nodes, edges, connections, registers, max_II=max_ii, solver_name=solver)
    93	    examined = res.get("examined_ii") or []
    94	    last_per_ii = res.get("per_ii_results", {}).get(examined[-1], {}) if examined else {}
    95	    metrics = {
    96	        "mii": res.get("mII"),
    97	        "horizon": last_per_ii.get("horizon"),
    98	        "mappings_tested": res.get("mappings_tested"),
    99	        "mappings_blocked": res.get("mappings_blocked"),
   100	        "sat_time_seconds": res.get("sat_time_seconds"),
   101	        "ra_time_seconds": res.get("ra_time_seconds"),
   102	        "examined_ii": examined,
   103	    }
   104	    status = res.get("status")
   105	    if status == STATUS_PROVEN_FEASIBLE:
   106	        ii = res["minimum_ii"]
   107	        mapping = res["mapping"]
   108	        witness = {
   109	            "ii": ii,
   110	            "register_count": registers,
   111	            "horizon": last_per_ii.get("horizon"),
   112	            "placements": [
   113	                {"node": n, "pe": pe, "cycle": t % ii, "time": t}
   114	                for n, (pe, t) in mapping.items()
   115	            ],
   116	            "folded_mapping": {str(n): list(v) for n, v in res["folded_mapping"].items()},
   117	            "register_allocation_status": res["register_allocation"]["status"],
   118	        }
   119	        metrics.update(lb=res.get("mII"), ub=ii, proof_scope="M_abstract_full_ra_exact_min_ii")
   120	        return witness, {"status": "MAPPED", "ii": ii, **metrics}
   121	    if status == SEARCH_LIMIT_REACHED:
   122	        metrics.update(lb=max(res.get("mII") or 1, max_ii + 1),
   123	                       reason=res.get("failure_reason") or "Stage 4 RA exhausted II cap")
   124	        return None, {"status": "II_LIMIT", **metrics}
   125	    if status == STATUS_PROVEN_INFEASIBLE:
   126	        metrics.update(reason=res.get("failure_reason") or "Proven infeasible")
   127	        return None, {"status": "PROVEN_INFEASIBLE", **metrics}
   128	    mapped_status = "UNSUPPORTED" if status == STATUS_UNSUPPORTED else "UNKNOWN"
   129	    if status in (STATUS_TIMEOUT, STATUS_CONSERVATIVE_REJECT, STATUS_UNKNOWN):
   130	        mapped_status = "UNKNOWN"
   131	    metrics.update(reason=res.get("failure_reason") or status)
   132	    return None, {"status": mapped_status, **metrics}
   133	
   134	
   135	def main():
   136	    parser = argparse.ArgumentParser(description=__doc__)
   137	    parser.add_argument("--candidate", type=Path, required=True)
   138	    parser.add_argument("--row", required=True)
   139	    parser.add_argument("--architecture", type=Path, required=True)
   140	    for role in ROLES:
   141	        parser.add_argument(f"--{role.replace('_', '-')}", type=Path, required=True)
   142	    parser.add_argument("--registers", type=int, required=True)
   143	    parser.add_argument("--tool", choices=("original", "research-stage4-ra"), required=True)
   144	    parser.add_argument("--mapper-root", type=Path, required=True)
   145	    parser.add_argument("--dependency-root", type=Path, action="append", default=[])
   146	    parser.add_argument("--trial-id", required=True)
   147	    args = parser.parse_args()
   148	
   149	    candidate = json.loads(args.candidate.read_text())
   150	    file_map = {role: getattr(args, role) for role in ROLES}
   151	    problem = load_ra_problem(candidate, args.row, args.architecture, file_map, register_count=args.registers)
   152	    sys.path.extend(str(root) for root in args.dependency_root)
   153	
   154	    cap = candidate["maximum_accepted_ii"]
   155	    if args.tool == "original":
   156	        witness, report_extra = original_ra_mapping(
   157	            args.mapper_root, file_map, args.registers, args.row, args.trial_id
   158	        )
   159	    else:
   160	        witness, report_extra = research_stage4_ra_mapping(
   161	            args.mapper_root, problem, cap, args.registers, candidate["research"]["solver"]
   162	        )
   163	
   164	    report = {"trial_id": args.trial_id, "validation": "NOT_EVALUATED", **report_extra}
   165	    if witness is not None and witness["ii"] > cap:
   166	        report.update(status="II_LIMIT", reason="Witness II exceeded cap", observed_ii=witness["ii"])
   167	        witness = None
   168	    if witness is not None:
   169	        Path("placement-witness.json").write_text(json.dumps(witness, indent=2) + "\n")
   170	    Path("adapter-result.json").write_text(json.dumps(report, indent=2) + "\n")
   171	
   172	
   173	if __name__ == "__main__":
   174	    main()
118:def solve_fixed_ii_with_ra(
133:        "folded_mapping": None,
189:                  folded_mapping=folded, register_allocation=allocation)
217:            folded_mapping = {}
225:                folded_mapping[node] = (pe, cycle, iteration)
229:                folded_mapping, edges, II, register_count, nodes=nodes,
240:                result.update(status=status, mapping=mapping, folded_mapping=folded_mapping,
276:        "folded_mapping": None,
302:        for key in ("status", "mapping", "folded_mapping", "register_allocation", "failure_reason"):
55:        return "M_isa_general" if self.ir_preserves_or else "M_isa_conservative"
59:    return isinstance(value, int) and not isinstance(value, bool)
72:        return t_d + distance * II - t_s
77:        return (its - itd + distance) * II + cd - cs
79:        return (itd - its + distance) * II + cd - cs
84:    """Validate mapping and return normalized ``node -> (pe, cycle, loc_tuple)``."""
135:    return normalized
143:    return kernel
150:    return [(cycle_s + k) % II for k in range(1, delta)]
163:        return True
166:        return False
169:        return True
173:            return True
174:    return False
218:    return validated
248:    return live_ranges, ir_edges, cross_pe_or_producers
263:            return False
265:        return True
276:                return True
279:                return True
280:    return False
301:    return graphs
307:        return False
310:            return False
313:                return False
314:    return True
326:        return {"status": STATUS_PROVEN_FEASIBLE, "coloring": {}}
328:        return {"status": STATUS_PROVEN_INFEASIBLE, "coloring": None}
332:            return {"status": STATUS_PROVEN_INFEASIBLE, "coloring": None}
336:    allocation = {}
344:            if u in allocation:
346:            sat = len({allocation[v] for v in graph[u] if v in allocation})
351:        return best
357:            return False
358:        if len(allocation) == len(nodes):
359:            return True
362:        forbidden = {allocation[v] for v in graph[u] if v in allocation}
367:            allocation[u] = reg
369:                return True
370:            del allocation[u]
372:                return False
373:        return False
376:        if not verify_coloring(graph, allocation, register_count):
378:        return {"status": STATUS_PROVEN_FEASIBLE, "coloring": dict(allocation)}
381:        return {"status": STATUS_TIMEOUT, "coloring": None}
382:    return {"status": STATUS_PROVEN_INFEASIBLE, "coloring": None}
385:def assign_registers(normalized_mapping, validated_edges, allocation, ir_edges, hw=HardwareSpec()):
388:    for _, pe_alloc in allocation.items():
401:            assignments[key] = {"type": "IR", "pe": pe_s, "register": allocation[pe_s][u]}
407:    return assignments, outregs
422:        return {
529:            return {
542:            return {
557:    allocation = {}
570:            allocation.setdefault(pe, {})[u] = assigned_r
581:    return {
591:        "allocation": allocation,
597:def register_allocation(
608:    """Run verified steady-state register allocation.
636:        return _solve_general_single_destination(
649:                return {
664:            return {
678:    allocation = {}
684:            return {
698:                return {
710:            return {
722:        allocation[pe] = res["coloring"]
725:        normalized, validated_edges, allocation, ir_edges, hw=hw
728:    return {
738:        "allocation": allocation,
24:  "register_counts": [
25-    4,
26-    10
27-  ],
28-  "outcome_scope": "full-RA mapping (Original partial physical RA+assembly vs Research M_abstract proven-feasible RA)",
/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/site-packages
/Library/Frameworks/Python.framework/Versions/3.15/lib/python3.15/site-packages
/Library/Frameworks/Python.framework/Versions/Current/lib/python3.15/site-packages
/opt/homebrew/lib/python3.13/site-packages

codex
The Research round-trip test fails before the checker reaches register allocation. I’ll trace the II and folded placement it receives, then run an independent round-trip to distinguish a test fixture error from an adapter bug.
exec
/bin/zsh -lc "sed -n '1,110p;145,250p;255,333p' src/cgra_min_ii_verified.py; sed -n '597,750p' src/register_allocator_verified.py; rg -n 'SAT_calls|mappings_tested' docs/overnight/results --glob '*.py'; ls -d /opt/homebrew/lib/python*/site-packages/*sat* /Library/Frameworks/Python.framework/Versions/*/lib/python*/site-packages/*sat* /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/* 2>/dev/null" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 exited 1 in 0ms:
"""Exact register-aware II search under the Stage 3 M_abstract contract."""

from collections import deque
from time import perf_counter

from pysolvers import error as SatBackendError
from pysat.solvers import NoSuchSolverError, Solver

from src.cgra_fixed_ii_verified import build_fixed_ii_problem, decode_mapping, sufficient_horizon
from src.minimum_ii_domain import build_offset_problem, offset_time_domains, recurrence_cycles
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_CONSERVATIVE_REJECT,
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_TIMEOUT,
    STATUS_UNKNOWN,
    STATUS_UNSUPPORTED,
    register_allocation,
)

SEARCH_LIMIT_REACHED = "SEARCH_LIMIT_REACHED"
LEGACY_DOMAIN_PLACEMENTS = 20_000


# ==================================================
# 1. Input contract and lower bounds
# ==================================================


def _check_int(value, minimum, name):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


def _checked_graph(nodes, edges):
    nodes = tuple(nodes)
    edges = tuple(tuple(edge) for edge in edges)
    successors = {node: [] for node in nodes}
    indegree = dict.fromkeys(nodes, 0)
    if len(successors) != len(nodes):
        raise ValueError("nodes must be unique")
    for source, destination, distance in edges:
        _check_int(distance, 0, "distance")
        if source not in successors or destination not in successors:
            raise ValueError("edge endpoint is not in nodes")
        if distance == 0:
            successors[source].append(destination)
            indegree[destination] += 1

    ready = deque(node for node in nodes if indegree[node] == 0)
    visited = 0
    while ready:
        node = ready.popleft()
        visited += 1
        for destination in successors[node]:
            indegree[destination] -= 1
            if indegree[destination] == 0:
                ready.append(destination)
    if visited != len(nodes):
        raise ValueError("zero-distance dependencies must form a DAG")
    return nodes, edges


def _checked_connections(connections):
    links = {pe: set(neighbors) for pe, neighbors in connections.items()}
    _check_int(len(links), 1, "PE count")
    for pe, neighbors in links.items():
        if isinstance(pe, bool) or not isinstance(pe, int):
            raise ValueError("PE identifiers must be integers")
        if neighbors - links.keys():
            raise ValueError("connection endpoint is not a PE")
    return links


def compute_res_ii(node_count, pe_count):
    """Return ceil(node_count / pe_count) with exact integer arithmetic."""
    _check_int(node_count, 0, "node_count")
    _check_int(pe_count, 1, "pe_count")
    return (node_count + pe_count - 1) // pe_count


def compute_rec_ii(nodes, edges):
    """Return the maximum rounded recurrence ratio for unit latencies."""
    nodes, edges = _checked_graph(nodes, edges)
    cycles = recurrence_cycles(nodes, edges, dict.fromkeys(nodes, 1))
    return max(((latency + distance - 1) // distance
                for latency, distance in cycles), default=0)


def compute_mii(nodes, edges, pe_count):
    nodes = tuple(nodes)
    return max(1, compute_res_ii(len(nodes), pe_count), compute_rec_ii(nodes, edges))


# ==================================================
# 2. Project SAT models onto exactly one placement per operation
# ==================================================


def get_selected_literals(model, var_info, nodes):
    selected = [literal for literal in model if literal > 0 and literal in var_info]
    selected_nodes = {var_info[literal][0] for literal in selected}
    if selected_nodes != set(nodes) or len(selected) != len(selected_nodes):
        raise ValueError("SAT model must select exactly one placement per node")
    return selected


def build_blocking_clause(selected_literals):
    return [-literal for literal in selected_literals]
        if legacy_horizon * placement_count <= LEGACY_DOMAIN_PLACEMENTS:
            problem = build_fixed_ii_problem(nodes, edges, connections, II)
        else:
            domains, horizon = offset_time_domains(nodes, edges, II)
            # At II=1 a one-slot trial can certify feasibility without a large CNF.
            if II == 1 and len(nodes) <= len(connections) and placement_count > LEGACY_DOMAIN_PLACEMENTS:
                if _try_one_slot_witness(
                    result, nodes, edges, connections, register_count, domains, horizon,
                    ra_timeout_seconds,
                ):
                    result["total_time_seconds"] = perf_counter() - start
                    return result
            problem = build_offset_problem(nodes, edges, connections, II, domains, horizon)
        result["horizon"] = problem["horizon"]
        _search_mappings(result, problem, nodes, edges, connections, register_count,
                         solver_name, ra_timeout_seconds)
    except NoSuchSolverError as error:
        result.update(status=STATUS_UNSUPPORTED, failure_reason=f"SAT_BACKEND: {error}")
    except SatBackendError as error:
        result.update(status=STATUS_UNKNOWN, failure_reason=f"SAT_BACKEND: {error}")
    except (MemoryError, OverflowError, RecursionError) as error:
        result.update(status=STATUS_UNKNOWN, failure_reason=f"RESOURCE_LIMIT: {type(error).__name__}")

    result["total_time_seconds"] = perf_counter() - start
    return result


def _try_one_slot_witness(result, nodes, edges, connections, register_count, domains, horizon,
                          ra_timeout_seconds):
    mapping = {node: (pe, domains[node][0]) for node, pe in zip(nodes, connections)}
    valid, _ = validate_mapping(nodes, edges, connections, 1, mapping)
    if not valid:
        return False
    folded = {node: (pe, 0, horizon - 1 - time) for node, (pe, time) in mapping.items()}
    started = perf_counter()
    allocation = register_allocation(folded, edges, 1, register_count, nodes=nodes,
                                     connections=connections, timeout_seconds=ra_timeout_seconds)
    result["ra_time_seconds"] += perf_counter() - started
    result["mappings_tested"] += 1
    if (allocation.get("model") != "M_abstract"
            or allocation.get("status") != STATUS_PROVEN_FEASIBLE
            or allocation.get("proven_feasible") is not True):
        return False
    result.update(status=STATUS_PROVEN_FEASIBLE, horizon=horizon, mapping=mapping,
                  folded_mapping=folded, register_allocation=allocation)
    return True


def _search_mappings(result, problem, nodes, edges, connections, register_count,
                     solver_name, ra_timeout_seconds):
    II = result["II"]
    var_info = problem["var_info"]
    horizon = problem["horizon"]
    with Solver(name=solver_name, bootstrap_with=problem["clauses"]) as solver:
        while True:
            started = perf_counter()
            sat = solver.solve()
            result["sat_time_seconds"] += perf_counter() - started
            if sat is False:
                result.update(status=STATUS_PROVEN_INFEASIBLE,
                              failure_reason="FIXED_II_EXHAUSTED")
                break
            if sat is not True:
                result["failure_reason"] = "SAT_UNRESOLVED"
                break

            selected = get_selected_literals(solver.get_model(), var_info, nodes)
            mapping = decode_mapping(selected, var_info, II, horizon)
            valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
            if not valid:
                raise AssertionError(f"SAT decoder produced an invalid mapping: {reasons}")

            folded_mapping = {}
            for literal in selected:
                node, pe, cycle, iteration = var_info[literal]
                abs_pe, absolute_time = mapping[node]
                expected = (abs_pe, (absolute_time - horizon) % II,
                            (horizon - 1 - absolute_time) // II)
                if (pe, cycle, iteration) != expected:
                    raise AssertionError("folded mapping disagrees with absolute mapping")
                folded_mapping[node] = (pe, cycle, iteration)

            started = perf_counter()
            allocation = register_allocation(
                folded_mapping, edges, II, register_count, nodes=nodes,
                connections=connections, timeout_seconds=ra_timeout_seconds,
            )
            result["ra_time_seconds"] += perf_counter() - started
            result["mappings_tested"] += 1

            status = allocation.get("status")
            if allocation.get("model") != "M_abstract":
                result["failure_reason"] = "RA_MODEL_UNVERIFIED"
                break
            if status == STATUS_PROVEN_FEASIBLE and allocation.get("proven_feasible") is True:
                result.update(status=status, mapping=mapping, folded_mapping=folded_mapping,
                              register_allocation=allocation)
                break
            if status == STATUS_PROVEN_INFEASIBLE and allocation.get("proven_infeasible") is True:
                solver.add_clause(build_blocking_clause(selected))
                result["mappings_blocked"] += 1
                continue
            if status in (STATUS_TIMEOUT, STATUS_UNKNOWN, STATUS_UNSUPPORTED,
                          STATUS_CONSERVATIVE_REJECT):
                result["status"] = status
            result["failure_reason"] = allocation.get("failure_reason") or "RA_UNRESOLVED"
# 4. Search II in increasing order
# ==================================================


def solve_minimum_ii(
    nodes, edges, connections, register_count, *, max_II=None,
    solver_name="g3", ra_timeout_seconds=None,
):
    """Return a certified minimum, the first unresolved II, or a bounded limit."""
    start = perf_counter()
    _check_int(register_count, 0, "register_count")
    if max_II is not None:
        _check_int(max_II, 1, "max_II")
    nodes = tuple(nodes)
    edges = tuple(tuple(edge) for edge in edges)
    connections = _checked_connections(connections)
    lower_bound = compute_mii(nodes, edges, len(connections))
    result = {
        "status": SEARCH_LIMIT_REACHED,
        "minimum_ii": None,
        "mapping": None,
        "folded_mapping": None,
        "register_allocation": None,
        "mII": lower_bound,
        "max_II": max_II,
        "examined_ii": [],
        "per_ii_results": {},
        "mappings_tested": 0,
        "mappings_blocked": 0,
        "sat_time_seconds": 0.0,
        "ra_time_seconds": 0.0,
        "failure_reason": "BOUNDED_RANGE_EXHAUSTED",
    }
    II = lower_bound
    while max_II is None or II <= max_II:
        fixed = solve_fixed_ii_with_ra(
            nodes, edges, connections, II, register_count,
            solver_name=solver_name, ra_timeout_seconds=ra_timeout_seconds,
        )
        result["examined_ii"].append(II)
        result["per_ii_results"][II] = fixed
        for key in ("mappings_tested", "mappings_blocked", "sat_time_seconds", "ra_time_seconds"):
            result[key] += fixed[key]

        if fixed["status"] == STATUS_PROVEN_INFEASIBLE:
            II += 1
            continue
        for key in ("status", "mapping", "folded_mapping", "register_allocation", "failure_reason"):
            result[key] = fixed[key]
        if fixed["status"] == STATUS_PROVEN_FEASIBLE:
            result["minimum_ii"] = II
        break

    result["total_time_seconds"] = perf_counter() - start
    return result


if __name__ == "__main__":
    example = solve_minimum_ii(
        ["A", "B", "X", "Y"], [("A", "B", 0), ("X", "Y", 0)],
        {0: set()}, 1, max_II=4,
    )
    print(example["status"], example["minimum_ii"], example["mapping"])
def register_allocation(
    mapping,
    edges,
    II,
    register_count,
    nodes=None,
    connections=None,
    iteration_convention="reverse",
    hardware_model=None,
    timeout_seconds=None,
):
    """Run verified steady-state register allocation.

    Returns a dictionary containing explicit status and provenance flags:
    - ``status``: ``"PROVEN_FEASIBLE"`` | ``"PROVEN_INFEASIBLE"`` | ``"CONSERVATIVE_REJECT"``
      | ``"UNSUPPORTED"`` | ``"TIMEOUT"`` | ``"UNKNOWN"``
    - ``success``: ``True`` (proven feasible), ``False`` (proven infeasible), or ``None``
      (conservative rejection / unsupported / timeout / unknown)
    - ``proven_feasible`` / ``proven_infeasible``: strict booleans
    """
    hw = HardwareSpec() if hardware_model is None else hardware_model
    if not _is_strict_int(register_count) or register_count < 0:
        raise ValueError("register_count must be a non-negative integer")

    normalized = normalize_mapping(
        mapping, II, convention=iteration_convention, nodes=nodes, connections=connections
    )
    kernel = build_kernel(normalized, II)
    validated_edges = validate_edges(
        normalized,
        edges,
        kernel,
        II,
        connections=connections,
        convention=iteration_convention,
        hw=hw,
    )

    if hw.output_write_mode == "single_destination" and hw.ir_preserves_or:
        return _solve_general_single_destination(
            normalized, validated_edges, kernel, II, register_count, hw, timeout_seconds
        )

    live_ranges, ir_edges, cross_pe_or_producers = build_live_ranges(
        normalized, validated_edges, kernel, II, hw=hw
    )

    if hw.output_write_mode == "single_destination":
        ir_producers = {u for pe_ranges in live_ranges.values() for u in pe_ranges}
        conflicts = sorted(ir_producers & cross_pe_or_producers, key=str)
        if conflicts:
            if register_count == 0:
                return {
                    "success": False,
                    "proven_feasible": False,
                    "proven_infeasible": True,
                    "status": STATUS_PROVEN_INFEASIBLE,
                    "failure_reason": "INSUFFICIENT_REGISTERS",
                    "conflicting_producers": conflicts,
                    "model": hw.model_name,
                    "kernel": kernel,
                    "live_ranges": live_ranges,
                    "graphs": {},
                }
            # Under restricted clobbering, this cannot proceed; under general single-dest
            # hardware (ir_preserves_or=True), dummy IR writes might spare OR, so classify
            # as CONSERVATIVE_REJECT (never PROVEN_INFEASIBLE for general single-dest).
            return {
                "success": None,
                "proven_feasible": False,
                "proven_infeasible": False,
                "status": STATUS_CONSERVATIVE_REJECT,
                "failure_reason": "SIMULTANEOUS_OR_IR_CONSERVATIVE_CONFLICT",
                "conflicting_producers": conflicts,
                "model": hw.model_name,
                "kernel": kernel,
                "live_ranges": live_ranges,
                "graphs": {},
            }

    graphs = build_interference_graphs(live_ranges, II, hw=hw)
    allocation = {}
    for pe in sorted(graphs):
        res = color_interference_graph(
            graphs[pe], register_count, timeout_seconds=timeout_seconds
        )
        if res["status"] == STATUS_TIMEOUT:
            return {
                "success": None,
                "proven_feasible": False,
                "proven_infeasible": False,
                "status": STATUS_TIMEOUT,
                "failure_reason": "COLORING_TIMEOUT",
                "failed_pe": pe,
                "model": hw.model_name,
                "kernel": kernel,
                "live_ranges": live_ranges,
                "graphs": graphs,
            }
        if res["status"] == STATUS_PROVEN_INFEASIBLE:
            if hw.output_write_mode == "single_destination" and register_count > 0:
                return {
                    "success": None,
                    "proven_feasible": False,
                    "proven_infeasible": False,
                    "status": STATUS_CONSERVATIVE_REJECT,
                    "failure_reason": "CONSERVATIVE_COLORING_FAILURE",
                    "failed_pe": pe,
                    "model": hw.model_name,
                    "kernel": kernel,
                    "live_ranges": live_ranges,
                    "graphs": graphs,
                }
            return {
                "success": False,
                "proven_feasible": False,
                "proven_infeasible": True,
                "status": STATUS_PROVEN_INFEASIBLE,
                "failure_reason": "INSUFFICIENT_REGISTERS",
                "failed_pe": pe,
                "model": hw.model_name,
                "kernel": kernel,
                "live_ranges": live_ranges,
                "graphs": graphs,
            }
        allocation[pe] = res["coloring"]

    assignments, outregs = assign_registers(
        normalized, validated_edges, allocation, ir_edges, hw=hw
    )

    return {
        "success": True,
        "proven_feasible": True,
        "proven_infeasible": False,
        "status": STATUS_PROVEN_FEASIBLE,
        "failure_reason": None,
        "model": hw.model_name,
        "kernel": kernel,
        "live_ranges": live_ranges,
        "graphs": graphs,
        "allocation": allocation,
        "outregs": outregs,
        "assignments": assignments,
    }
docs/overnight/results/ingest_trials.py:124:                "SAT_calls": adapter.get("sat_calls") if adapter.get("sat_calls") is not None else adapter.get("mappings_tested"),
docs/overnight/results/prepare_results.py:211:            calls_list = [r["SAT_calls"] for r in valid_recs if r["SAT_calls"] is not None]
docs/overnight/results/prepare_results.py:220:                "SAT_calls": calls_list[0] if calls_list else None,
docs/overnight/results/prepare_results.py:254:            a["II"], None, a["UB"], a["status"], a["vars"], a["clauses"], a["SAT_calls"], a["validated"], a["total"], a["med_s"], a["iqr_s"],
docs/overnight/results/prepare_results.py:255:            r["II"], r["LB"], r["UB"], r["status"], r["vars"], r["clauses"], r["SAT_calls"], r["validated"], r["total"], r["med_s"], r["iqr_s"],
docs/overnight/results/prepare_results.py:427:        *[(method, [f"{prefix}_{item}" for item in words("II LB UB status vars clauses SAT_calls validated_trials total_trials median_s IQR_s")])
docs/overnight/results/prepare_results.py:479:            r["variables"], None, r["clauses"], r["SAT_calls"], r["unsat_calls"],
docs/overnight/results/prepare_results.py:480:            1 if r["status"] == "UNKNOWN" else (0 if r["mapper"] == "research" and r["SAT_calls"] is not None else None),
docs/overnight/results/prepare_results.py:485:        "run_id mapper metric_scope variables constraints CNF_clauses SAT_calls UNSAT_calls UNKNOWN_calls encoding_s solve_s register_allocation_s peak_rss_KiB",
docs/overnight/results/prepare_results.py:498:        "vm_identity environment_sha256 started_utc ended_utc exit_code status II LB UB variables clauses SAT_calls "
docs/overnight/results/prepare_results.py:510:            r["II"], r["LB"], r["UB"], r["variables"], r["clauses"], r["SAT_calls"],
zsh:1: no matches found: /opt/homebrew/lib/python*/site-packages/*sat*

exec
/bin/zsh -lc "find /opt/homebrew/lib /Library/Frameworks/Python.framework/Versions /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch -maxdepth 7 \\( -name 'pysat' -o -name 'upstream-lite' -o -name 'SAT-MapIt-Lite' \\) -print 2>/dev/null; nl -ba src/cgra_min_ii_verified.py | sed -n '172,195p;289,309p'; nl -ba docs/overnight/results/ingest_trials.py | sed -n '118,129p'" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 316ms:
   172	def _try_one_slot_witness(result, nodes, edges, connections, register_count, domains, horizon,
   173	                          ra_timeout_seconds):
   174	    mapping = {node: (pe, domains[node][0]) for node, pe in zip(nodes, connections)}
   175	    valid, _ = validate_mapping(nodes, edges, connections, 1, mapping)
   176	    if not valid:
   177	        return False
   178	    folded = {node: (pe, 0, horizon - 1 - time) for node, (pe, time) in mapping.items()}
   179	    started = perf_counter()
   180	    allocation = register_allocation(folded, edges, 1, register_count, nodes=nodes,
   181	                                     connections=connections, timeout_seconds=ra_timeout_seconds)
   182	    result["ra_time_seconds"] += perf_counter() - started
   183	    result["mappings_tested"] += 1
   184	    if (allocation.get("model") != "M_abstract"
   185	            or allocation.get("status") != STATUS_PROVEN_FEASIBLE
   186	            or allocation.get("proven_feasible") is not True):
   187	        return False
   188	    result.update(status=STATUS_PROVEN_FEASIBLE, horizon=horizon, mapping=mapping,
   189	                  folded_mapping=folded, register_allocation=allocation)
   190	    return True
   191	
   192	
   193	def _search_mappings(result, problem, nodes, edges, connections, register_count,
   194	                     solver_name, ra_timeout_seconds):
   195	    II = result["II"]
   289	    while max_II is None or II <= max_II:
   290	        fixed = solve_fixed_ii_with_ra(
   291	            nodes, edges, connections, II, register_count,
   292	            solver_name=solver_name, ra_timeout_seconds=ra_timeout_seconds,
   293	        )
   294	        result["examined_ii"].append(II)
   295	        result["per_ii_results"][II] = fixed
   296	        for key in ("mappings_tested", "mappings_blocked", "sat_time_seconds", "ra_time_seconds"):
   297	            result[key] += fixed[key]
   298	
   299	        if fixed["status"] == STATUS_PROVEN_INFEASIBLE:
   300	            II += 1
   301	            continue
   302	        for key in ("status", "mapping", "folded_mapping", "register_allocation", "failure_reason"):
   303	            result[key] = fixed[key]
   304	        if fixed["status"] == STATUS_PROVEN_FEASIBLE:
   305	            result["minimum_ii"] = II
   306	        break
   307	
   308	    result["total_time_seconds"] = perf_counter() - start
   309	    return result
   118	                "mii": adapter.get("mii"),
   119	                "horizon": adapter.get("horizon"),
   120	                "examined_ii": adapter.get("examined_ii"),
   121	                "proof_scope": adapter.get("proof_scope"),
   122	                "variables": adapter.get("placement_vars"),
   123	                "clauses": adapter.get("clauses"),
   124	                "SAT_calls": adapter.get("sat_calls") if adapter.get("sat_calls") is not None else adapter.get("mappings_tested"),
   125	                "unsat_calls": adapter.get("unsat_calls"),
   126	                "wall_s": result.get("execution_wall_seconds"),
   127	                "cpu_s": (cpu_usec / 1e6) if isinstance(cpu_usec, int) else None,
   128	                "peak_rss_KiB": peak_kib,
   129	                "cleanup_s": result.get("cleanup_seconds"),

exec
/bin/zsh -lc "python3 -I -S -B -c 'import json, sys
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock, patch
root = Path.cwd()
g3 = root / \"docs/overnight/g3\"
sys.path[:0] = [str(g3), str(root)]
import map_original_ra as adapter
import check_ra_witness as checker
solvers = ModuleType(\"pysat.solvers\")
solvers.Solver = Mock()
solvers.NoSuchSolverError = RuntimeError
pysolvers = ModuleType(\"pysolvers\")
pysolvers.error = RuntimeError
with patch.dict(sys.modules, {\"pysat\": ModuleType(\"pysat\"), \"pysat.solvers\": solvers, \"pysolvers\": pysolvers}):
    from src import cgra_min_ii_verified as stage, register_allocator_verified as ra
    problem = ([0, 1], [(0, 1, 0)], {0: {1}, 1: {0}})
    mapping = {0: (0, 0), 1: (1, 1)}
    folded = {0: (0, 0, 1), 1: (1, 0, 0)}
    alloc = ra.register_allocation(folded, problem[1], 1, 4, nodes=problem[0], connections=problem[2])
    assert alloc[\"model\"] == \"M_abstract\" and alloc[\"proven_feasible\"]
    assert any(type(key) is tuple for key in alloc[\"assignments\"])
    try:
        json.dumps(alloc)
    except TypeError as error:
        print(\"Raw M_abstract allocation:\", error)
    else:
        raise AssertionError(\"expected tuple key failure\")
    fixed = dict(status=ra.STATUS_PROVEN_FEASIBLE, horizon=2, mapping=mapping,
                 folded_mapping=folded, register_allocation=alloc, mappings_tested=1,
                 mappings_blocked=0, sat_time_seconds=0, ra_time_seconds=0, failure_reason=None)
    with patch.object(stage, \"solve_fixed_ii_with_ra\", return_value=fixed):
        witness, report = adapter.research_stage4_ra_mapping(root, problem, 50, 4, \"g3\")
    assert witness[\"ii\"] == 1 and report[\"mappings_tested\"] == 1 and \"sat_calls\" not in report
    assert witness[\"register_allocation_status\"] == ra.STATUS_PROVEN_FEASIBLE and \"register_allocation\" not in witness
    print(\"Round-trip:\", checker.check_ra_witness(problem, json.loads(json.dumps(witness)), 50, 4, \"research-stage4-ra\", root))

candidate = str(g3 / \"original_ra_candidate.json\")
common = [\"--candidate\", candidate, \"--row\", \"bit-count1\", \"--architecture\", \"unused\"]
for role in checker.ROLES:
    common += [\"--\" + role.replace(\"_\", \"-\"), \"unused\"]
check_args = [\"--mode\", \"research-stage4-ra\", \"--reference-root\", str(root), \"--witness\", candidate]
map_args = [\"--tool\", \"research-stage4-ra\", \"--mapper-root\", str(root), \"--trial-id\", \"test\"]
for module, options in ((checker, check_args), (adapter, map_args)):
    with patch.object(sys, \"argv\", [module.__file__, *common, \"--registers\", \"5\", *options]):
        try:
            module.main()
        except ValueError as error:
            assert str(error) == \"register_count 5 outside contract [4, 10]\"
            print(module.__name__, error)
        else:
            raise AssertionError(\"expected contract rejection\")
argv = [checker.__file__, *common, \"--registers\", \"4\", *check_args,
        \"--dependency-root\", \"/first\", \"--dependency-root\", \"/second\"]
with patch.object(sys, \"argv\", argv), patch.object(sys, \"path\", sys.path.copy()), patch.object(checker, \"load_ra_problem\"), patch.object(checker, \"check_ra_witness\", side_effect=lambda *args: {\"dependency_roots\": sys.path[-2:]}):
    checker.main()

mapper = Mock(II=2, schedule={0: [0], 1: [1]})
mapper.getKernel.return_value = {0: {0: 0}, 1: {1: 0}}
mapper.generateMapping.side_effect = RuntimeError(\"reached RegisterAllocator\")
with patch.dict(sys.modules, {\"main\": Mock(Mapper=Mock(return_value=mapper),
                    Parser=Mock(return_value=Mock()), generateInstructions=Mock())}), patch.object(adapter.Path, \"write_text\"), patch.object(sys, \"path\", sys.path.copy()):
    try:
        adapter.original_ra_mapping(Path(\"original\"), {r: Path(r) for r in checker.ROLES}, 4, \"bit-count1\", \"test\")
    except RuntimeError as error:
        print(\"Duplicate kernel node with omitted schedule node:\", error)
    else:
        raise AssertionError(\"expected probe to reach RA\")'" in /Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree
 succeeded in 47ms:
Raw M_abstract allocation: keys must be str, int, float, bool or None, not tuple
Round-trip: {'status': 'VALID_PRE_RA_WITNESS', 'ra_scope': 'M_abstract_full_ra_proven_feasible', 'ii': 1}
check_ra_witness register_count 5 outside contract [4, 10]
map_original_ra register_count 5 outside contract [4, 10]
{"dependency_roots": ["/first", "/second"]}
Duplicate kernel node with omitted schedule node: reached RegisterAllocator

codex
**Score 85/100** · **Verdict CHANGES_REQUIRED** · 0 HIGH or CRITICAL findings remain.

Reviewed `6b75314..1ad9211` on `agy/overnight-20261214`. No files were edited.

### Finding Disposition

| Prior finding | Disposition |
|---|---|
| HIGH · Research witness JSON | **Resolved.** An independent probe used the real `M_abstract` allocator. The raw allocation failed `json.dumps` on tuple keys, while the adapter witness serialized and passed `check_ra_witness`. |
| MEDIUM #1 · Register bounds | **Resolved.** The checker rejects `R4` at `R=4`, and both CLIs reject `--registers 5` against the candidate’s `{4, 10}`. |
| MEDIUM #2 · Dependency roots | **Resolved in code.** Under `python3 -I -S -B`, the checker accepted two `--dependency-root` flags and appended both before validation. SSH was blocked, so the actual `pysat` import on VM `cgra` remains unverified. |
| LOW #1 · Empty kernel and coverage | **Partially resolved.** An empty kernel returns `UNKNOWN`. A kernel containing node `0` twice against a schedule containing nodes `0` and `1` still passes the length check and reaches `RegisterAllocator`. Compare node coverage and reject duplicate kernel nodes before allocation. [map_original_ra.py](/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree/docs/overnight/g3/map_original_ra.py:34) |
| LOW #2 · Mapping metric | **Resolved in the adapter.** It emits `mappings_tested`. Ingestion still copies that value into `SAT_calls`, which can report a SAT call for the Research fast path that tests a mapping without invoking SAT. [ingest_trials.py](/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree/docs/overnight/results/ingest_trials.py:124) |

**Contract suite failed.** The Research test supplies an II=2 folded mapping for a graph whose mocked search succeeds at II=1. The checker correctly raises `ValueError: folded_mapping disagrees with absolute placements`. Align the fixture with the II the search reports. The other two tests were blocked by the sandbox’s read-only temporary directories. [test_original_ra_contract.py](/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree/docs/overnight/g3/test_original_ra_contract.py:94)
tokens used
45,099
**Score 85/100** · **Verdict CHANGES_REQUIRED** · 0 HIGH or CRITICAL findings remain.

Reviewed `6b75314..1ad9211` on `agy/overnight-20261214`. No files were edited.

### Finding Disposition

| Prior finding | Disposition |
|---|---|
| HIGH · Research witness JSON | **Resolved.** An independent probe used the real `M_abstract` allocator. The raw allocation failed `json.dumps` on tuple keys, while the adapter witness serialized and passed `check_ra_witness`. |
| MEDIUM #1 · Register bounds | **Resolved.** The checker rejects `R4` at `R=4`, and both CLIs reject `--registers 5` against the candidate’s `{4, 10}`. |
| MEDIUM #2 · Dependency roots | **Resolved in code.** Under `python3 -I -S -B`, the checker accepted two `--dependency-root` flags and appended both before validation. SSH was blocked, so the actual `pysat` import on VM `cgra` remains unverified. |
| LOW #1 · Empty kernel and coverage | **Partially resolved.** An empty kernel returns `UNKNOWN`. A kernel containing node `0` twice against a schedule containing nodes `0` and `1` still passes the length check and reaches `RegisterAllocator`. Compare node coverage and reject duplicate kernel nodes before allocation. [map_original_ra.py](/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree/docs/overnight/g3/map_original_ra.py:34) |
| LOW #2 · Mapping metric | **Resolved in the adapter.** It emits `mappings_tested`. Ingestion still copies that value into `SAT_calls`, which can report a SAT call for the Research fast path that tests a mapping without invoking SAT. [ingest_trials.py](/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree/docs/overnight/results/ingest_trials.py:124) |

**Contract suite failed.** The Research test supplies an II=2 folded mapping for a graph whose mocked search succeeds at II=1. The checker correctly raises `ValueError: folded_mapping disagrees with absolute placements`. Align the fixture with the II the search reports. The other two tests were blocked by the sandbox’s read-only temporary directories. [test_original_ra_contract.py](/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/agy-worktree/docs/overnight/g3/test_original_ra_contract.py:94)
