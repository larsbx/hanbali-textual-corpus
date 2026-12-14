"""Trace exact raw witness offsets against the pinned canonical segmenter.

Outputs only metadata/digests, never raw witness text or normalized excerpts.
A raw interval is a bounding byte range for contributing lines, not an
assertion that the raw slice hashes to the normalized chapter record digest.
"""
import argparse
import hashlib
import json
import re
import sys
import types
from dataclasses import dataclass
from pathlib import Path

REV = "6df5be0b5d12bd36a0696a9052fc90b9b08e28e9"
WORK = "ibn_qudama.umda"
WITNESS = "openiti-ibnqudama-umda-shamela11315"
PROVIDER_REV = "f1e38210b32fd0d043949ff6471e869d658c3b16"
PROVIDER_BLOB = "d2bc64e68c219cbeb6e84ce259a034016ddfefa4"
PROVIDER_URL = ("https://raw.githubusercontent.com/OpenITI/0625AH/" + PROVIDER_REV +
                "/data/0620IbnQudamaMaqdisi/0620IbnQudamaMaqdisi.CumdatFiqh/0620IbnQudamaMaqdisi.CumdatFiqh.Shamela0011315-ara1")
SOURCE_SHA = "46a47285cf2cf1796a675853df7c5d6d69de7084666064dba6b596cf4863cd84"
SOURCE_BYTES = 277959
REGISTRY = "corpus/registry.json"
LOCK = "corpus/lock.json"
REFERENCE = "corpus/proposals/fiqh-acts/reference.json"
RECORDS = "corpus/records/openiti-ibnqudama-umda-shamela11315.jsonl"
QA = "pipeline/usul_corpus/qa.py"
ABWAB = "pipeline/usul_corpus/abwab.py"
PINS = {
    REGISTRY:"3fbc26479d52d7c7b3663fbd0e03e0db1201c767",
    LOCK:"c0d8b4bc66303d2523c00e46df217284683023a7",
    REFERENCE:"995c4905e25d4ad8d8e223c11b21187ad4da737e",
    RECORDS:"c16f4a705b5bc8ff2c70e846ca4453c0517cb84b",
    QA:"b2488e10df6307c077392ebdda2243df8314ab1f",
    ABWAB:"92f4fe3daa13b3fd0ad91cf461fa05213251ca58",
}
HEX64 = re.compile(r"[0-9a-f]{64}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()


def canonical(obj, ascii=True):
    return json.dumps(obj,sort_keys=True,ensure_ascii=ascii,allow_nan=False,separators=(",",":")).encode("utf-8")


def strict_json(data):
    def unique(pairs):
        out={}
        for k,v in pairs:
            require(k not in out,"Duplicate JSON key")
            out[k]=v
        return out
    return json.loads(data,object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Non-JSON constant")))


def load_inputs(root):
    data={}; identity={}
    for path,pin in PINS.items():
        raw=(root/path).read_bytes()
        require(git_blob(raw)==pin,"Pinned source blob mismatch: "+path)
        data[path]=raw
        identity[path]={"gitBlob":pin,"sha256":sha(raw),"bytes":len(raw)}
    # Execute only the two exact pinned, inspected source modules.
    pkg="pinned_corpus_trace"
    package=types.ModuleType(pkg);package.__path__=[];sys.modules[pkg]=package
    modules={}
    for name,path in (("qa",QA),("abwab",ABWAB)):
        m=types.ModuleType(pkg+"."+name)
        m.__package__=pkg
        sys.modules[m.__name__]=m
        exec(compile(data[path],path,"exec"),m.__dict__)
        modules[name]=m
    return data,identity,modules["qa"],modules["abwab"]


def verify_source(raw, registry, lock, reference):
    require(type(raw) is bytes and len(raw)==SOURCE_BYTES and sha(raw)==SOURCE_SHA
            and git_blob(raw)==PROVIDER_BLOB,"Primary witness differs from exact byte lock")
    works=[w for w in registry["works"] if w["id"]==WORK]
    require(len(works)==1,"Missing/duplicate work identity")
    work=works[0]
    witnesses=[w for w in work["witnesses"] if w["id"]==WITNESS]
    require(len(witnesses)==1,"Missing/duplicate witness link")
    w=witnesses[0]
    require(work["rights"]=="public_domain_text" and work["segmenter"]=={"kind":"abwab"},
            "Source rights descriptor or segmenter changed")
    require(w["kind"]=="openiti" and w["repo"]=="0625AH" and w["commit"]==PROVIDER_REV
            and PROVIDER_URL.endswith("/"+w["path"]) and w["edition"]=="Shamela 11315",
            "Provider descriptor changed")
    l=lock["witnesses"][WITNESS]
    require(l["witness"]==WITNESS and l["bytes"]==SOURCE_BYTES and l["sha256"]==SOURCE_SHA
            and l["url"]==PROVIDER_URL,"Registry/lock mismatch")
    pins=[x for x in reference["source_pins"] if (x["work"],x["witness"])==(WORK,WITNESS)]
    require(len(pins)==1 and pins[0]["bytes"]==SOURCE_BYTES and pins[0]["sha256"]==SOURCE_SHA
            and pins[0]["url"]==PROVIDER_URL,"ACT source pin mismatch")
    return {"workId":WORK,"witnessId":WITNESS,
            "editionId":"registry-edition-v1:"+sha(canonical([WORK,WITNESS,w["edition"]],ascii=False)),
            "editionDescriptor":w["edition"],"sourceHash":SOURCE_SHA,"sourceBytes":SOURCE_BYTES,
            "providerRevision":PROVIDER_REV,"providerGitBlob":PROVIDER_BLOB,
            "rawBytesVerified":True,"rightsLabel":work["rights"],
            "redistributionAuthorization":"not-evaluated","historicalAuthenticationPerformed":False}


@dataclass(frozen=True)
class LineTrace:
    text: str
    page: tuple | None
    heading: bool
    start: int
    end: int

    def triple(self):
        return self.text,self.page,self.heading


def trace_clean_lines(source, qa):
    marker="#META#Header#End#"
    head,sep,body=source.partition(marker)
    if not sep:
        body=source; offset=0
    else:
        offset=len((head+sep).encode("utf-8"))
    lines=body.splitlines()
    chunks=body.splitlines(keepends=True)
    require(len(lines)==len(chunks),"Physical-line count mismatch")
    # Follow canonical cleaning predicates; canonical _lines owns page assignment.
    raw_selected=[]
    for line,chunk in zip(lines,chunks):
        require(chunk.startswith(line),"Physical line does not match source")
        start=offset; end=start+len(line.encode("utf-8"))
        offset+=len(chunk.encode("utf-8"))
        parts=qa._PAGE.split(qa._PREFIX.sub("",line))
        cleaned=" ".join(qa._MILESTONE.sub("",qa._TAG.sub(""," ".join(parts[0::3]))).split())
        if cleaned:
            raw_selected.append((cleaned,line.startswith("### "),start,end))
    require(offset==len(source.encode("utf-8")),"Byte-offset traversal did not cover source")
    canonical_lines=qa._lines(source)
    require(len(raw_selected)==len(canonical_lines),"Canonical cleaned-line count differs")
    trace=[]
    for (cleaned,heading,start,end),(text,page,head) in zip(raw_selected,canonical_lines):
        require((cleaned,heading)==(text,head),"Canonical cleaned line differs")
        trace.append(LineTrace(text,page,head,start,end))
    return trace


def trace_matn(source,qa,abwab):
    out=[]
    # Exact options for this one work are checked by verify_source.
    for line in trace_clean_lines(source,qa):
        title=abwab._TAG.sub("",line.text) if line.heading else line.text
        if line.heading and abwab._navigation(title):
            continue
        if (line.heading and out and out[-1].heading and out[-1].text in abwab._RANKS
                and not abwab._RANK.match(title)):
            old=out[-1]
            out[-1]=LineTrace(old.text+" "+title,old.page,True,old.start,line.end)
        else:
            out.append(LineTrace(title,line.page,line.heading,line.start,line.end))
    require([x.triple() for x in out]==abwab._matn(source,None,False),"Trace differs from canonical matn")
    return out


def read_records(raw):
    out=[];seen=set()
    for line in raw.splitlines(keepends=True):
        if not line.strip():continue
        r=strict_json(line)
        require(r["id"] not in seen,"Duplicate record id")
        seen.add(r["id"])
        require(r["work"]==WORK and r["witness"]==WITNESS and r["record_type"]=="bab"
                and r["status"]=="candidate","Unexpected chapter record")
        out.append((r,sha(line)))
    return out


def trace_units(raw,records,qa,abwab,lock):
    source=raw.decode("utf-8",errors="strict")
    traced=trace_matn(source,qa,abwab)
    pairs=[(l.text,l.page) for l in traced]
    units=abwab.segment_abwab(source)
    require(len(units)==len(records),"Canonical unit/record count mismatch")
    out=[];cursor=0;prev_end=0
    for index,(unit,(r,line_sha)) in enumerate(zip(units,records),1):
        tag=f"b{index:05d}"
        record_id=f"{WORK}.{WITNESS.replace('-','_')}.{tag}"
        where=f"/v{unit.page[0]:02d}:p{unit.page[1]:03d}" if unit.page else ""
        locator=f"src:{WITNESS}{where}#{tag}"
        span=[p[1] for p in (unit.page,unit.end_page) if p] or None
        require((r["id"],r["locator"],r["page_span"],r["rank"],r["heading_ar"],r["path_ar"],r["sha256"])==
                (record_id,locator,span,unit.rank,unit.heading,list(unit.path),unit.sha256),
                "Canonical record metadata or normalized-unit digest mismatch: "+record_id)
        body=list(unit.body)
        # Require a unique, forward contiguous match of canonical body lines.
        # Lines skipped by the parser may be covered inside the raw bounding range.
        matches=[s for s in range(cursor,len(pairs)-len(body)+1)
                 if pairs[s:s+len(body)]==body]
        require(len(matches)==1,"Missing/ambiguous canonical line trace: "+record_id)
        s=matches[0]; e=s+len(body);cursor=e
        start,end=traced[s].start,traced[e-1].end
        require(prev_end<=start<end<=len(raw),"Overlapping or invalid raw byte interval")
        passage=raw[start:end]
        passage.decode("utf-8",errors="strict")
        prev_end=end
        out.append({"workId":lock["workId"],"witnessId":lock["witnessId"],"editionId":lock["editionId"],
                    "recordId":record_id,"locator":locator,"pageSpan":span,"recordLineSha256":line_sha,
                    "normalizedRecordSha256":r["sha256"],"replayedNormalizedSha256":unit.sha256,
                    "sourceHash":lock["sourceHash"],"sourceBytes":lock["sourceBytes"],
                    "passageStart":start,"passageEnd":end,"rawPassageSha256":sha(passage),
                    "contributingCleanedLines":len(body),"rawSpanKind":"bounding-interval-of-contributing-lines",
                    "numericSourceId":None,"sourceRef":None,"sourceRefEligible":False,
                    "status":"byte-verified-provisional","historicalAuthenticationPerformed":False})
    return out


def join_loci(reference,receipts):
    by_id={r["recordId"]:r for r in receipts}
    require(len(by_id)==len(receipts),"Duplicate traced record")
    links=[]
    for item in reference["proposals"]:
        require(item["status"]=="candidate" and item["admitted"] is False and
                item["ida_bridge"]["profile_admitted"] is False,"Candidate status changed")
        key={"symbol":item["ida_bridge"]["operation_symbol"],"version":item["proposed_definition_version"]}
        for l in item["source_loci"]:
            require(l["mapping_status"]=="candidate" and l["record_id"] in by_id,"Missing or admitted source locus")
            r=by_id[l["record_id"]]
            require((l["work"],l["witness"],l["locator"],l["page_span"])==
                    (r["workId"],r["witnessId"],r["locator"],r["pageSpan"]),"Changed source locus identity")
            links.append({"kindKey":key,"recordId":r["recordId"],"rawPassageSha256":r["rawPassageSha256"],
                          "sourceRef":None,"status":"candidate-metadata-and-byte-span-linked"})
    return links


def run(upstream,witness):
    data,identity,qa,abwab=load_inputs(upstream)
    reference=strict_json(data[REFERENCE])
    raw=witness.read_bytes()
    lock=verify_source(raw,strict_json(data[REGISTRY]),strict_json(data[LOCK]),reference)
    receipts=trace_units(raw,read_records(data[RECORDS]),qa,abwab,lock)
    links=join_loci(reference,receipts)
    linked={x["recordId"] for x in links}
    return {"schemaVersion":1,"upstreamRevision":REV,"inputIdentity":identity,"witnessLock":lock,
            "receipts":receipts,"candidateLinks":links,
            "counts":{"canonicalRecordDigestsReplayed":len(receipts),"rawBoundingIntervals":len(receipts),
                      "candidateActions":len(reference["proposals"]),"candidateLocusLinks":len(links),
                      "distinctLinkedReceipts":len(linked),"recordsWithoutPageSpan":sum(x["pageSpan"] is None for x in receipts),
                      "actualSourceRefs":0},
            "blockers":["No independently authorized numeric source ID binding.",
                        "Raw bounding range is not a scholarly interpretation or proof of a proposition.",
                        "Methodological loci outside this one witness remain page-only."],
            "releaseAuthorized":False}


def summary(result):
    return {k:result[k] for k in ("schemaVersion","upstreamRevision","inputIdentity","witnessLock","counts","blockers","releaseAuthorized")} | {
        "indexSha256":sha(canonical(result))}


def selected_receipts(result):
    linked={x["recordId"] for x in result["candidateLinks"]}
    return {"schemaVersion":1,"sourceIndexSha256":sha(canonical(result)),
            "witnessLock":result["witnessLock"],"candidateLinks":result["candidateLinks"],
            "receipts":[r for r in result["receipts"] if r["recordId"] in linked],
            "releaseAuthorized":False}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--upstream",type=Path,required=True)
    p.add_argument("--witness",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--check-summary",type=Path)
    p.add_argument("--check-linked",type=Path)
    a=p.parse_args()
    result=run(a.upstream,a.witness)
    s=summary(result)
    if a.check_summary:
        require(strict_json(a.check_summary.read_bytes())==s,"Exact trace summary mismatch")
    linked=selected_receipts(result)
    if a.check_linked:
        require(strict_json(a.check_linked.read_bytes())==linked,"Exact linked receipt inventory differs")
    a.out.mkdir(parents=True,exist_ok=True)
    for name,obj in (("corpus-byte-receipts.json",result),("corpus-byte-summary.json",s),
                     ("linked-passage-receipts.json",linked)):
        (a.out/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(s["counts"],sort_keys=True))
    print("Raw byte intervals and normalized digests checked; no source ID, admission or release")

if __name__=="__main__":
    main()
