#!/usr/bin/env bash
set -euo pipefail

instance="cgra"
project="project-91efc1a9-daf9-4db1-89e"
zone="us-central1-b"

gcloud compute instances stop "$instance" --project="$project" --zone="$zone" --quiet
status="$(gcloud compute instances describe "$instance" --project="$project" --zone="$zone" --format='value(status)')"
if [[ "$status" != "TERMINATED" ]]; then
  printf 'Expected %s to be TERMINATED; got %s\n' "$instance" "$status" >&2
  exit 1
fi
printf '%s status verified: %s\n' "$instance" "$status"
