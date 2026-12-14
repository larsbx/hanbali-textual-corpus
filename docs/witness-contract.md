# Witness contract v0.1

Reuse the existing [work and witness registry](https://github.com/larsbx/usul-al-fiqh-deontic-circuits/blob/6df5be0b5d12bd36a0696a9052fc90b9b08e28e9/corpus/registry.json) and [byte lock](https://github.com/larsbx/usul-al-fiqh-deontic-circuits/blob/6df5be0b5d12bd36a0696a9052fc90b9b08e28e9/corpus/lock.json), including existing work IDs, edition/provider information, witness IDs, linkage, rights and caching policies. Do not mint a parallel registry for existing records.

A new **passage selection** JSON witness object references that data and carries the exact IDA source reference:

| Field | Meaning |
|---|---|
| schemaVersion | Integer 1 |
| workId | Existing corpus work identifier |
| editionId | Specific edition identity |
| witnessId | Existing corpus witness identifier |
| locator | Edition-specific locator, ideally volume/page and passage |
| sourceId | Numeric IDA source ID, externally bound to the existing corpus witness |
| sourceBytes | Raw byte count of the locked source witness |
| sourceHash | Lowercase 64-hex SHA-256 of the entire witness |
| passageStart / passageEnd | Half-open byte offsets in the raw witness |
| passageHash | Lowercase SHA-256 of the exact selected bytes |
| kind | transcription, translation, quotation, or synthetic |
| evidenceStatus | unreviewed, attested, contested, or rejected |

The preflight takes the record and raw source bytes. It validates length, SHA-256 digests, and half-open byte range without whitespace/Unicode normalization. It projects the exact six fields of the upstream Lean `Usul.IDA.Judgment.SourceRef`, converting hashes to lists of 32 integers. The upstream `WellFormed` checks the digest shape and range; this preflight actually recomputes hashes. Neither authenticates authority. A changed source or selected byte range requires fresh review.

**External obligations:** verify the corpus lock, work, locator, edition, provider and rights independently; authenticate permitted registry inputs; bind sourceId to witnessId through an explicit registry map; review attribution, transcription, translation and interpretation separately. Evidence status is a recorded assertion, not proof. Synthetic records must be unreviewed and excluded from any source-bound claim. A valid digest cannot promote a record. The numeric sourceId is not computed from the text or assumed to equal a string witness ID.

The [canonical registry-lock adapter](canonical-registry.md) adds a separate provisional registry- and numeric-map-bound projection. It does not authenticate the map, review sources, or certify admission. An authenticated registry binding, reviewed scope/profile, and IDA derivation/admission certificate remain separate from both preflights. No source bytes are copied or redistributed here.
