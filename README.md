# Hanbali textual corpus

A versioned corpus of **reviewable source witnesses**, not an automatically generated book of rulings.

The initial implementation defines a passage-selection witness record and an exact source/passage SHA-256 preflight validator. The executable fixture is entirely synthetic; no sentence is represented as a primary Hanbali source.

The [canonical registry-lock adapter](docs/canonical-registry.md) now checks the exact upstream metadata blobs, preserves all work/witness links, and exposes a provisional, byte- and registry-bound IDA source-reference projection. Its [pinned replay summary](evidence/canonical-index-summary.json) records identity and gaps without claiming historical authentication.

## Boundary

- A passage selection references existing work and witness IDs, specific edition, edition locator, exact source hash, half-open byte offsets and passage hash. It projects into the existing IDA `SourceRef` aliased by the shared kernel, subject to independent registry binding.
- Evidence status is distinct from byte identity: a matching digest does not make a witness attested, authentic or correctly interpreted.
- Attribution, transcription, translation and interpretation must be separately reviewed. Candidate rulings reference a source record rather than treating an excerpt as a ruling.
- Retain contested or rejected records with audit history. Never infer a stronger review state from a valid hash.
- Do not ingest or redistribute editions until their rights and source metadata are checked.

## Existing corpus and source acquisition queue (unverified)

Start from the pinned upstream [registry](https://github.com/larsbx/usul-al-fiqh-deontic-circuits/blob/6df5be0b5d12bd36a0696a9052fc90b9b08e28e9/corpus/registry.json) and [lock](https://github.com/larsbx/usul-al-fiqh-deontic-circuits/blob/6df5be0b5d12bd36a0696a9052fc90b9b08e28e9/corpus/lock.json); extend, never silently replace existing work/witness identities. Begin with edition-specific witness selection for al-Burhaniyyah and al-'Adhb al-Fa'id (inheritance); Rawdat al-Nazir and al-Muswaddah (usul); Ibn Rajab's al-Qawa'id and Sharh 'Ilal al-Tirmidhi; al-Mardawi's al-Insaf; al-Hajjawi's al-Iqna' and Ibn al-Najjar's Muntaha al-Iradat; Ibn Taymiyyah's al-Radd 'ala al-Mantiqiyyin. Titles are discovery targets, not citations or verified editions. Each requires bibliographic verification and reviewed locators before any legal claim may depend on it.

## Reproduce

```sh
python -m unittest discover -s tests -v
```

See [witness contract](docs/witness-contract.md), [obligations](docs/obligations.md), and [shared kernel](https://github.com/larsbx/hanbali-formal-kernel/tree/e3ab076964f3ce3f98ce5a7fe93c9cf5b276e09e).

## Canonical upstream

The [existing IDA implementation](https://github.com/larsbx/usul-al-fiqh-deontic-circuits/tree/6df5be0b5d12bd36a0696a9052fc90b9b08e28e9) is pinned in [upstream-lock.json](upstream-lock.json) at `6df5be0b5d12bd36a0696a9052fc90b9b08e28e9` (Lean 4.34.1). It already includes question-indexed judgments, source/derivation records, registry admission and Hadith modules. This repository adds a distinct research contract; it does not duplicate those definitions or claim independent Lean verification.
