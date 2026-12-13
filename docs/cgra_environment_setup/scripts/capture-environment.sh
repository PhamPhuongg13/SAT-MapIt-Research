#!/usr/bin/env bash
set -euo pipefail
bundle=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd -- "${CGRA_WORKSPACE:-$HOME/CGRA-Research}"
date -Is
hostname
cat /etc/os-release
uname -srmo
lscpu
free -h
df -h .
for tool in git gcc g++ make cmake ninja clang opt llvm-config; do
  if command -v "$tool"; then
    "$tool" --version | sed -n '1p'
  else
    printf '%s unavailable in PATH\n' "$tool"
  fi
done
for repo in references/SAT-MapIt references/SAT-MapIt-Lite SAT-MapIt-Research \
            references/SAT-MapIt-legacy references/SAT-MapIt-date-candidate references/CCF; do
  printf '\n[%s]\n' "$repo"
  git -C "$repo" rev-parse HEAD
  git -C "$repo" remote get-url origin
  git -C "$repo" status --short
done
git -C references/CCF show-ref --tags
git -C references/SAT-MapIt submodule status
for venv in references/SAT-MapIt/cgra-compiler references/SAT-MapIt-Lite/.venv environment/research; do
  printf '\n[%s]\n' "$venv"
  "$venv/bin/python" --version
  "$venv/bin/python" -m pip --version
  "$venv/bin/python" -m pip freeze --all
  "$venv/bin/python" -m pip check
done
dpkg-query -W libc6 libgcc-s1 libstdc++6 g++ gcc make cmake ninja-build python3 python3-venv
for binary in environment/ramp*/RAMP; do
  if [[ -x "$binary" ]]; then
    sha256sum "$binary"
    ldd "$binary"
  fi
done
(cd -- "$bundle" && find benchmarks scripts -type f -print0 | sort -z | xargs -0 sha256sum)
