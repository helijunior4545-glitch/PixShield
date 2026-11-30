import hashlib
import json
from .evidence_integrity import integrity_status,timestamp

def manifest(items,declarations,rows):
    return {"schema":"pixshield.manifest.v1","evidence":[{"id":str(i.pk),"kind":i.kind,
        "source_reference":i.source_reference,"content_sha256":i.content_sha256,
        "record_sha256":i.record_sha256,"integrity":integrity_status(i),
        "recorded_at":timestamp(i.created_at),"declared_at":timestamp(i.occurred_at),
        "classification":"recorded_declaration","original_verified":False} for i in items],
        "declarations":[{"id":str(d.pk),"party":d.party,"topic":d.topic,"position":d.position,
        "classification":"attributed_statement"} for d in declarations],
        "attestations":[{"id":str(r.pk),"evidence_id":str(r.evidence_id),"key_id":str(r.key_id),
        "position":r.position,"classification":"recorded_signed_position"} for r in rows]}

def trace(engines,manifest):
    local={i["id"] for i in manifest["evidence"]}
    declarations={i["id"] for i in manifest["declarations"]}
    result=[]
    for name,engine in sorted(engines.items()):
        for s in engine["review_signals"]+engine.get("verification_gaps",[]):
            code=s.get("code","cross_transaction_reuse")
            refs=[{"type":"evidence","id":i,"resolution":"local_manifest" if i in local else "unresolved"}
                for i in sorted(set(s.get("evidence_ids",[])+([s["evidence_id"]] if "evidence_id" in s else [])))]
            refs.extend({"type":"declaration","id":i,"resolution":"local_manifest" if i in declarations else "unresolved"}
                for i in sorted(set(s.get("declaration_ids",[]))))
            refs.extend({"type":"external_transaction_evidence","id":m["evidence_id"],"transaction_id":m["transaction_id"],
                "resolution":"engine_reference_only"} for m in sorted(s.get("matches",[]),key=lambda m:(m["transaction_id"],m["evidence_id"])))
            identity={"engine":name,"schema":engine["schema"],"code":code,"references":refs,
                "topic":s.get("topic"),"party":s.get("party"),"categories":s.get("categories"),"kind":s.get("kind")}
            digest=hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            result.append({"id":digest,**identity,"classification":"verification_gap" if s in engine.get("verification_gaps",[]) else "review_signal",
                "assessment":"unverified_inference","detail":s})
    return result

def extend_plan(base,signals,truncated):
    tasks=base["tasks"]
    human=tasks.pop()
    if truncated and not any(t["id"]=="expand_scope" for t in tasks):
        tasks.insert(0,{"id":"expand_scope","action":"review_full_scope","reason":"bounded_query_incomplete",
            "targets":[],"candidate_source_types":[],"depends_on":[],"status":"suggested"})
    scope=["expand_scope"] if truncated else []
    seen=set()
    for s in signals:
        if s["id"] in seen:continue
        seen.add(s["id"])
        tasks.append({"id":"signal:"+s["id"],"action":"review_investigative_signal","reason":s["code"],
            "signal_id":s["id"],"targets":[r["id"] for r in s["references"]],"references":s["references"],
            "candidate_source_types":[],"depends_on":scope[:],"status":"suggested"})
    human["depends_on"]=[t["id"] for t in tasks]
    tasks.append(human)
    levels={}
    for task in tasks:
        levels[task["id"]]=1+max((levels[d] for d in task["depends_on"]),default=-1)
    return {**base,"schema":"pixshield.dossier.plan.v1","truncated":truncated,
        "parallel_waves":[[t["id"] for t in tasks if levels[t["id"]]==n] for n in range(max(levels.values())+1)]}
