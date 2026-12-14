"""Scope audit for native corpus-bound proof receipts and dependency pins."""
import json
import re
import subprocess
import sys
from pathlib import Path

EXPECTED={"Hanbali.CorpusBound."+n for n in ("project_iff","project_binding_member","project_wellFormed",
    "project_exact_interval","no_numeric_binding","invalid_receipt_no_projection",
    "invalid_bindings_no_projection","changed_anchor_no_projection")}
MARKERS=(
    '"corpus-bound-synthetic: 15 exact binding, offset and ambiguity controls"',
    '"corpus-byte-native-replay: 207 valid byte receipts and 207 withheld unbound projections"',
)
PINS={"hanbaliFormalKernel":"e3ab076964f3ce3f98ce5a7fe93c9cf5b276e09e",
      "usul":"6df5be0b5d12bd36a0696a9052fc90b9b08e28e9"}
RECEIPT=re.compile(r"^'([^']+)' (?:does not depend on any axioms|depends on axioms: \[([^\]]*)\])$",re.MULTILINE)


def audit(text):
    seen=set()
    for name,axioms in RECEIPT.findall(text):
        if name not in EXPECTED or name in seen:
            raise ValueError("Unknown or duplicate theorem receipt: "+name)
        if {x.strip() for x in axioms.split(",") if x.strip()}-{"propext","Quot.sound"}:
            raise ValueError("Forbidden axiom: "+name)
        seen.add(name)
    if seen!=EXPECTED or any(text.splitlines().count(x)!=1 for x in MARKERS):
        raise ValueError("Missing theorem or native replay receipt")


def pins():
    manifest=json.loads(Path("lake-manifest.json").read_text())
    packages=manifest["packages"]
    if len(packages)!=len(PINS) or {p["name"] for p in packages}!=set(PINS):
        raise ValueError("Unexpected Lake dependency closure")
    for p in packages:
        n=p["name"]
        if p["type"]!="git" or p["rev"]!=PINS[n]:
            raise ValueError("Unpinned package: "+n)
        actual=subprocess.check_output(["git","-C",str(Path(manifest["packagesDir"])/n),
                                          "rev-parse","HEAD"],text=True).strip()
        if actual!=PINS[n]:
            raise ValueError("Checkout does not match pin: "+n)
    print("Verified exact kernel and IDA checkout revisions")


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--check-pins":
        pins()
        path=sys.argv[2]
    elif len(sys.argv)==2:
        path=sys.argv[1]
    else:
        raise SystemExit("usage: audit_corpus_proof.py [--check-pins] replay.log")
    audit(Path(path).read_text())
    print("Audited 8 native theorem receipts; 414 actual-data checks and 15 synthetic controls")
