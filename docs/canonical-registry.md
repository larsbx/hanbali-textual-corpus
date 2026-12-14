# Canonical registry-lock identity adapter

This implements the first machine-only increment of [HB-F02](https://github.com/larsbx/hanbali-textual-corpus/issues/1). It does not create a parallel corpus registry, historical authenticity claims, or numeric IDA source admission.

## Exact source and result

Pin: upstream Usul–Fiqh–Deontic Circuits
`6df5be0b5d12bd36a0696a9052fc90b9b08e28e9`.
The two exact JSON Git objects are retrieved at that revision and their bytes
reproduce Git blob identities and SHA-256 digests in the
[summary](../evidence/canonical-index-summary.json). Local replay used the
retrieved bytes, not a rebuilt or normalized copy; hosted replay additionally
requires the actual checked-out Git revision before reproducing the index.

| Indexed object | Count |
|---|---:|
| Works | 138 |
| Work/witness membership links | 147 |
| Unique locked witnesses | 146 |
| Shared witness IDs | 1 |
| Links with missing edition descriptor | 6 |

The shared ID is `openiti-majmufatawa-shamela7289`, linked to both
`ibn_taymiyya.majmu_fatawa` and `ibn_taymiyya.risala_maana_al_qiyas`.
Both membership links are retained. The identical locked byte source does not
establish that the two work identities coincide or that either attribution
is authenticated. Missing edition descriptors remain unresolved and cannot
produce an edition-bound provisional reference. The six affected links are
enumerated in the summary.

## Adapter semantics

1. Reject mismatched input blobs, duplicate JSON keys, duplicate work IDs
   or duplicate links, unlocked/orphan witness IDs, inconsistent provider
   descriptors on a shared ID, mismatching direct URLs and stale
   digest-linked publication dispositions.
2. The upstream registry has edition *labels*, not a canonical
   separate edition ID field. For a nonempty label derive an opaque
   descriptor key from the exact tuple (work ID, witness ID, edition label).
   This key is local to this adapter, not a new bibliographic identity or
   authentication. Distinct work links to the same witness retain distinct keys.
3. Index source byte count and digest from the lock. Preserve the work-level
   rights label and any existing witness publication disposition; do not
   infer redistribution permission. The index contains no raw witness bytes.
4. A candidate passage projection requires the exact work/witness membership,
   the derived edition descriptor key, independently supplied raw bytes
   matching the upstream lock, exact passage byte offsets/hash, and a
   separately supplied one-to-one numeric source-ID-to-witness lock map.
   The production entry `project_pinned_source_ref` rechecks the canonical
   input blobs on every call. It returns the existing six-field IDA SourceRef
   and explicit `unreviewed` and unauthenticated labels. No numeric IDs
   are minted by this adapter and no binding is asserted for any actual witness.
5. Malformed, conflicting, incomplete or unbound inputs cannot pass this
   provisional projection; retain unresolved work in the Alpha docket.
   The previous unconstrained byte preflight remains available with its
   original explicitly unbound semantics.

For pre-Alpha integration, a machine-checked index is a partial source-input
artifact. No primary witness bytes were retrieved in this iteration, no source
rights were newly adjudicated, and no numeric IDA map or reviewed locator was
supplied. Accordingly no real passage projection or legal conclusion is
claimed. The synthetic projection control is exclusively a fixture.

## Reproduction

After checking out the exact canonical upstream revision into a separate
directory (read-only), execute:

```sh
python3 -m unittest discover -s tests -v
python3 canonical_registry.py --upstream /path/to/pinned/upstream \
  --out build/corpus-index --check-summary evidence/canonical-index-summary.json
```

The 23 local unit controls include eight existing byte-preflight tests and
15 new join/projection tests. CI independently checks the real upstream
checkout, recomputes the pinned summary and emits only the generated metadata
index. Actual permitted witness acquisition and byte verification, passage
selection and explicit numeric binding remain subsequent automated steps.
Historical/source and product authentication remain with the single
[Alpha gate](https://github.com/larsbx/hanbali-formalization/issues/2).

## Coordinator worker handoff

The [worker reports](../evidence/worker-reports.json) are explicitly **partial**
acquisition and metadata-extraction artifacts. [Acquisition evidence](../evidence/worker-acquire.json)
records the actual connector retrieval and independent Git blob/byte checks.
The [handoff replay](../evidence/worker-handoff-replay.json) records execution
against exact coordinator revision `3fd68437ab4e3c06fb099c4644f90592c5c0ede4`,
including matching plan and packet digests: the corpus model job becomes ready
for provisional work; no release is authorized. The worker revision descriptor
points to the code-and-index evidence commit, not the later record-only handoff
commit. These reports do not claim the coordinator's independent hosted acquisition
worker ran. If a successor uses a different acquisition receipt, the extraction
receipt must be replayed/reconciled against that exact prerequisite instead of
silently combining alternatives.
