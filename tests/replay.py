# SPDX-License-Identifier: MIT
"""Generate synthetic examples and check installed CLI and MCP. Never use existing data."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys

BIN = Path(sys.executable).parent
EXT = ".exe" if os.name == "nt" else ""
CASES = [
    ("A","成都","本科","在读","软件测试实习","实习","Python","接口测试","CNY","month",4500,5500,"双休"),
    ("B","青岛","大专","应届","物流调度校招","校招","Excel","运输排班","CNY","day",200,230,"单休"),
    ("C","苏州","硕士","3年","工业设计师","全职","Rhino","产品建模","USD","hour",30,38,"双休"),
]
counts = [0, 0]

def check(ok, detail):
    if not ok:
        raise RuntimeError(str(detail))

def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8")
    return path

def cli(*args, error=""):
    p = subprocess.run([BIN/("jobscout-agent"+EXT), *args], capture_output=True, timeout=30)
    check(p.returncode == (2 if error else 0), (args, p.stdout, p.stderr))
    data = json.loads(p.stdout)
    check(data["sent"] is False, data)
    if error:
        check(error in data["detail"], data)
    else:
        check(data["network"] is False, data)
    counts[0] += 1
    return data

def mcp(jobs, rules, skills, text):
    msgs = [("initialize", {"protocolVersion":"2025-06-18"}), ("notifications/initialized", {}), ("tools/list", {})]
    draft = dict(job={k:jobs[0][k] for k in ("id","recipient_id","title","description")}, skills=skills)
    for name, args in [("info", {}), ("filter", dict(jobs=jobs,hard=rules["hard"],preferred=rules["preferred"])),
                       ("draft", draft), ("draft", dict(job={},skills=[])), ("info", {})]:
        msgs.append(("tools/call",dict(name="jobscout_"+name,arguments=args)))
    lines = [json.dumps(dict(jsonrpc="2.0",method=m,params=p,**({} if i==1 else {"id":i}))) for i,(m,p) in enumerate(msgs)]
    out = subprocess.check_output([BIN/("jobscout-mcp"+EXT)], input=("\n".join(lines)+"\n").encode(), timeout=30)
    replies = [json.loads(line)["result"] for line in out.splitlines()]
    check(len(replies[1]["tools"])==3 and [r["isError"] for r in replies[2:]]==[False,False,False,True,False], replies)
    info,f,d,again = [json.loads(replies[i]["content"][0]["text"]) for i in (2,3,4,6)]
    check(info==again and info["real_send"] is False and info["version"]=="0.1.0rc6", info)
    check(states(f)==["matched","pending","rejected"] and d["text"]==text and d["sent"] is False, (f,d))
    counts[1] += 5

def states(report):
    return [r["status"] for r in report["results"]]

def simulate(folder, code, request):
    def event(name, obj, error=""):
        return cli("ledger","demo",save(folder/(name+".json"),obj),"--state-dir",folder/"state",error=error)
    status = dict(action="status")
    first = event("status", status)
    check(not first["paused"] and first["locked"]==0, first)
    identity = dict(account="demo"+code,job_id="j1",recipient_id="r1",incoming_id="q")
    hold = dict(identity,action="hold",baseline=["q"],started_ms=100,text=request["incoming"]["text"],
                attachment="sample-"+code+".pdf",confirm_user_approved=True)
    event("invalid-approval", dict(hold,confirm_user_approved=1), "explicit review")
    held = event("hold",hold)
    check(held["status"]=="unknown" and not held["retry_allowed"], held)
    event("duplicate",hold,"already locked")
    event("other-account",dict(hold,account="someoneElse"),"different account")
    tail = dict(identity,id="a",side="system",source="platform_named_attachment",name=hold["attachment"],
                time_ms=200,receipt="已送达")
    receipt = dict(identity,action="receipt",observed_ms=300,rows=[{"id":"q"},tail])
    uncertain = event("uncertain",dict(receipt,rows=[{"id":"q"},dict(tail,receipt="处理中")]))
    check(uncertain["status"]=="unknown" and uncertain["retry_allowed"] is False, uncertain)
    check(event("pause",dict(action="pause"))["paused"], "pause")
    event("blocked",receipt,"paused")
    event("no-approval",dict(action="resume",confirm_user_approved=False),"explicit resume")
    check(event("status",status)["paused"],"pause lost")
    check(not event("resume",dict(action="resume",confirm_user_approved=True))["paused"],"resume")
    proof = event("receipt",receipt)
    check(proof["status"]=="evidence_matched" and not proof["real_delivery_verified"] and not proof["retry_allowed"],proof)
    check(event("replay",receipt)["status"]=="already_locked","replay")
    check(event("pause",dict(action="pause"))["paused"],"final pause")

def run(root, case):
    code,city,edu,exp,title,kind,skill,kw,currency,period,low,pay,days = case
    folder = root/code
    check(cli("init",folder)["status"]=="initialized",code)
    check(json.loads((folder/"profile.json").read_text("utf8"))==dict(skills=[],facts={}),code)
    base = dict(title=title,city=city,education=edu,experience=exp,employment=kind,weekends=days,
                description=skill+" "+kw,company="虚构单位"+code)
    jobs = [dict(base,id="j"+str(i),recipient_id="r"+str(i)) for i in range(1,4)]
    unit = {"month":"元/月","day":"元/天","hour":" USD/hour"}[period]
    for job,raw in zip(jobs,[str(pay)+unit,{"A":"面议","B":"","C":"待确认"}[code],str(low-1)+unit]):
        job["salary_raw"]=raw
    jobs[2].update(city="异地", description="仅限外派")
    with (folder/"jobs.csv").open("w",encoding="utf8",newline="") as out:
        w=csv.DictWriter(out,fieldnames=list(jobs[0]))
        w.writeheader()
        w.writerows(jobs)
    def label(field,value):
        return dict(field=field,values=[value])
    rules = dict(schema_version="1",hard=[label(k,base[k]) for k in ("city","education","experience","employment")]+[
        dict(field="keywords",values=[skill,kw],match="all"),label("exclude_keywords","外派"),
        dict(field="salary",min=low,currency=currency,period=period)],preferred=[label("weekends","双休")])
    profile = dict(skills=[skill,"未提及技能"])
    save(folder/"preferences.json",rules)
    save(folder/"profile.json",profile)
    shortlist = ("shortlist",folder,"--confirm-data-rights")
    cli("shortlist",folder,error="--confirm-data-rights")
    initial = cli(*shortlist)
    expected=["matched","pending","rejected"]
    check(states(initial)==(["pending","pending","rejected"] if code=="C" else expected),initial)
    short=cli(*shortlist,"--draft","j1")
    check(cli(*shortlist,"--draft","j2")["draft"] is None,code)
    if code=="C":
        check(short["draft"] is None,short)
        for i,amount in ((0,pay),(2,low-1)):
            jobs[i].pop("salary_raw")
            jobs[i]["salary"]=dict(min=amount,max=amount,currency=currency,period=period)
    req=save(folder/"jobs.json",dict(schema_version="1",jobs=jobs))
    def filtered(config):
        return cli("filter",req,"--config",config)
    report=filtered(folder/"preferences.json")
    check(states(report)==expected and report["results"][0]["preference_score"]==int(days=="双休"),report)
    changed=dict(rules,hard=rules["hard"][:-1]+[dict(rules["hard"][-1],min=pay+1)])
    stricter=filtered(save(folder/"higher.json",changed))
    check({r["job_id"]:r["status"] for r in stricter["results"]}==dict(j1="rejected",j2="pending",j3="rejected"),stricter)
    preferred=filtered(save(folder/"prefer-single.json",dict(rules,preferred=[label("weekends","单休")])))
    check(states(preferred)==expected and preferred["results"][0]["preference_score"]==int(days=="单休"),preferred)
    data=dict(job=jobs[0],profile=profile)
    draft=cli("draft",save(folder/"draft.json",data))["draft"]
    check(draft["facts"]==[skill] and draft["recipient_id"]=="r1" and (code=="C" or short["draft"]==draft),draft)
    no_skill=cli("draft",save(folder/"other-skill.json",dict(data,profile=dict(skills=["其他技能"]))))
    check(no_skill["draft"] is None,no_skill)
    incoming=dict(data,incoming=dict(id="q",job_id="j1",recipient_id="r1",text="请发简历"))
    review=cli("draft",save(folder/"incoming.json",incoming))
    check(review["reason"]=="resume_requested" and review["draft"] is None,review)
    mcp(jobs,rules,profile["skills"],draft["text"])
    simulate(folder,code,incoming)
    print(code,city,states(initial),states(report),report["results"][1]["salary_state"],"min",low,"->",pay+1,
          "score",report["results"][0]["preference_score"],"->",preferred["results"][0]["preference_score"],draft["text"],flush=True)

if __name__ == "__main__":
    if len(sys.argv)!=2 or sys.flags.optimize:
        raise SystemExit("Use the installed environment's Python with tests/replay.py NEW_DIRECTORY")
    root=Path(sys.argv[1]).absolute()
    if root.exists() or root.is_symlink():
        raise SystemExit("Choose a new empty path. Existing folders are never reused.")
    root.mkdir(mode=0o700)
    for case in CASES:
        run(root,case)
    for code,*_ in CASES:
        folder=root/code
        result=cli("ledger","demo",folder/"status.json","--state-dir",folder/"state")
        check(result["paused"] and result["matched"]==result["locked"]==1,result)
        print(code,"paused",result["paused"],"locked",result["locked"],"matched",result["matched"])
    print("OK | CLI",counts[0],"| MCP tools/call",counts[1],"| synthetic only")
