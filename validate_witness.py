"""Exact source and passage byte preflight, not authority or authenticity."""
import hashlib

_FIELDS = {"schemaVersion", "workId", "editionId", "witnessId", "locator",
           "sourceId", "sourceHash", "sourceBytes", "passageStart", "passageEnd",
           "passageHash", "kind", "evidenceStatus"}
_STATUS = {"unreviewed", "attested", "contested", "rejected"}

def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()

def validate_witness(record: dict, source: bytes) -> None:
    if not isinstance(record, dict) or set(record) != _FIELDS:
        raise ValueError("wrong witness fields")
    if type(record["schemaVersion"]) is not int or record["schemaVersion"] != 1:
        raise ValueError("unsupported schema version")
    for key in ("workId", "editionId", "witnessId", "locator"):
        if not isinstance(record[key], str) or not record[key].strip():
            raise ValueError("empty identity or locator: " + key)
    for key in ("sourceId", "sourceBytes", "passageStart", "passageEnd"):
        if type(record[key]) is not int or record[key] < 0:
            raise ValueError("not a natural: " + key)
    if type(source) is not bytes or len(source) != record["sourceBytes"]:
        raise ValueError("byte length mismatch")
    start, end = record["passageStart"], record["passageEnd"]
    if not start < end <= len(source):
        raise ValueError("invalid half-open passage byte interval")
    if record["sourceHash"] != digest(source):
        raise ValueError("source hash mismatch")
    if record["passageHash"] != digest(source[start:end]):
        raise ValueError("passage hash mismatch")
    if record["kind"] not in ("transcription", "translation", "quotation", "synthetic"):
        raise ValueError("invalid witness kind")
    if not isinstance(record["evidenceStatus"], str) or record["evidenceStatus"] not in _STATUS:
        raise ValueError("invalid evidence status")
    if record["kind"] == "synthetic" and record["evidenceStatus"] != "unreviewed":
        raise ValueError("synthetic witness cannot be promoted")

def source_ref(record: dict, source: bytes) -> dict:
    """Project exact IDA SourceRef field names; registry binding remains external."""
    validate_witness(record, source)
    ref = {key: record[key] for key in ("sourceId", "sourceBytes", "passageStart", "passageEnd")}
    for key in ("sourceHash", "passageHash"):
        ref[key] = list(bytes.fromhex(record[key]))
    return ref
