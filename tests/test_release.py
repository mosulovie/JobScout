# SPDX-License-Identifier: MIT
"""Black-box acceptance against the installed executables."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


def program(name):
    return Path(sys.executable).parent/("jobscout-"+name+(".exe" if os.name=="nt" else ""))


class Acceptance(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir=Path(tmp.name)
        self.notes=self.dir/"my 职位"
        self.req=self.dir/"r.json"

    def invoke(self,*args,ok=True):
        cmd=[program("agent"),*args]
        p=subprocess.run(cmd,cwd=self.dir,capture_output=True,timeout=25)
        self.assertEqual(p.returncode,0 if ok else 2,(p.stdout,p.stderr))
        doc=json.loads(p.stdout)
        self.assertFalse(doc["sent"])
        return doc

    def save(self,data):
        self.req.write_text(json.dumps(data),encoding="utf8")
        return self.req

    def test_readme(self):
        self.invoke("init",self.notes)
        text=(Path(__file__).resolve().parents[1]/"README.md").read_text(encoding="utf8")
        for f,body in zip(["jobs.csv","preferences.json","profile.json"],re.findall(r"~~~(?:csv|json)\n(.*?)~~~",text,re.S),strict=True):
            (self.notes/f).write_text(body,encoding="utf-8-sig")
        args=["shortlist",self.notes,"--confirm-data-rights"]
        self.assertEqual([x["status"] for x in self.invoke(*args)["results"]],["matched","pending","rejected"])
        self.assertEqual(self.invoke(*args,"--draft","qa7")["draft"]["facts"],["Python"])
        self.assertIsNone(self.invoke(*args,"--draft","qa8")["draft"])

    def test_access(self):
        self.invoke("init",self.notes)
        self.invoke("init",self.notes,ok=False)
        self.invoke("shortlist",self.notes,ok=False)
        self.invoke("shortlist",self.notes,"--confirm",ok=False)
        self.invoke("browser-open",ok=False)
        self.invoke("send",ok=False)

    def test_pay(self):
        jobs=[{"id":str(i),"salary_raw":v} for i,v in enumerate(["","面议","??","7K","4000-6000元/月","160元/天"])]
        data=dict(schema_version="1",jobs=jobs,hard=[dict(field="salary",min=5000,period="month",currency="CNY")])
        rows=self.invoke("filter",self.save(data))["results"]
        self.assertTrue(all(x["status"]=="pending" for x in rows))
        self.assertEqual([x["salary_state"] for x in rows[:3]],["missing","negotiable","collection_or_parse_error"])

    def test_labels(self):
        rules=[dict(field="employment",values=["实习","校招","初级全职"]),dict(field="exclude_keywords",values=["收费"])]
        data=dict(schema_version="1",hard=rules,jobs=[dict(id=t,title=t,description="双休") for t in ["实习","应届","初级全职"]])
        self.assertEqual([r["status"] for r in self.invoke("filter",self.save(data))["results"]],["matched"]*3)
        data["jobs"].append(data["jobs"][0])
        self.invoke("filter",self.save(data),ok=False)

    def test_inbound(self):
        req=dict(job=dict(id="x",recipient_id="a"),incoming=dict(id="1",job_id="x",recipient_id="a",text="请提供一份简历"))
        self.assertEqual(self.invoke("draft",self.save(req))["reason"],"resume_requested")
        req["incoming"]["recipient_id"]="b"
        self.invoke("draft",self.save(req),ok=False)

    def test_history(self):
        def step(cmd,ok=True,**params):
            return self.invoke("ledger","one",self.save(dict(action=cmd,**params)),"--state-dir",self.dir,ok=ok)
        scope=dict(account="user",job_id="x",recipient_id="a",incoming_id="in")
        data=dict(**scope,baseline=["in"],started_ms=30,text="请发简历",attachment="cv.pdf",confirm_user_approved=True)
        self.assertFalse(step("hold",**data)["retry_allowed"])
        step("pause")
        self.assertTrue(step("status")["paused"])
        step("resume",False)
        step("resume",confirm_user_approved=True)
        step("hold",False,**data)
        last=dict(**scope,id="p",side="system",source="platform_named_attachment",name="cv.pdf",time_ms=35,receipt="已读")
        for patch,status in [({"account":"wrong"},"unknown"),({"time_ms":29},"unknown"),({},"evidence_matched"),({},"already_locked")]:
            result=step("receipt",**scope,rows=[{"id":"in"},last|patch],observed_ms=45)
            self.assertEqual(result["status"],status)
            self.assertFalse(result["real_delivery_verified"])

    def test_stdio(self):
        messages=[("initialize",{"protocolVersion":"2025-06-18"}),("notifications/initialized",{}),("tools/list",{})]
        for name,payload in [("info",{}),("filter",dict(jobs=[dict(id="x")],hard=[],preferred=[])),
                             ("draft",dict(job=dict(id="x",recipient_id="a",title="Ops",description="SQL"),skills=["SQL"])),
                             ("info",dict(path="unexpected")),("send",{})]:
            messages.append(("tools/call",dict(name="jobscout_"+name,arguments=payload)))
        batch=[]
        for i,(verb,body) in enumerate(messages):
            msg=dict(jsonrpc="2.0",method=verb,params=body)
            if i!=1:
                msg["id"]=i
            batch.append(json.dumps(msg))
        raw=subprocess.check_output([program("mcp")],input=("\n".join(batch)+"\n").encode(),timeout=20,cwd=self.dir)
        replies=[json.loads(line)["result"] for line in raw.splitlines()]
        self.assertEqual(len(replies[1]["tools"]),3)
        self.assertEqual([r["isError"] for r in replies[2:]],[False,False,False,True,True])
        self.assertFalse(json.loads(replies[4]["content"][0]["text"])["sent"])
    def test_identity(self):
        job=dict(id="j",recipient_id="r")
        incoming=dict(id="m",job_id="j",recipient_id="r",text="请发简历")
        def call(j=job,m=incoming,ok=False):
            return self.invoke("draft",self.save(dict(job=j,incoming=m)),ok=ok)
        self.assertEqual(call(ok=True)["reason"],"resume_requested")
        self.assertEqual(call(m=incoming|dict(text="有空吗"),ok=True)["reason"],"manual_reply")
        for key,other in [("id","job_id"),("recipient_id","recipient_id")]:
            call(m=incoming|{other:"different"})
            for value in (""," r",None,1,False):
                call(job|{key:value},incoming|{other:value})
        call(m=incoming|dict(id=" "))

    def test_isolated_accounts(self):
        args=dict(action="hold",job_id="j",recipient_id="r",incoming_id="m",baseline=["m"],
                  text="请发简历",started_ms=1,attachment="demo.pdf",confirm_user_approved=True)
        def event(folder,body,ok=True):
            return self.invoke("ledger","same",self.save(body),"--state-dir",self.dir/folder,ok=ok)
        for name in ("A","B","C"):
            self.assertEqual(event(name,dict(action="status"))["locked"],0)
            event(name,args|dict(account=name,baseline=[" bad","m"]),False)
            event(name,args|dict(account=name))
            event(name,args|dict(account="other"),False)
        event("A",dict(action="pause"))
        for name in ("A","B","C"):
            result=event(name,dict(action="status"))
            self.assertEqual(result["paused"],name=="A")
            self.assertEqual(result["locked"],1)

    def test_mcp_identity(self):
        job=dict(id="j",recipient_id="r",title="实习",description="Python")
        batch=[dict(jsonrpc="2.0",id=1,method="initialize",params={}),
               dict(jsonrpc="2.0",method="notifications/initialized")]
        for n,extra in enumerate([{"recipient_id":""},{"id":" j"},{"incoming":{}},{"recipient_id":None},{}]):
            batch.append(dict(jsonrpc="2.0",id=n+2,method="tools/call",
                         params=dict(name="jobscout_draft",arguments=dict(job=job|extra,skills=["Python"]))))
        out=subprocess.check_output([program("mcp")],input=b"".join(json.dumps(m).encode()+b"\n" for m in batch),timeout=20,cwd=self.dir)
        responses=[json.loads(line)["result"] for line in out.splitlines()][1:]
        self.assertEqual([r["isError"] for r in responses],[True]*4+[False])
        self.assertFalse(json.loads(responses[-1]["content"][0]["text"])["sent"])
