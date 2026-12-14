namespace Hanbali.CorpusBound.Synthetic

open Usul.IDA
open Hanbali.CorpusBound

-- Entirely synthetic inputs; no actual witness receives a numeric source ID.
def l : WitnessLock := ⟨"fixture-work","fixture-witness","fixture-edition",10,List.replicate 32 11⟩
def a : Anchor := ⟨l.workId,l.witnessId,l.editionId,"fixture-record","fixture-locator",List.replicate 32 12⟩
def r : Receipt := ⟨a,l.sourceBytes,l.sourceHash,1,5,List.replicate 32 13,a.normalizedHash⟩
def b : Binding := ⟨17,l.witnessId,l.sourceBytes,l.sourceHash⟩

#guard decide (Valid l a r)
#guard decide (project l a r [] = none)
#guard decide (project l a r [b] = some (formRef r b))
#guard decide (formRef r b).WellFormed
#guard decide (project l {a with locator := "different"} r [b] = none)
#guard decide (project l a {r with replayedNormalizedHash := List.replicate 32 99} [b] = none)
#guard decide (project l a {r with sourceHash := List.replicate 32 99} [b] = none)
#guard decide (project l a {r with passageEnd := 11} [b] = none)
#guard decide (project l a {r with passageEnd := r.passageStart} [b] = none)
#guard decide (project l a {r with rawPassageHash := [1,2,3]} [b] = none)
#guard decide (project l a r [{b with sourceBytes := 11}] = none)
#guard decide (project l a r [{b with witnessId := "different"}] = none)
#guard decide (project l a r [b,{b with sourceId := 18}] = none)
#guard decide (project l a r [b,{b with witnessId := "other"}] = none)
#guard decide (project {l with editionId := "other"} a r [b] = none)

#eval "corpus-bound-synthetic: 15 exact binding, offset and ambiguity controls"
end Hanbali.CorpusBound.Synthetic
