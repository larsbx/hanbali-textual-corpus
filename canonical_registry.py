"""Canonical corpus identity join, not historical authentication or authority.

Exact pinned registry/lock Git blobs are verified before indexing. Work/witness
membership is many-to-many, while the lock is keyed by witness ID. A derived
edition descriptor key names ONLY an exact registry link and its edition label.
No canonical bibliographic identifier or numeric IDA source authority is minted.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

from validate_witness import source_ref, validate_witness

ROOT = Path(__file__).resolve().parent
HEX40 = re.compile(r"[0-9a-f]{40}")
HEX64 = re.compile(r"[0-9a-f]{64}")
CANONICAL = {
    "revision": "6df5be0b5d12bd36a0696a9052fc90b9b08e28e9",
    "registryBlob": "3fbc26479d52d7c7b3663fbd0e03e0db1201c767",
    "lockBlob": "c0d8b4bc66303d2523c00e46df217284683023a7",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def canonical_bytes(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def strict_json(data):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            require(key not in out, f"Duplicate JSON key: {key}")
            out[key] = value
        return out
    return json.loads(data, object_pairs_hook=unique)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def edition_key(work_id, witness_id, label):
    if not nonempty(label):
        return None
    return "registry-edition-v1:" + sha256(canonical_bytes([work_id, witness_id, label]))


def build_index(registry_bytes, lock_bytes, pin=CANONICAL):
    # Locally supplied fixtures may use their own explicitly labelled pins.
    # The production entry point always uses CANONICAL.
    require(HEX40.fullmatch(pin["revision"]), "Malformed revision descriptor")
    require(git_blob(registry_bytes) == pin["registryBlob"], "Registry Git blob mismatch")
    require(git_blob(lock_bytes) == pin["lockBlob"], "Lock Git blob mismatch")
    registry, locked = strict_json(registry_bytes), strict_json(lock_bytes)
    require(registry["registry_version"] == "1", "Unsupported upstream registry version")
    locks = locked["witnesses"]
    require(isinstance(locks, dict), "Invalid witness lock table")
    for key, value in locks.items():
        require(nonempty(key) and value["witness"] == key, f"Lock identity mismatch: {key}")
        require(type(value["bytes"]) is int and value["bytes"] > 0, f"Invalid locked bytes: {key}")
        require(isinstance(value["sha256"], str) and HEX64.fullmatch(value["sha256"]),
                f"Invalid lock digest: {key}")
        require(nonempty(value["url"]), f"Missing lock source locator: {key}")
    works_seen, links_seen, witness_descriptors = set(), set(), {}
    rows = []
    for work in registry["works"]:
        work_id = work["id"]
        require(nonempty(work_id) and work_id not in works_seen, f"Duplicate or empty work: {work_id}")
        works_seen.add(work_id)
        require(nonempty(work["rights"]), f"Missing work-level rights label: {work_id}")
        for witness in work["witnesses"]:
            witness_id = witness["id"]
            key = (work_id, witness_id)
            require(nonempty(witness_id) and key not in links_seen, f"Duplicate work/witness link: {key}")
            links_seen.add(key)
            require(witness_id in locks, f"Unregistered lock witness: {key}")
            entry = locks[witness_id]
            # Shared IDs can link several works, but may not disguise different provider objects.
            descriptor = {k: witness[k] for k in ("kind", "url", "repo", "commit", "path", "book_id",
                                                  "item", "file", "format") if k in witness}
            require(nonempty(descriptor.get("kind")), f"Missing witness kind: {key}")
            require(witness_descriptors.setdefault(witness_id, descriptor) == descriptor,
                    f"Conflicting provider descriptor for shared witness: {witness_id}")
            if "url" in witness:
                require(witness["url"] == entry["url"], f"Registry/lock URL mismatch: {key}")
            publication = witness.get("publication")
            if publication is not None:
                require(publication.get("sha256") == entry["sha256"], f"Stale publication disposition: {key}")
                require(nonempty(publication.get("decision")), f"Missing publication disposition: {key}")
            edition = witness.get("edition")
            require(edition is None or nonempty(edition), f"Invalid edition descriptor: {key}")
            rows.append({
                "workId": work_id, "witnessId": witness_id, "editionDescriptor": edition,
                "editionId": edition_key(work_id, witness_id, edition),
                "editionStatus": "descriptor-present-unreviewed" if edition is not None else "missing",
                "sourceHash": entry["sha256"], "sourceBytes": entry["bytes"],
                "workRightsLabel": work["rights"],
                "publicationDisposition": publication["decision"] if publication is not None else None,
                "redistributionAuthorization": "not-evaluated",
                "evidenceStatus": "unreviewed",
                "numericSourceId": None,
                "witnessBytesVerified": False,
            })
    require(set(witness_descriptors) == set(locks), "Orphan lock witness")
    rows.sort(key=lambda r: (r["workId"], r["witnessId"]))
    aliases = {k: sorted(r["workId"] for r in rows if r["witnessId"] == k)
               for k in sorted(locks)}
    shared = {k: v for k, v in aliases.items() if len(v) > 1}
    return {
        "schemaVersion": 1,
        "revisionDescriptor": pin["revision"],
        "inputIdentity": {
            "registry": {"gitBlob": pin["registryBlob"], "sha256": sha256(registry_bytes)},
            "lock": {"gitBlob": pin["lockBlob"], "sha256": sha256(lock_bytes)},
        },
        "counts": {
            "works": len(works_seen), "workWitnessLinks": len(rows), "lockedWitnesses": len(locks),
            "sharedWitnesses": len(shared), "missingEditionDescriptors": sum(r["editionId"] is None for r in rows),
        },
        "sharedWitnessLinks": shared,
        "links": rows,
        "scope": "registry-lock-metadata-only; no raw witness bytes, numeric binding or historical attestation",
    }


def _bound_source_ref(index, record, source, bindings):
    """Check an unreviewed witness's canonical link, exact locked bytes and explicit numeric map.

    The caller must supply the map; even a consistent map is not an authenticated
    authority or an admission certificate. Missing edition descriptors and
    synthetic witnesses cannot be projected by this canonical adapter.
    """
    validate_witness(record, source)
    require(record["kind"] != "synthetic" and record["evidenceStatus"] == "unreviewed",
            "Canonical provisional adapter cannot assert attestation or use synthetic source")
    key = (record["workId"], record["witnessId"])
    matches = [r for r in index["links"] if (r["workId"], r["witnessId"]) == key]
    require(len(matches) == 1, "Unknown or ambiguous work/witness link")
    row = matches[0]
    require(row["editionId"] is not None and record["editionId"] == row["editionId"],
            "Missing or mismatched canonical edition descriptor")
    require(record["sourceBytes"] == row["sourceBytes"] and record["sourceHash"] == row["sourceHash"],
            "Selected witness bytes differ from lock")
    lock_by_witness = {}
    for link in index["links"]:
        pair = (link["sourceHash"], link["sourceBytes"])
        require(lock_by_witness.setdefault(link["witnessId"], pair) == pair, "Inconsistent index lock")
    by_id, seen_witness = {}, set()
    for entry in bindings:
        require(set(entry) == {"sourceId", "witnessId", "sourceHash", "sourceBytes"},
                "Invalid numeric map fields")
        sid, wid = entry["sourceId"], entry["witnessId"]
        require(type(sid) is int and sid >= 0 and sid not in by_id, "Duplicate or invalid numeric ID")
        require(wid not in seen_witness and wid in lock_by_witness, "Duplicate or unknown bound witness")
        require(type(entry["sourceBytes"]) is int and
                (entry["sourceHash"], entry["sourceBytes"]) == lock_by_witness[wid],
                "Numeric binding disagrees with lock")
        by_id[sid] = wid
        seen_witness.add(wid)
    require(by_id.get(record["sourceId"]) == record["witnessId"], "Missing or unrelated numeric binding")
    return {"sourceRef": source_ref(record, source), "evidenceStatus": "unreviewed",
            "bindingAuthenticated": False, "historicalSourceAuthenticated": False,
            "workId": key[0], "witnessId": key[1], "editionId": row["editionId"]}


def project_pinned_source_ref(registry_bytes, lock_bytes, record, source, bindings):
    """Production entry: recheck exact canonical bytes before the provisional projection."""
    return _bound_source_ref(build_index(registry_bytes, lock_bytes), record, source, bindings)


def summary(index):
    return {k: index[k] for k in ("schemaVersion", "revisionDescriptor", "inputIdentity", "counts",
                                 "sharedWitnessLinks", "scope")} | {
        "indexSha256": sha256(canonical_bytes(index)),
        "missingEditionLinks": [{"workId": r["workId"], "witnessId": r["witnessId"]}
                                for r in index["links"] if r["editionId"] is None],
        "historicalAuthenticationPerformed": False,
        "actualWitnessBytesFetched": False,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", type=Path, required=True, help="directory containing the pinned corpus files")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--check-summary", type=Path)
    args = parser.parse_args()
    pin = json.loads((ROOT / "upstream-lock.json").read_text())["canonicalIDA"]
    require(pin["revision"] == CANONICAL["revision"], "Upstream lock revision differs from exact index pin")
    index = build_index((args.upstream / pin["corpusRegistry"]).read_bytes(),
                        (args.upstream / pin["corpusLock"]).read_bytes())
    result = summary(index)
    if args.check_summary:
        require(strict_json(args.check_summary.read_bytes()) == result, "Pinned index summary differs")
    args.out.mkdir(parents=True, exist_ok=True)
    for name, obj in (("canonical-index.json", index), ("canonical-index-summary.json", result)):
        (args.out / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(result["counts"], sort_keys=True))
    print("Metadata identity only; no historical witness bytes or authentication verified")


if __name__ == "__main__":
    main()
