# SPDX-License-Identifier: MIT
"""Immutable review events, with a separate database per local session."""
from contextlib import closing
import json
import re
import sqlite3
from .matching import require,string

IDENTITY=("account","recipient_id","job_id","incoming_id")


def requested(body):
    return bool(re.fullmatch(r"(?:您好[，, ]*)?(?:请|麻烦|可以|能否|方便)?(?:您|你)?(?:发|发送|提供)(?:一份|下|一下|个)?(?:您的|附件)?简历(?:给我|看看)?(?:吗)?[？?。]?",string(body)))


def ledger(root,session,event):
    require(re.fullmatch("[a-zA-Z0-9_-]{1,48}",session),"invalid session")
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    path=root/(session+".rc4.sqlite")
    require(not path.is_symlink(),"refuse linked state")
    with closing(sqlite3.connect(path)) as db,db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS journal (category TEXT, topic TEXT, data TEXT, UNIQUE(category,topic))")
        def entries(kind):
            return dict(db.execute("SELECT topic,data FROM journal WHERE category=?",(kind,)))
        def append(kind,key,data):
            db.execute("INSERT INTO journal VALUES(?,?,?)",(kind,key,data))
        cmd=event["action"]
        switches=entries("switch")
        paused=False if not switches else switches[str(len(switches))]=="pause"
        holds=entries("hold")
        proofs=entries("proof")
        if cmd in ("pause","resume","status"):
            if cmd!="status":
                require(cmd=="pause" or event.get("confirm_user_approved") is True,"explicit resume required")
                append("switch",str(len(switches)+1),cmd)
                paused=cmd=="pause"
            return dict(status="ok",paused=paused,locked=len(holds),matched=len(proofs),real_send=False)
        require(not paused and cmd in ("hold","receipt"),"paused or unsupported action")
        ids=[string(event[k]) for k in IDENTITY]
        require(all(event[k]==v for k,v in zip(IDENTITY,ids)),"noncanonical identifier")
        topic=json.dumps(ids[:3])
        require(all(json.loads(k)[0]==ids[0] for k in holds),"different account")
        state="unknown"
        if cmd=="hold":
            require(topic not in holds,"review already locked")
            require(event.get("confirm_user_approved") is True and requested(event["text"]),"explicit review and clear request required")
            before=event["baseline"]
            start=event["started_ms"]
            require(type(start)==int and start>0 and isinstance(before,list) and before and before[-1]==ids[-1]
                    and all(string(item)==item for item in before) and len(set(before))==len(before),"invalid time or message sequence")
            append("hold",topic,json.dumps([before,start,string(event["attachment"])]))
        else:
            require(topic in holds,"no matching review")
            before,start,name=json.loads(holds[topic])
            require(ids[-1]==before[-1],"different request")
            if topic in proofs:
                state="already_locked"
            else:
                stream=event["rows"]
                require(isinstance(stream,list) and stream,"rows required")
                tail=stream[-1]
                when,seen=tail.get("time_ms"),event["observed_ms"]
                rid=string(tail["id"])
                matches=[
                    [m["id"] for m in stream[:-1]]==before,
                    all(m.get(k,v)==v for m in stream for k,v in zip(IDENTITY[:3],ids)),
                    all(tail.get(k)==v for k,v in zip(IDENTITY,ids)),
                    rid==tail["id"] and rid not in before and rid not in proofs.values(),
                    tail.get("side")=="system",
                    tail.get("source")=="platform_named_attachment",
                    tail.get("name")==name,
                    tail.get("receipt") in ("送达","已读","已送达"),
                    type(when) is int and type(seen) is int and start<=when<=seen and when-start<=120000]
                if all(matches):
                    append("proof",topic,rid)
                    state="evidence_matched"
        return dict(status=state,retry_allowed=False,real_delivery_verified=False)

