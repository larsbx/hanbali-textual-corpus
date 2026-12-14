# Locked witness byte trace and native conditional SourceRef projection

This increment advances HB-F02 from a metadata-only index to exact source-byte
and record replay. It is independent of the pending canonical-registry PR #2:
both derive their identities from the same canonical upstream revision and
the same byte lock; this branch adds a separate workflow and files.

## Verified witness, bounded scope

The pinned canonical IDA corpus revision is
`6df5be0b5d12bd36a0696a9052fc90b9b08e28e9`. The selected historical work is
`ibn_qudama.umda`, witness `openiti-ibnqudama-umda-shamela11315`, edition
descriptor "Shamela 11315". The exact OpenITI provider revision is
`f1e38210b32fd0d043949ff6471e869d658c3b16`; the exact Git blob is
`d2bc64e68c219cbeb6e84ce259a034016ddfefa4`. Actual locally retrieved bytes
independently reproduce the existing locked length **277,959** and SHA-256
`46a47285cf2cf1796a675853df7c5d6d69de7084666064dba6b596cf4863cd84`.
This is byte identity, not historical attribution or newly evaluated rights
clearance. Under the existing registry's public-domain-work label and local
study policy, the raw bytes were processed transiently; no raw text, excerpts
or normalized chapter bodies are committed or uploaded.

The [summary](../evidence/corpus-byte-summary.json) pins the exact registry,
lock, reference, record file, and canonical QA and abwab segmenter code.
The six input Git objects were checked before the real pinned upstream
segmenter executed.

| Verified machine result | Count |
|---|---:|
| Canonical chapter records whose normalized digests replayed | 207 |
| Nonempty nonoverlapping raw bounding intervals | 207 |
| Candidate act kinds | 34 |
| Existing candidate-to-record links retained | 44 |
| Distinct candidate-linked range receipts | 35 |
| Records without pagination (retained unresolved) | 1 |
| Actual numeric-ID-bound IDA SourceRefs | 0 |

The [35 linked passage receipts](../evidence/linked-passage-receipts.json)
contain concrete half-open byte ranges, raw SHA-256 values, normalized record
digests, source/record identifiers, and the 44 exact candidate links.
The remaining 172 record ranges are reproducible by the same worker and
retained in its generated metadata artifact. This additionally agrees with
all 44 earlier source-locus metadata joins in coordinator PR #3 at
`bd4495f6d2c60e9ac6ef728980ca1ee46da0c9ea` (local exact record, locator,
edition, page, and record-line-digest comparison). No new passage meaning
is inferred from that match.

## Raw range tracing

The pinned upstream QA cleaner removes page marks, prefixes, tags, milestones
and whitespace. The abwab segmenter identifies chapter boundaries, drops
navigation, and may merge bare headings. It computes each record SHA-256 over
the normalized chapter text. A normalized chapter hash is not a raw
`SourceRef.passageHash`.

The trace records UTF-8 start/end offsets on the original physical lines;
its cleaned tuples are compared to the actual canonical `qa._lines` and
`abwab._matn` outputs. Every actual canonical segment's ordered cleaned body
must have exactly one forward contiguous match in that trace. Its canonical
record ID, locator, heading, path, rank, page span and normalized hash must
all reproduce the existing chapter record. The raw interval is the bounding
range from the first contributing physical line's start through the last
contributing line's end (excluding that line's newline). It can contain raw
markup or skipped material between contributing lines; it is expressly not
a claim that the raw slice equals the normalized text. The actual raw slice
hash is recomputed, UTF-8 checked, and retained separately. Ambiguous
matches, inconsistent record identity, changed bytes and invalid/overlapping
ranges fail closed.

All 207 normalized digests and raw intervals replayed; all 44 catalogue
source loci join back to the 35 exact range receipts. One unpaginated
chapter remains unpaginated. Methodological page-only loci from the other
two works are outside this one-witness proof.

## Native conditional projection

`CorpusBoundProof.lean` uses the existing `Hanbali.SourceRef` alias for
`Usul.IDA.Judgment.SourceRef`. It checks exact witness and edition identity,
record anchor, raw source digest and byte length, normalized-record receipt
identity, raw-passage digest shape and interval bounds. Its independent
numeric binding table must be well formed, unique by ID and witness, and
contain exactly one matching lock. The projection issues no numeric source
identifier; it can only copy an explicitly supplied binding's ID.

Eight kernel-checked theorems prove the exact projection contract, binding
membership, SourceRef well-formedness, exact preservation of raw interval and
source/passage hash, and failure for empty or invalid binding tables, invalid
receipts and changed anchors. None computes SHA-256 in Lean or proves a
cryptographic injectivity claim; the host hashes the actual raw bytes and
the native consumer checks the supplied exact descriptors.

The actual generated Lean replay checks validity for all 207 byte receipts
and verifies that **all 207 fail to project with the empty real numeric
binding table**. These are 414 executable guards, distinct from the eight
theorems. Fifteen synthetic guards exercise positive binding and offset
checks, stale/foreign identity, altered digest, malformed interval and
duplicate/absent binding; they do not assign any numeric ID to this real
witness. Fourteen independent host tests exercise exact byte locks,
normalized-vs-raw digest distinction, source/record/locus mutations,
unlinked/missing pagination, output limitations and axiom receipt attacks.

Only a conditional structural `SourceRef` projection is proved. Actual
source registry authentication, numeric binding authority, doctrinal
interpretation, and upstream admission remain separate obligations.
No legal conclusion, public Alpha release, or human scholarly endorsement
is produced.

## Reproduction

Obtain the exact pinned IDA checkout and exact OpenITI public provider
object in permitted transient local storage; verify the existing lock.
CI independently downloads only this one exact locked witness to the
runner's temporary directory and removes it. It uploads only metadata and
native proof evidence.

```sh
UPSTREAM_CHECKOUT=/path/to/ida LOCKED_WITNESS=/path/to/temporary/witness \
  python3 -m unittest discover -s proof_tests -v
python3 scripts/replay_locked_witness.py --upstream /path/to/ida \
  --witness /path/to/temporary/witness --out build/corpus-byte-proof \
  --check-summary evidence/corpus-byte-summary.json \
  --check-linked evidence/linked-passage-receipts.json
python3 scripts/generate_corpus_proof.py --receipts build/corpus-byte-proof/corpus-byte-receipts.json \
  --summary evidence/corpus-byte-summary.json --out build/corpus-byte-proof/HanbaliCorpusByteReplay.lean
lake build
lake env lean -DwarningAsError=true build/corpus-byte-proof/HanbaliCorpusByteReplay.lean > build/corpus-byte-proof/lean-replay.log
python3 scripts/audit_corpus_proof.py --check-pins build/corpus-byte-proof/lean-replay.log
```

Local replay used the exact retrieved witness and pinned source copies with
Lean 4.34.1; hosted cold Git dependency and exact-witness acquisition replay
is a separate acceptance gate. Final authentication remains at
[Alpha](https://github.com/larsbx/hanbali-formalization/issues/2).

## Independent shared-kernel cold replay

The [fresh local cold-kernel receipt](../evidence/shared-kernel-cold-replay.json)
records exact source/package Git objects for the 13-module upstream import
closure and both kernel source files, plus the exact current verifier files.
The first run could not write build artifacts because the workspace volume
was full. A clean retry in private temporary storage succeeded (19 Lake
jobs), the 16 closed synthetic controls compiled, and 14 named endpoints
were strictly replayed and audited. The raw [endpoint log](../evidence/shared-kernel-strict-replay.log)
is retained. The corpus-bound generated replay also passed against that
freshly built kernel.

This used a local Lake path substitution to independently checked source
blobs, not the remote dependency checkout. The queued hosted workflow in
kernel PR #1 is still the remote acceptance gate; this evidence does not
modify that PR or imply that actual coverage/authority has been established.

## Coordinated worker handoff

The [partial worker reports](../evidence/corpus-kernel-worker-reports.json)
record five kernel tasks (seed acquisition, interface extraction, conditional
model, local proof and local replay) and two corpus tasks (native proof and
local replay). The [combined receipt](../evidence/corpus-kernel-worker-handoff.json)
replays 21 partial artifacts from the exact coordinator plan and five report
bundles, verifying artifact and predecessor digests without changing the
earlier corpus/ontology/inference/join receipts. Corpus, kernel and inference
integration jobs are provisionally runnable. Hosted CI remains an independent
acceptance gate, not superseded by the partial artifacts. Kernel coverage and
source authority remain open; no source attestation, actual judgment or
release authorization.


## Prospective-base refresh

Canonical registry PR #2 merged to `main` at
`d26a64daf2a7ce7efc4e078c79bbb78cb337f8b6` after this branch's original
hosted proof runs (`49205891233` and `49205891370`). This evidence-only
note triggers a fresh pull-request prospective-merge replay against that exact
current base. It changes no source bytes, receipt, model, theorem, admission,
authority, or release claim.
