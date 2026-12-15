"""Independent controller lease for the existing cgra integration smoke only."""
from argparse import ArgumentParser
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import time

NAME = "cgra"
INSTANCE_ID = "3830561019432142323"
SCOPE = ["--project=project-91efc1a9-daf9-4db1-89e", "--zone=us-central1-b", "--quiet"]
MAX_INTEGRATION_LEASE = timedelta(minutes=30)


def now():
    return datetime.now(timezone.utc)


def ensure_identity(resource):
    if resource.get("id") != INSTANCE_ID or resource.get("name") != NAME:
        raise ValueError("instance identity mismatch")
    return resource


def atomic_record(path, **record):
    temp = path.with_suffix(".next")
    with temp.open("w") as stream:
        json.dump(dict(at=now().isoformat(), **record), stream)
        stream.write("\n")
        stream.flush()
        import os
        os.fsync(stream.fileno())
    temp.replace(path)


def log_event(record, state):
    with record.with_suffix(".events.jsonl").open("a") as stream:
        stream.write(json.dumps({"at": now().isoformat(), "state": state}) + "\n")


def inspect(gcloud):
    raw = subprocess.check_output(
        [gcloud, "compute", "instances", "describe", NAME, *SCOPE,
         "--format=json(id,name,status,lastStartTimestamp,lastStopTimestamp)"],
        text=True, timeout=25,
    )
    return ensure_identity(json.loads(raw))


def shutdown_step(describe, stop, prior_boot):
    item = describe()
    if item["status"] == "TERMINATED":
        return "TERMINATED"
    if item.get("lastStartTimestamp") == prior_boot:
        return "WAITING_FOR_NEW_BOOT"
    if item["status"] == "RUNNING":
        stop()
        return "STOP_REQUESTED"
    return "WAITING_FOR_TRANSITION"


def run(gcloud, record, deadline):
    record.parent.mkdir(exist_ok=True)
    initial = inspect(gcloud)
    if initial["status"] != "TERMINATED":
        raise RuntimeError("integration lease must begin with a terminated instance")
    prior_boot = initial.get("lastStartTimestamp")
    atomic_record(record, state="ARMED", deadline=deadline.isoformat(), prior_boot=prior_boot)
    remaining = (deadline - now()).total_seconds()
    monotonic_deadline = time.monotonic() + remaining
    while (remaining := min((deadline - now()).total_seconds(), monotonic_deadline - time.monotonic())) > 0:
        time.sleep(min(5, remaining))
    log_event(record, "CUTOFF_REACHED")

    def stop():
        log_event(record, "STOP_CALL_STARTED")
        subprocess.run([gcloud, "compute", "instances", "stop", NAME, *SCOPE, "--async"],
                       check=True, timeout=35)

    retry_until = deadline + timedelta(minutes=10)
    while now() < retry_until:
        try:
            log_event(record, "DESCRIBE_STARTED")
            state = shutdown_step(lambda: inspect(gcloud), stop, prior_boot)
            atomic_record(record, state=state, deadline=deadline.isoformat())
            log_event(record, state)
            if state == "TERMINATED":
                return
        except (ValueError, subprocess.SubprocessError, OSError) as error:
            atomic_record(record, state="RETRY", failure=type(error).__name__)
            if isinstance(error, ValueError):
                raise
        time.sleep(10)
    atomic_record(record, state="VM_NOT_CONFIRMED_STOPPED")
    raise RuntimeError("integration stop not independently confirmed")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--gcloud", required=True)
    parser.add_argument("--record", type=Path, required=True)
    parser.add_argument("--deadline", required=True)
    args = parser.parse_args()
    deadline = datetime.fromisoformat(args.deadline)
    if deadline.tzinfo is None or not timedelta(0) < deadline - now() <= MAX_INTEGRATION_LEASE:
        parser.error("lease requires a future absolute cutoff within 30 minutes")
    run(args.gcloud, args.record, deadline)


if __name__ == "__main__":
    main()
