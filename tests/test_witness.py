import unittest
from validate_witness import validate_witness, source_ref

class WitnessControls(unittest.TestCase):
    def setUp(self):
        self.source = b"abcdef"
        self.record = {
            "schemaVersion": 1, "workId": "synthetic-work-a",
            "editionId": "synthetic-edition-a", "witnessId": "synthetic-witness-a",
            "locator": "sample line 1", "sourceId": 17, "sourceBytes": 6,
            "passageStart": 0, "passageEnd": 3,
            "sourceHash": "bef57ec7f53a6d40beb640a780a639c83bc29ac8a9816f1fc6c5c6dcd93c4721",
            "passageHash": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            "kind": "synthetic", "evidenceStatus": "unreviewed"}

    def test_known_digests_and_reference_projection(self):
        validate_witness(self.record, self.source)
        ref = source_ref(self.record, self.source)
        self.assertEqual(bytes(ref["passageHash"]).hex(), self.record["passageHash"])
        self.assertEqual(len(ref["sourceHash"]), 32)
        self.assertEqual(set(ref), {"sourceId", "sourceBytes", "sourceHash",
                                    "passageStart", "passageEnd", "passageHash"})

    def test_source_change_inside_and_outside_passage(self):
        for changed in (b"abxdef", b"abcdex"):
            with self.assertRaises(ValueError):
                validate_witness(self.record, changed)

    def test_wrong_offsets_and_length(self):
        for changed in (dict(self.record, passageStart=1, passageEnd=4),
                        dict(self.record, sourceBytes=7), dict(self.record, passageEnd=7),
                        dict(self.record, passageEnd=0)):
            with self.assertRaises(ValueError):
                validate_witness(changed, self.source)

    def test_forged_attestation_of_synthetic(self):
        with self.assertRaises(ValueError):
            validate_witness(dict(self.record, evidenceStatus="attested"), self.source)

    def test_review_assertion_is_not_content_identity(self):
        a = dict(self.record, kind="transcription")
        b = dict(a, evidenceStatus="contested")
        self.assertEqual(source_ref(a, self.source), source_ref(b, self.source))

    def test_missing_locator_and_extra_field(self):
        for changed in (dict(self.record, locator=" "), dict(self.record, approval=True)):
            with self.assertRaises(ValueError):
                validate_witness(changed, self.source)

    def test_no_boolean_as_natural(self):
        for key in ("schemaVersion", "sourceId", "passageStart", "passageEnd", "sourceBytes"):
            with self.assertRaises(ValueError):
                validate_witness(dict(self.record, **{key: True}), self.source)

    def test_unbound_source_id_does_not_claim_authentication(self):
        changed = dict(self.record, sourceId=97)
        self.assertEqual(source_ref(changed, self.source)["sourceId"], 97)
