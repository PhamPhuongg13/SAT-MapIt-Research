#!/usr/bin/env bash
set -euo pipefail
bundle=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
root=$(cd -- "${CGRA_WORKSPACE:-$HOME/CGRA-Research}" && pwd)
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
tool=${1:-}
original="$root/references/SAT-MapIt"
legacy="$root/references/SAT-MapIt-date-candidate"
lite="$root/references/SAT-MapIt-Lite"
research="$root/SAT-MapIt-Research"
case "$tool" in
  lite)
    cwd="$lite/Mapper"
    cmd=("$lite/.venv/bin/python" main.py)
    ;;
  original)
    cmd=("$original/cgra-compiler/bin/python" "$original/mapper/main.py"
         -path "$bundle/benchmarks/smoke_original_native/" -x 4 -y 4 -r 10 -no_assembly 1)
    ;;
  original-legacy)
    cmd=("$original/cgra-compiler/bin/python" "$bundle/scripts/run-original-legacy.py" "$legacy")
    ;;
  research|research-demo)
    export SAT_MAPIT_OFFICIAL_DIR="$original" SAT_MAPIT_LITE_DIR="$lite"
    cwd="$research"
    cmd=("$root/environment/research/bin/python" -m pytest -q -p no:cacheprovider)
    if [[ "$tool" == research-demo ]]; then
      cmd=("$root/environment/research/bin/python" -m src.cgra_min_ii_verified)
    fi
    ;;
  ramp|ramp-v1)
    ;;
  *)
    echo "Usage: $0 {lite|original|original-legacy|research|research-demo|ramp|ramp-v1}" >&2
    exit 2
    ;;
esac

mkdir -p "$root/logs"
run=$(mktemp -d "$root/logs/$tool.XXXXXXXX")
if [[ "$tool" == ramp ]]; then
  cp "$bundle"/benchmarks/smoke_ramp/loop27_{node,edge}.txt "$run/"
  cmd=("$root/environment/ramp/RAMP" -NODE loop27_node.txt -EDGE loop27_edge.txt
       -X 4 -Y 4 -R 4 -MSA 10 -MAPII 10 -MAX_MAP 50 -MAX_II 50 -LAMBDA 0.05)
elif [[ "$tool" == ramp-v1 ]]; then
  cp "$bundle"/benchmarks/smoke_ramp_v1/loop32_{node,edge}.txt "$run/"
  cmd=("$root/environment/ramp-v1/RAMP" -NODE loop32_node.txt -EDGE loop32_edge.txt
       -X 4 -Y 4 -R 4)
fi

cd -- "${cwd:-$run}"
{
  date -Is
  printf 'cwd=%q\ncommand=' "$PWD"
  printf '%q ' "${cmd[@]}"
  printf '\n'
  rc=0
  /usr/bin/time -p timeout --kill-after=5s 180s "${cmd[@]}" || rc=$?
  printf 'exit=%s\n' "$rc"
  exit "$rc"
} 2>&1 | tee "$run/execution.log"

case "$tool" in
  lite|original) grep -qx 'SAT' "$run/execution.log" ;;
  original-legacy) grep -qx 'Mapped II: 2' "$run/execution.log" ;;
  research) grep -Eq '^256 passed in ' "$run/execution.log" ;;
  research-demo) grep -q '^PROVEN_FEASIBLE 4 ' "$run/execution.log" ;;
  ramp|ramp-v1) test -s "$run/kernel.sch" && grep -q 'Current II=' "$run/debugfile" ;;
esac
