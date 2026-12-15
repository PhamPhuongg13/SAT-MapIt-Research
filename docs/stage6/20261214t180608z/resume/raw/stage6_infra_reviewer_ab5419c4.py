import hashlib
import json
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
import supervisor as s

with tempfile.TemporaryDirectory() as p:
    d=Path(p)
    q=d/"q-review"
    q.mkdir()
    raw=q/"row"
    raw.mkdir()
    stdout=raw/"stdout.log"
    stdout.write_bytes(b"raw precursor")
    checkpoint=q/"checkpoint.json"
    release={"trials":[{"trial_id":"row"},{"trial_id":"second"}]}
    deadline=datetime.now(timezone.utc)+timedelta(hours=1)
    state=s.initial_state(checkpoint,release,"a"*64,d,deadline)
    state["trials"]["row"]["status"]="RUNNING"
    s.atomic_json(checkpoint,state)
    def selective_write(path,value):
        if path==checkpoint:
            raise OSError("simulated dispatcher loss after result fsync, before checkpoint fsync")
        return atomic(path,value)
    atomic=s.atomic_json
    try:
        with patch.object(s,"atomic_json",selective_write):
            s.recover(state,checkpoint,q,d)
    except OSError:
        pass
    else:
        raise AssertionError("fixture expected recovery interruption")
    assert json.loads(checkpoint.read_bytes())["trials"]["row"]["status"]=="RUNNING"
    durable=raw/"result.json"
    frozen=durable.read_bytes()
    expected_hash=hashlib.sha256(stdout.read_bytes()).hexdigest()
    assert json.loads(frozen)["stdout_sha256"]==expected_hash
    restored=s.initial_state(checkpoint,release,"a"*64,d,deadline)
    s.recover(restored,checkpoint,q,d)
    assert durable.read_bytes()==frozen and s.queue_action(restored["trials"]["row"]["status"])=="SKIP"
    print("PASS recovery interrupted between durable result and checkpoint; result preserved, no automatic retry")

    tampered_state=s.initial_state(d/"new-nonexistent",release,"a"*64,d,deadline)
    tampered_state["trials"]["row"]["status"]="RUNNING"
    stdout.write_bytes(b"modified after terminal commit")
    s.atomic_json(checkpoint,tampered_state)
    restored=s.initial_state(checkpoint,release,"a"*64,d,deadline)
    s.recover(restored,checkpoint,q,d)
    assert restored["trials"]["row"]["status"]=="INTERRUPTED"
    assert restored["trials"]["row"]["stdout_sha256"]!=hashlib.sha256(stdout.read_bytes()).hexdigest()
    print("FINDING durable recovery accepts stdout mismatch for terminal record; checker does not validate hashes")

    t=13
    threshold=deadline-timedelta(seconds=1800+t+s.DISPATCH_SECONDS)
    assert s.latest_launch(threshold,deadline,t,1800)
    assert not s.latest_launch(threshold+timedelta(microseconds=1),deadline,t,1800)
    print("PASS reserve equality and one microsecond after cutoff")
