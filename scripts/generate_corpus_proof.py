"""Render metadata-only native checks from the actual byte replay artifact."""
import argparse
import json
from pathlib import Path
from replay_locked_witness import summary,strict_json,require

ROOT=Path(__file__).resolve().parents[1]

def q(x):return json.dumps(x,ensure_ascii=True)

def digest(x):return "["+", ".join(str(v) for v in bytes.fromhex(x))+"]"

def tuple_(*fields):return "⟨"+", ".join(fields)+"⟩"

def generate(result):
    w=result["witnessLock"]
    lines=[(ROOT/"CorpusBoundProof.lean").read_text(),(ROOT/"SyntheticCorpusControls.lean").read_text(),
           "namespace Hanbali.CorpusBound.ActualReplay","open Hanbali.CorpusBound",
           "def locked : WitnessLock := "+tuple_(q(w["workId"]),q(w["witnessId"]),q(w["editionId"]),
                                                  str(w["sourceBytes"]),digest(w["sourceHash"]))]
    for i,row in enumerate(result["receipts"]):
        name=f"a{i}"
        lines.append(f"def {name} : Anchor := "+tuple_(q(row["workId"]),q(row["witnessId"]),q(row["editionId"]),
                   q(row["recordId"]),q(row["locator"]),digest(row["normalizedRecordSha256"])))
        lines.append(f"def r{i} : Receipt := "+tuple_(name,str(row["sourceBytes"]),digest(row["sourceHash"]),
                   str(row["passageStart"]),str(row["passageEnd"]),digest(row["rawPassageSha256"]),
                   digest(row["replayedNormalizedSha256"])))
        require(row["sourceRef"] is None and row["numericSourceId"] is None,"Actual numeric binding invented")
        lines.append(f"#guard decide (Valid locked {name} r{i})")
        lines.append(f"#guard decide (project locked {name} r{i} [] = none)")
    lines += [f'#eval "corpus-byte-native-replay: {len(result["receipts"])} valid byte receipts and {len(result["receipts"])} withheld unbound projections"',
              "end Hanbali.CorpusBound.ActualReplay",""]
    return "\n".join(lines)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--receipts",type=Path,required=True)
    p.add_argument("--summary",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=strict_json(a.receipts.read_bytes())
    require(summary(result)==strict_json(a.summary.read_bytes()),"Metadata receipt pin mismatch")
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(generate(result))
if __name__=="__main__":main()
