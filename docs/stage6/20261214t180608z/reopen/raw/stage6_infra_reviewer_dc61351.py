import sys
sys.path.insert(0,"/tmp")
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib, json
from pathlib import Path
import tempfile
import supervisor as s

DIGEST="b"*64
RELEASE={"approval_scope":s.STAGE6_SCOPE,"trials":[{"trial_id":"row"}]}
@contextmanager
def setup():
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory)
        queue=root/"queue"
        run=queue/"row"
        run.mkdir(parents=True)
        checkpoint=queue/"checkpoint.json"
        state=s.initial_state(checkpoint,RELEASE,DIGEST,root,
                 datetime.now(timezone.utc)+timedelta(hours=1))
        item=state["trials"]["row"]
        item["status"]="RUNNING"
        s.atomic_json(checkpoint,state)
        result={"trial_id":"row","release_sha256":DIGEST,"status":"PROVEN_OPTIMAL","comparison_eligible":True}
        for key,name in s.DURABLE_ARTIFACTS.items():
            (run/name).write_bytes(name.encode())
            result[key]=hashlib.sha256(name.encode()).hexdigest()
        terminal=run/"result.json"
        yield root,queue,run,checkpoint,state,item,result,terminal

def fails(fn,match):
    try: fn()
    except ValueError as e:
        assert match in str(e),str(e)
    else: raise AssertionError("accepted")

for key,name in s.DURABLE_ARTIFACTS.items():
    with setup() as (rt,q,run,ck,st,it,res,term):
        del res[key]
        s.atomic_json(term,res)
        fails(lambda:s.recover(st,ck,q,rt),"artifact is unsigned")
with setup() as (rt,q,run,ck,st,it,res,term):
    s.persist_terminal(term,ck,st,it,res)
    del it["result_sha256"]
    fails(lambda:s.recover(st,ck,q,rt),"checkpoint disagrees")
with setup() as (rt,q,run,ck,st,it,res,term):
    it["status"]="NOT_RUN"
    s.atomic_json(term,res)
    fails(lambda:s.recover(st,ck,q,rt),"unexpected attempt directory")
with setup() as (rt,q,run,ck,st,it,res,term):
    s.persist_terminal(term,ck,st,it,res)
    for key,name in s.DURABLE_ARTIFACTS.items():
        p=run/name
        data=p.read_bytes()
        p.write_bytes(b"wrong")
        fails(lambda:s.recover(st,ck,q,rt),"artifact SHA-256 mismatch")
        p.write_bytes(data)
print("PASS unsigned seven artifact types, absent modern result digest, stale NOT_RUN with attempt, and all signed evidence mutations")

with setup() as (rt,q,run,ck,st,it,res,term):
    for key,name in s.DURABLE_ARTIFACTS.items():
        del res[key]
        (run/name).unlink()
    s.atomic_json(term,res)
    fails(lambda:s.recover(st,ck,q,rt),"missing required evidence")
    print("PASS: rejects all-absent comparable proof before adoption")

for discard in (("checkpoint_version",),("approval_scope",),("checkpoint_version","approval_scope")):
    with setup() as (rt,q,run,ck,st,it,res,term):
        s.persist_terminal(term,ck,st,it,res)
        reloaded=s.initial_state(ck,RELEASE,DIGEST,rt,s.timestamp(st["hard_deadline"]))
        s.recover(reloaded,ck,q,rt)
        del it["result_sha256"]
        for key in discard: del st[key]
        s.atomic_json(ck,st)
        term.write_bytes(term.read_bytes()+b" ")
        fails(lambda:s.initial_state(ck,RELEASE,DIGEST,rt,s.timestamp(st["hard_deadline"])), "checkpoint schema")
print("PASS: legitimate resume accepted; missing checkpoint version/scope/both rejected against canonical Stage6 release")
