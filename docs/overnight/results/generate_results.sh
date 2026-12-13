#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 3 ]]; then
  printf 'Usage: %s STAGE5A_REPO OUTPUT_DIRECTORY AS_OF_UTC\n' "$0" >&2
  exit 2
fi
bundle=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source_repo=$1
output=$2
as_of=$3
runtime=${CGRA_WORKBOOK_RUNTIME:-"$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies"}
skill=${CGRA_SPREADSHEET_SKILL:-"$HOME/.codex/plugins/cache/openai-primary-runtime/spreadsheets/26.1210.11222/skills/spreadsheets"}
python="$runtime/python/bin/python3"
node="$runtime/node/bin/node"
scratch=$(mktemp -d "${TMPDIR:-/tmp}/cgra-workbook.XXXXXXXX")
ln -s "$runtime/node/node_modules" "$scratch/node_modules"
cp "$bundle/build_workbook.mjs" "$scratch/"
"$python" "$bundle/prepare_results.py" "$source_repo" "$output" "$scratch/model.json" --as-of "$as_of"
"$node" "$scratch/build_workbook.mjs" "$scratch/model.json" "$scratch/workbook.xlsx" "${CGRA_WORKBOOK_PREVIEWS:-}"
roles=(--print-output 00_Dashboard --print-output 05_Comparison_II --print-output 06_Comparison_Runtime)
while IFS= read -r sheet; do
  roles+=(--print-support "$sheet")
done < <("$python" -c 'import json, sys; print("\n".join(t["name"] for t in json.load(open(sys.argv[1])) if t["name"] not in {"00_Dashboard", "05_Comparison_II", "06_Comparison_Runtime"}))' "$scratch/model.json")
"$python" "$skill/container_tools/set_default_font.py" "$scratch/workbook.xlsx" --middle "${roles[@]}"
workbook="$output/SAT_MapIt_Benchmark_Results.xlsx"
"$python" "$bundle/finalize_workbook.py" "$scratch/model.json" "$scratch/workbook.xlsx" "$workbook"
"$python" "$skill/container_tools/check_formulas.py" "$workbook"
"$python" "$skill/container_tools/check_worksheet_order.py" "$workbook"
(
  cd -- "$output"
  shasum -a 256 SAT_MapIt_Benchmark_Results.xlsx benchmark_provenance.csv blocked_rows.csv \
    comparison_ii.csv comparison_runtime.csv published_date_2023.csv raw_trials.csv raw_trials.jsonl witness_validation.csv > SHA256SUMS
)
