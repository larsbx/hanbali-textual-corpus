import HanbaliFormalKernel

/-!
Exact conditional IDA SourceRef projection from a replayed raw-byte bounding
interval. Hashes and normalized segmentation identities are host evidence, not
proved collision resistance, historical authenticity or authority. A numeric
source map remains an explicit separate input.
-/
namespace Hanbali.CorpusBound

open Usul.IDA

structure WitnessLock where
  workId : String
  witnessId : String
  editionId : String
  sourceBytes : Nat
  sourceHash : List Nat
  deriving DecidableEq

structure Anchor where
  workId : String
  witnessId : String
  editionId : String
  recordId : String
  locator : String
  normalizedHash : List Nat
  deriving DecidableEq

structure Receipt where
  anchor : Anchor
  sourceBytes : Nat
  sourceHash : List Nat
  passageStart : Nat
  passageEnd : Nat
  rawPassageHash : List Nat
  replayedNormalizedHash : List Nat
  deriving DecidableEq

structure Binding where
  sourceId : Nat
  witnessId : String
  sourceBytes : Nat
  sourceHash : List Nat
  deriving DecidableEq

/-- The normalized record digest and raw interval digest are distinct fields.
The former is checked against the record anchor; the latter is projected. -/
def Valid (l : WitnessLock) (a : Anchor) (r : Receipt) : Prop :=
  l.workId ≠ "" ∧ l.witnessId ≠ "" ∧ l.editionId ≠ "" ∧
  a.workId = l.workId ∧ a.witnessId = l.witnessId ∧ a.editionId = l.editionId ∧
  a.recordId ≠ "" ∧ a.locator ≠ "" ∧ r.anchor = a ∧
  0 < l.sourceBytes ∧ r.sourceBytes = l.sourceBytes ∧ r.sourceHash = l.sourceHash ∧
  Judgment.DigestShape l.sourceHash ∧ Judgment.DigestShape a.normalizedHash ∧
  r.replayedNormalizedHash = a.normalizedHash ∧
  Judgment.DigestShape r.rawPassageHash ∧
  r.passageStart < r.passageEnd ∧ r.passageEnd ≤ r.sourceBytes

instance (l : WitnessLock) (a : Anchor) (r : Receipt) : Decidable (Valid l a r) := by
  unfold Valid
  infer_instance

def BindingTableOK (bs : List Binding) : Prop :=
  (bs.map Binding.sourceId).Nodup ∧ (bs.map Binding.witnessId).Nodup ∧
  ∀ b ∈ bs, b.witnessId ≠ "" ∧ 0 < b.sourceBytes ∧ Judgment.DigestShape b.sourceHash

instance (bs : List Binding) : Decidable (BindingTableOK bs) := by
  unfold BindingTableOK
  infer_instance

def matchingBindings (bs : List Binding) (l : WitnessLock) : List Binding :=
  bs.filter fun b => b.witnessId == l.witnessId

def boundMatches (l : WitnessLock) (b : Binding) : Prop :=
  b.sourceBytes = l.sourceBytes ∧ b.sourceHash = l.sourceHash

instance (l : WitnessLock) (b : Binding) : Decidable (boundMatches l b) := by
  unfold boundMatches
  infer_instance

/-- No invented numeric identifier; local projection only. -/
def formRef (r : Receipt) (b : Binding) : Hanbali.SourceRef :=
  ⟨b.sourceId, r.sourceHash, r.sourceBytes, r.passageStart, r.passageEnd, r.rawPassageHash⟩

def project (l : WitnessLock) (a : Anchor) (r : Receipt) (bs : List Binding) :
    Option Hanbali.SourceRef :=
  if Valid l a r ∧ BindingTableOK bs then
    match matchingBindings bs l with
    | [b] => if boundMatches l b then some (formRef r b) else none
    | _ => none
  else none

theorem project_iff (l : WitnessLock) (a : Anchor) (r : Receipt) (bs : List Binding)
    (ref : Hanbali.SourceRef) :
    project l a r bs = some ref ↔
      Valid l a r ∧ BindingTableOK bs ∧
        ∃ b, matchingBindings bs l = [b] ∧ boundMatches l b ∧ formRef r b = ref := by
  by_cases hv : Valid l a r ∧ BindingTableOK bs
  · cases hm : matchingBindings bs l with
    | nil => simp [project, hv, hm]
    | cons b rest =>
      cases rest with
      | nil =>
        by_cases hb : boundMatches l b
        · simp [project, hv, hm, hb]
        · simp [project, hv, hm, hb]
      | cons c cs => simp [project, hv, hm]
  · simp [project, hv]
    intro h1 h2
    exact False.elim (hv ⟨h1, h2⟩)

theorem project_binding_member {l : WitnessLock} {a : Anchor} {r : Receipt}
    {bs : List Binding} {ref : Hanbali.SourceRef} (h : project l a r bs = some ref) :
    ∃ b ∈ bs, b.witnessId = l.witnessId ∧ b.sourceId = ref.sourceId ∧ boundMatches l b := by
  rcases (project_iff l a r bs ref).mp h with ⟨_, _, b, hm, hb, hr⟩
  have hmem : b ∈ matchingBindings bs l := by rw [hm]; simp
  have hb' : b ∈ bs ∧ b.witnessId = l.witnessId := by
    simpa [matchingBindings] using hmem
  exact ⟨b, hb'.1, hb'.2, by rw [← hr]; rfl, hb⟩

theorem project_wellFormed {l : WitnessLock} {a : Anchor} {r : Receipt}
    {bs : List Binding} {ref : Hanbali.SourceRef} (h : project l a r bs = some ref) :
    ref.WellFormed := by
  rcases (project_iff l a r bs ref).mp h with ⟨hv, _, b, _, _, hr⟩
  rcases hv with ⟨_, _, _, _, _, _, _, _, _, _, _, hh, hs, _, _, hp, hlt, hend⟩
  rw [← hr]
  exact ⟨by simpa [formRef, hh] using hs, hp, hlt, hend⟩

theorem project_exact_interval {l : WitnessLock} {a : Anchor} {r : Receipt}
    {bs : List Binding} {ref : Hanbali.SourceRef} (h : project l a r bs = some ref) :
    ref.sourceHash = l.sourceHash ∧ ref.sourceBytes = l.sourceBytes ∧
      ref.passageStart = r.passageStart ∧ ref.passageEnd = r.passageEnd ∧
      ref.passageHash = r.rawPassageHash := by
  rcases (project_iff l a r bs ref).mp h with ⟨hv, _, b, _, _, hr⟩
  rcases hv with ⟨_, _, _, _, _, _, _, _, _, _, hn, hh, _, _, _, _, _, _⟩
  rw [← hr]
  exact ⟨hh, hn, rfl, rfl, rfl⟩

theorem no_numeric_binding (l : WitnessLock) (a : Anchor) (r : Receipt) :
    project l a r [] = none := by
  simp [project, matchingBindings]

theorem invalid_receipt_no_projection (l : WitnessLock) (a : Anchor) (r : Receipt)
    (bs : List Binding) (h : ¬ Valid l a r) : project l a r bs = none := by
  simp [project, h]

theorem invalid_bindings_no_projection (l : WitnessLock) (a : Anchor) (r : Receipt)
    (bs : List Binding) (h : ¬ BindingTableOK bs) : project l a r bs = none := by
  simp [project, h]

theorem changed_anchor_no_projection (l : WitnessLock) (a : Anchor) (r : Receipt)
    (bs : List Binding) (h : r.anchor ≠ a) : project l a r bs = none := by
  apply invalid_receipt_no_projection
  intro hv
  exact h hv.2.2.2.2.2.2.2.2.1

#print axioms project_iff
#print axioms project_binding_member
#print axioms project_wellFormed
#print axioms project_exact_interval
#print axioms no_numeric_binding
#print axioms invalid_receipt_no_projection
#print axioms invalid_bindings_no_projection
#print axioms changed_anchor_no_projection

end Hanbali.CorpusBound
