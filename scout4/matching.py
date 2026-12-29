# SPDX-License-Identifier: MIT
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from importlib.metadata import version
import re

VERSION = version("jobscout-agent-candidate")
COLUMNS = "id title recipient_id company description city district location employment education experience weekends work_mode shift overtime salary_raw".split()
FIELDS = sorted((set(COLUMNS) - set("id recipient_id company description salary_raw".split()))
                | {"salary","keywords","exclude_keywords"})


def require(test, message):
    if not test:
        raise ValueError(message)


def string(v):
    require(isinstance(v,str) and 0 < len(v.strip()) <= 16000, "nonempty text required")
    return v.strip()


def number(v):
    try:
        n = Decimal(str(v))
    except InvalidOperation:
        raise ValueError("invalid pay amount") from None
    require(n.is_finite() and 0 <= n <= 10**10, "pay outside supported range")
    return n


def pay(note):
    raw = note.get("salary_raw")
    failed = ("collection_or_parse_error", None)
    if note.get("acquisition_error"):
        return failed
    try:
        if note.get("salary") is not None:
            if raw:
                return failed
            obj = note["salary"]
            lo, hi = [number(obj[k]) if obj.get(k) is not None else None for k in ("min","max")]
            if lo==0 or hi==0 or (lo is None and hi is None) or (lo is not None and hi is not None and hi<lo):
                return failed
            return "numeric",(lo,hi,obj.get("currency"),obj.get("period"))
        if raw is None or isinstance(raw,str) and not raw.strip():
            return "missing",None
        raw = string(raw).replace(" ","").lower()
        if raw in {"面议","薪资面议","可谈","薪资可谈","待议","negotiable"}:
            return "negotiable",None
        m = re.fullmatch(r"(\d{1,9}(?:\.\d{1,2})?)([k万]?)(?:[-~至](\d{1,9}(?:\.\d{1,2})?)([k万]?))?(元)?(?:/([时天月年]|小时))?",raw)
        if not m:
            return failed
        a,u,b,v,yuan,t = m.groups()
        factors = {"":1,"k":1000,"万":10000}
        lo = number(a)*factors[u or v or ""]
        hi = number(b)*factors[v or u] if b else lo
        if not 0 < lo <= hi:
            return failed
        unit = {"时":"hour","小时":"hour","天":"day","月":"month","年":"year"}.get(t)
        return "numeric",(lo,hi,"CNY" if yuan else None,unit)
    except (ValueError,TypeError,AttributeError):
        return failed


def compile_rule(rule):
    field = rule["field"]
    require(field in FIELDS,"unsupported field")
    if field=="salary":
        require(set(rule)<=set("field min max currency period".split()) and ("min" in rule or "max" in rule),
                "salary needs bounds, currency and period")
        low,high = number(rule.get("min",0)),number(rule.get("max",10**10))
        require(low<=high and rule["period"] in ["hour","day","month","year"]
                and re.fullmatch("[A-Z]{3}",rule["currency"]), "invalid salary rule")
        def compare(row,amount):
            if not amount or amount[2:]!=(rule["currency"],rule["period"]):
                return None
            a,b = amount[:2]
            if (b is not None and b<low) or (a is not None and a>high):
                return False
            if ("min" in rule and (a is None or a<low)) or ("max" in rule and (b is None or b>high)):
                return None
            return True
        return compare
    require(set(rule)<= {"field","values","match"} and rule.get("match","any") in ("any","all"),"bad text rule")
    vals=rule["values"]
    require(isinstance(vals,list) and 1<=len(vals)<=64,"values requires a list of 1–64 labels")
    wanted={string(x).casefold() for x in vals}
    def compare(row,amount):
        if field.endswith("keywords"):
            text=" ".join(row.get(k) or "" for k in ("title","description")).casefold()
            hits={w for w in wanted if w in text}
            excluded=field=="exclude_keywords"
            if hits and (excluded or rule.get("match")!="all" or hits==wanted):
                return not excluded
            return excluded if (row.get("description") or "").strip() else None
        value=(row.get(field) or "").strip().casefold()
        if value in {"","未知","unknown","未说明"}:
            return None
        return value in wanted and (len(wanted)==1 or rule.get("match")!="all")
    return compare


def evaluate(spec):
    require(spec.get("schema_version")=="1" and set(spec)<= {"schema_version","jobs","hard","preferred"},"expected schema 1")
    notes=spec["jobs"]
    require(isinstance(notes,list) and len(notes)<=1000,"up to 1000 jobs")
    checks=[]
    for group in ("hard","preferred"):
        rules=spec.get(group,[])
        require(isinstance(rules,list) and len(rules)<=50,"up to 50 rules per group")
        checks.extend((group,r["field"],compile_rule(r)) for r in rules)
    index={}
    for original in notes:
        row=dict(original)
        key=string(row["id"])
        require(key not in index,"duplicate job id")
        title=row.get("title") or ""
        if not row.get("employment"):
            categories=[label for label,rx in [("实习","实习"),("校招","校招|应届"),("初级全职","初级.*全职|全职.*初级")] if re.search(rx,title)]
            if len(categories)==1 and not re.search("非|不|无",title):
                row["employment"]=categories[0]
        desc=row.get("description") or ""
        if not row.get("weekends") and desc.strip() in ("双休","周末双休"):
            row["weekends"]="双休"
        kind,bounds=pay(row)
        rank=points=0
        trace=[]
        for group,name,fn in checks:
            outcome=fn(row,bounds)
            severity={True:0,None:1,False:2}[outcome]
            trace.append(dict(priority=group,field=name,status=["match","unknown","mismatch"][severity]))
            if group=="hard":
                rank=max(rank,severity)
            elif outcome:
                points+=1
        index[key]=dict(job_id=key,title=title,company=row.get("company"),salary_state=kind,
                        status=["matched","pending","rejected"][rank],preference_score=points,checks=trace)
    return dict(status="ok",results=sorted(index.values(),key=lambda item:(item["status"],-item["preference_score"],item["job_id"])),
                rules_configured=bool(checks),network=False,sent=False)


@dataclass(frozen=True)
class Letter:
    job_id:str
    recipient_id:str
    facts:list
    text:str


def opening(profile,job):
    for value in (job["id"],job["recipient_id"]):
        require(string(value)==value,"noncanonical identifier")
    skills=profile["skills"]
    require(isinstance(skills,list),"skills must be an array")
    evidence=string(job["description"]).casefold()
    used=[]
    for value in skills:
        name=string(value)
        require(len(name)<=80,"skill too long")
        if name not in used and re.search(r"(?<![a-z0-9])"+re.escape(name.casefold())+r"(?![a-z0-9+#])",evidence):
            used.append(name)
    if not used:
        return None
    body="您好，想了解一下%s的日常工作。我掌握的相关技能有%s，方便介绍一下岗位的主要任务吗？"%(string(job["title"]),"、".join(used[:4]))
    return Letter(string(job["id"]),string(job["recipient_id"]),used[:4],body)
