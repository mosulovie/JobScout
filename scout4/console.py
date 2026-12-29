# SPDX-License-Identifier: MIT
import argparse
import csv
import json
import sqlite3
import sys
from pathlib import Path
from dataclasses import asdict
from .journal import ledger,requested
from .matching import COLUMNS,FIELDS,VERSION,require,opening,evaluate,string


class Arguments(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def read(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=8388608,
            "expected a regular local file up to 8 MiB")
    def object_fields(pairs):
        obj=dict(pairs)
        require(len(obj)==len(pairs),"duplicate key")
        return obj
    value=json.loads(path.read_text(encoding="utf-8-sig"),object_pairs_hook=object_fields)
    require(isinstance(value,dict),"expected JSON object")
    return value


def new_folder(folder):
    require(not folder.exists(),"choose a new folder")
    folder.mkdir(parents=True,mode=0o700)
    for filename,content in {"jobs.csv":",".join(COLUMNS)+"\n","profile.json":'{"skills":[],"facts":{}}',
                             "preferences.json":'{"schema_version":"1","preferred":[],"hard":[]}',".gitignore":"*\n"}.items():
        with (folder/filename).open("x",encoding="utf8") as out:
            out.write(content)
    return dict(status="initialized",next="Edit jobs.csv, profile.json and preferences.json")


def compose(data):
    if "incoming" in data:
        msg=data["incoming"]
        job=data["job"]
        for value in (job["id"],job["recipient_id"],msg["id"],msg["job_id"],msg["recipient_id"]):
            require(string(value)==value,"noncanonical identifier")
        require(msg["job_id"]==job["id"],"recipient or job mismatch")
        require(msg["recipient_id"]==job["recipient_id"],"recipient or job mismatch")
        reason="resume_requested" if requested(msg["text"]) else "manual_reply"
        return dict(status="needs_review",reason=reason,draft=None)
    result=opening(data["profile"],data["job"])
    if result:
        return dict(status="draft",draft=asdict(result))
    return dict(status="needs_review",reason="no matching skill",draft=None)


def shortlist(args):
    require(args.confirm_data_rights,"--confirm-data-rights required for your own permitted notes")
    folder=args.folder
    config=read(folder/"preferences.json")
    require("jobs" not in config,"keep jobs in CSV")
    path=folder/"jobs.csv"
    require(not path.is_symlink() and path.stat().st_size<=8388608,"invalid CSV file or size")
    with path.open(encoding="utf-8-sig",newline="") as source:
        sheet=csv.DictReader(source,strict=True)
        cols=sheet.fieldnames or []
        require({"title","id"}<=set(cols)<=set(COLUMNS) and len(set(cols))==len(cols),"check CSV columns")
        jobs={}
        for record in sheet:
            require(None not in record and None not in record.values(),"check CSV commas")
            key=string(record["id"])
            require(key not in jobs and len(jobs)<1000,"duplicate ID or too many jobs")
            string(record["title"])
            jobs[key]={k:v.strip() for k,v in record.items()}
    require(jobs,"empty CSV")
    report=evaluate(dict(config,jobs=list(jobs.values())))
    if args.draft is None:
        return report
    require(args.draft in jobs,"unknown job ID")
    chosen=next(x for x in report["results"] if x["job_id"]==args.draft)
    if not report["rules_configured"] or chosen["status"]!="matched":
        return dict(status="needs_review",draft=None,result=chosen)
    return compose(dict(job=jobs[args.draft],profile=read(folder/"profile.json")))


def dispatch():
    p=Arguments(prog="jobscout-agent")
    p.add_argument("--version",action="version",version=VERSION)
    actions=p.add_subparsers(dest="verb",required=True)
    for name in "init shortlist filter draft capabilities status hosts ledger".split():
        a=actions.add_parser(name,allow_abbrev=False)
        if name in ("init","shortlist"):
            a.add_argument("folder",type=Path)
        if name=="shortlist":
            a.add_argument("--confirm-data-rights",action="store_true")
            a.add_argument("--draft",metavar="ID")
        if name=="ledger":
            a.add_argument("session")
            a.add_argument("--state-dir",type=Path,required=True)
        if name in ("filter","draft","ledger"):
            a.add_argument("request",type=Path)
        if name=="filter":
            a.add_argument("--config",type=Path)
    opts=p.parse_args()
    if opts.verb=="hosts":
        return Path(__file__).with_name("HOSTS.md").read_text(encoding="utf8")
    if opts.verb in ("capabilities","status"):
        return dict(version=VERSION,commands={k:c.format_usage().strip() for k,c in actions.choices.items()},
                    csv_columns=COLUMNS,filter_fields=FIELDS,mcp="jobscout-mcp",real_send=False,mode="manual",
                    ledger_actions=["status","hold","receipt","pause","resume"])
    if opts.verb=="init":
        return new_folder(opts.folder)
    if opts.verb=="shortlist":
        return shortlist(opts)
    obj=read(opts.request)
    if opts.verb=="ledger":
        return ledger(opts.state_dir,opts.session,obj)
    if opts.verb=="draft":
        return compose(obj)
    if opts.config:
        options=read(opts.config)
        require(set(obj)=={"schema_version","jobs"} and obj["schema_version"]=="1" and "jobs" not in options,
                "use separate rules and jobs with schema 1")
        obj=dict(options,jobs=obj["jobs"])
    return evaluate(obj)


def main():
    try:
        output=dispatch()
    except (OSError,sqlite3.Error,KeyError,ValueError,TypeError,AttributeError,csv.Error,RecursionError,OverflowError) as err:
        note=str(err) if type(err) in (ValueError,KeyError) else "Check local paths, UTF-8, permissions and field types"
        print(json.dumps(dict(status="error",error=type(err).__name__,detail=note,sent=False)))
        return 2
    if isinstance(output,str):
        sys.stdout.buffer.write(output.encode("utf8"))
    else:
        print(json.dumps(dict(output,network=False,sent=False)))
    return 0
