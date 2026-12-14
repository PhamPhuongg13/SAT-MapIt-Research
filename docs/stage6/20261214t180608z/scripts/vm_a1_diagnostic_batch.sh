#!/usr/bin/env bash
# Capped integration diagnostic. Do not use its timings as production evidence.
set -euo pipefail
if [[ $# != 4 || "$(hostname)" != cgra ]]; then
    echo 'usage on cgra: batch.sh ORIGINAL PYTHON NEW_OUTPUT_DIR CUTOFF_EPOCH' >&2
    exit 2
fi
identity=$(curl -fsS -H 'Metadata-Flavor: Google' http://metadata.google.internal/computeMetadata/v1/instance/id)
test "$identity" = 3830561019432142323
original=$1
py=$2
output=$3
cutoff=$4
repo=$(git rev-parse --show-toplevel)
script="$repo/docs/stage6/20261214t180608z/scripts/a1_factorial_diagnostic.py"
cd "$repo"
mkdir "$output"
logdir="$HOME/CGRA-Research/logs"
mkdir -p "$logdir"
exec 9>"$logdir/.review-run.lock"
flock -n 9
test ! -e "$logdir/.active_dispatch.json"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
git rev-parse HEAD > "$output/candidate.sha"
"$py" -m pip freeze > "$output/environment.txt"
uname -rs >> "$output/environment.txt"
date -Is >> "$output/environment.txt"
run() {
    local graph=$1 mode=$2 cap=$3 ii=$4
    local attempt="$output/$graph-$mode" observed eta exit_code
    eta=$(( $(date +%s) + cap + 15 ))
    (( eta < cutoff )) || return 0
    mkdir "$attempt"
    date -Is > "$attempt/start"
    set +e
    systemd-run --user --unit="stage6-a1-$graph-$mode" --wait --pipe --collect         --working-directory="$repo" -p "MemoryMax=8589934592" -p MemorySwapMax=0         -p TasksMax=64 -p "RuntimeMaxSec=${cap}s" -p TimeoutStopSec=3s         -p KillMode=control-group --setenv="PYTHONPATH=$repo"         --setenv=OMP_NUM_THREADS=1 --setenv=OPENBLAS_NUM_THREADS=1 --setenv=MKL_NUM_THREADS=1         /bin/bash -c '
            set -eu
            cg="/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)"
            printf "memory.max=%s memory.swap.max=%s pids.max=%s\n" "$(cat "$cg/memory.max")" "$(cat "$cg/memory.swap.max")" "$(cat "$cg/pids.max")"
            test "$(cat "$cg/memory.max")" = 8589934592
            test "$(cat "$cg/memory.swap.max")" = 0
            test "$(cat "$cg/pids.max")" = 64
            exec taskset -c 0 "$@"
        ' stage6 "$py" "$script" "$original" "$graph" "$mode" --registers 4 --max-ii "$ii"         --output "$attempt/result.json" > "$attempt/run.log" 2>&1
    exit_code=$?
    set -e
    observed=PROCESS_ERROR
    if (( exit_code == 0 )) && [[ -s "$attempt/result.json" ]]; then
        observed=RESULT
    elif grep -q 'result: timeout' "$attempt/run.log"; then
        observed=TIMEOUT
    elif grep -q 'result: oom-kill' "$attempt/run.log"; then
        observed=OOM
    fi
    printf 'state=%s\nexit=%s\ncap_s=%s\nfinished=%s\n' "$observed" "$exit_code" "$cap" "$(date -Is)" > "$attempt/terminal.next"
    mv "$attempt/terminal.next" "$attempt/terminal"
    (cd "$attempt" && sha256sum start run.log terminal result.json 2>/dev/null || true) > "$attempt/SHA256SUMS"
    printf '%s %s %s\n' "$graph" "$mode" "$observed"
}
run bit-count1 v1 35 4
run bit-count1 c03 35 4
run bit-count1 d12 35 4
run bit-count1 combined 35 4
run reverse-bits1 combined 35 4
run reverse-bits1 d12 35 4
run reverse-bits1 c03 35 4
run reverse-bits1 v1 35 4
run stringsearch1 v1 45 4
run stringsearch1 combined 45 4
run sha11 combined 45 9
run sha11 v1 45 9
sync
