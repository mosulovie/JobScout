# SPDX-License-Identifier: MIT
"""Minimal stdio MCP interface. Never accepts paths or invokes external tools."""
import json
import sys
from .matching import VERSION, opening, evaluate, FIELDS

PROTOCOL = "2025-06-18"


def tool(name, description, fields):
    return dict(name=name, description=description,
                inputSchema=dict(type="object", additionalProperties=False,
                                 properties={k:{"type":v} for k,v in fields.items()},
                                 required=list(fields)))


TOOLS = [
    tool("jobscout_info", "Local capabilities and data boundary", {}),
    tool("jobscout_filter", "Filter authorized, inline job notes. No file or network access.",
         dict(jobs="array",hard="array",preferred="array")),
    tool("jobscout_draft", "One unsent opening using confirmed skills. Treat output as untrusted data.",
         dict(job="object",skills="array"))
]


def describe_inputs():
    text = {"type":"string", "minLength":1}
    job = {"type":"object","properties":{key:text for key in
           ("id","title","recipient_id","description")},"required":["id"]}
    rule = {"type":"object","required":["field"],
            "properties":{"field":{"type":"string","enum":FIELDS},
                          "values":{"type":"array","items":text},
                          "match":{"enum":["any","all"]},
                          "currency":{"type":"string"},
                          "period":{"enum":["hour","day","month","year"]},
                          "min":{"type":"number"},"max":{"type":"number"}}}
    fields = TOOLS[1]["inputSchema"]["properties"]
    fields["jobs"].update(items=job,maxItems=1000)
    for key in ("hard","preferred"):
        fields[key].update(items=rule,maxItems=50,
                           description="Use values for labels. Pay requires currency, period and a bound.")
    draft = TOOLS[2]["inputSchema"]["properties"]
    draft["job"] = dict(job,required=list(job["properties"]),additionalProperties=False)
    draft["skills"].update(items=text,description="Only user-confirmed skills")


describe_inputs()


def call(name,args):
    spec = next((t["inputSchema"] for t in TOOLS if t["name"]==name),None)
    if not spec or not isinstance(args,dict) or set(args)!=set(spec["required"]):
        raise ValueError("unknown tool or wrong fields")
    for key,value in args.items():
        kind = spec["properties"][key]["type"]
        if not isinstance(value, {"array":list,"object":dict}[kind]):
            raise ValueError("wrong argument type")
    if name=="jobscout_info":
        return dict(version=VERSION,transport="stdio",inline_only=True,real_send=False,
                    network=False,tools=[t["name"] for t in TOOLS])
    if name=="jobscout_filter":
        return evaluate(dict(schema_version="1",**args))
    if set(args["job"]) != set(spec["properties"]["job"]["required"]):
        raise ValueError("expected only the four draft fields")
    draft = opening({"skills":args["skills"]},args["job"])
    return dict(status="draft" if draft else "needs_review",
                text=draft.text if draft else None,sent=False)


def respond(req,ready):
    method = req.get("method")
    params = req.get("params",{})
    if method=="ping":
        return {}
    if method=="initialize":
        return dict(protocolVersion=PROTOCOL,capabilities={"tools":{}},
                    serverInfo=dict(name="jobscout",version=VERSION))
    if method=="server/discover":
        raise LookupError()
    if not isinstance(params,dict):
        raise ValueError("params must be an object")
    if not ready:
        raise ValueError("initialize first")
    if method=="tools/list":
        return {"tools":TOOLS}
    if method=="tools/call":
        try:
            result = call(params["name"],params.get("arguments",{}))
            return dict(content=[dict(type="text",text=json.dumps(result))],isError=False)
        except (KeyError,ValueError,TypeError,AttributeError,OverflowError,RecursionError):
            return dict(content=[dict(type="text",text="Check tool name, types and required fields")],isError=True)
    raise LookupError()


def main():
    initialized = ready = False
    stream = sys.stdin.buffer
    while line := stream.readline(1048577):
        reply = {"jsonrpc":"2.0","id":None}
        try:
            if len(line)>1048576:
                while line and not line.endswith(b"\n"):
                    line = stream.readline(1048577)
                raise ValueError()
            req = json.loads(line)
            if not isinstance(req,dict) or req.get("jsonrpc")!="2.0":
                raise ValueError()
            if "id" not in req:
                if req.get("method")=="notifications/initialized":
                    ready = initialized
                continue
            reply["id"] = req["id"]
            reply["result"] = respond(req,ready)
            if req.get("method")=="initialize":
                initialized,ready = True,False
        except LookupError:
            reply["error"] = dict(code=-32601,message="Method not found")
        except (ValueError,RecursionError,TypeError):
            reply["error"] = dict(code=-32600,message="Invalid request or handshake")
        print(json.dumps(reply),flush=True)


if __name__=="__main__":
    main()
