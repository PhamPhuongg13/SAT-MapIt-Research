#!/usr/bin/env bash
# Run within a fresh transient systemd user service with Delegate=yes.
set -euo pipefail
[[ $(uname -s) == Linux && $(hostname -s) == cgra ]] || {
  echo 'Delegated Stage 6 service requires Linux VM cgra.' >&2
  exit 2
}
[[ $# -gt 0 ]] || { echo 'A runner or Linux test command is required.' >&2; exit 2; }
IFS= read -r membership < /proc/self/cgroup
[[ "$membership" == 0::/*/stage6-*.service ]] || {
  echo 'Invoke through a newly delegated stage6-*.service.' >&2
  exit 2
}
root="/sys/fs/cgroup/${membership#0::/}"
[[ "$root" != *'/../'* && "$(realpath -- "$root")" == "$root" ]]
[[ -w "$root/cgroup.subtree_control" && -w "$root/cgroup.procs" ]]
read -ra controllers < "$root/cgroup.controllers"
[[ " ${controllers[*]} " == *" memory "* && " ${controllers[*]} " == *" pids "* ]] || {
  echo 'Memory or pids controller unavailable in delegated service.' >&2
  exit 2
}
mapfile -t occupants < "$root/cgroup.procs"
[[ "${#occupants[@]}" == 1 && "${occupants[0]}" == "$$" ]] || {
  echo 'Delegated service is shared or has another task.' >&2
  exit 2
}
mkdir -- "$root/control" "$root/trials"
printf '%s\n' "$$" > "$root/control/cgroup.procs"
printf '%s\n' '+memory +pids' > "$root/cgroup.subtree_control"
printf '%s\n' '+memory +pids' > "$root/trials/cgroup.subtree_control"
export STAGE6_CGROUP_ROOT="$root/trials"
exec "$@" --cgroup-root "$STAGE6_CGROUP_ROOT"
