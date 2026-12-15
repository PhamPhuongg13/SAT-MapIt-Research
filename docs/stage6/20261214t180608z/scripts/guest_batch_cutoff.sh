#!/usr/bin/env bash
# Invoked by an absolute, one-shot transient systemd timer on cgra.
set -euo pipefail
[[ $# = 4 && $(id -u) = 0 ]] || exit 2
mode=$1
uid=$2
workspace=$3
unit=$4
[[ $mode == dry-run || $mode == shutdown ]] || exit 2
[[ $uid =~ ^[1-9][0-9]*$ && $unit =~ ^stage6-production-[a-z0-9-]+\.service$ ]] || exit 2
identity=$(curl --fail --silent --show-error --max-time 5 -H 'Metadata-Flavor: Google' http://metadata.google.internal/computeMetadata/v1/instance/id)
[[ $identity == 3830561019432142323 && $(hostname -s) == cgra ]] || exit 2
account=$(getent passwd "$uid")
IFS=: read -r username _ _ _ _ account_home _ <<< "$account"
[[ $workspace == "$account_home/CGRA-Research" && $(realpath -- "$workspace") == "$workspace" ]] || exit 2

printf 'stage6 %s for %s at %s\n' "$mode" "$unit" "$(date -u +%FT%TZ)"
[[ $mode == shutdown ]] || exit 0
userctl() {
    runuser -u "$username" -- env "XDG_RUNTIME_DIR=/run/user/$uid" \
        "DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$uid/bus" systemctl --user "$@"
}
if userctl is-active --quiet "$unit"; then
    timeout --kill-after=5s 75s runuser -u "$username" -- env \
        "XDG_RUNTIME_DIR=/run/user/$uid" "DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$uid/bus" \
        systemctl --user stop "$unit"
fi
active=$(userctl show "$unit" -p ActiveState --value)
[[ $active == inactive || $active == failed ]] || exit 3
# A held lease could belong to a different campaign. Do not power off in that case.
lock="$workspace/logs/.review-run.lock"
[[ -f $lock && ! -L $lock ]] || exit 3
exec 9<"$lock"
flock -n 9
sync
exec systemctl poweroff
