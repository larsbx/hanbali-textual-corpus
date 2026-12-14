import copy
import hashlib
import json
import unittest

from canonical_registry import (build_index, _bound_source_ref, edition_key, git_blob,
                                project_pinned_source_ref, strict_json, summary)


class RegistryControls(unittest.TestCase):
    def setUp(self):
        self.source = b"synthetic primary source fixture"
        self.hash = hashlib.sha256(self.source).hexdigest()
        self.witness = {"id": "w1", "kind": "synthetic-provider", "edition": "fixture edition",
                        "url": "https://example.invalid/one"}
        self.registry = {"registry_version": "1",
                         "works": [{"id": "work1", "rights": "fixture-only",
                                    "witnesses": [copy.deepcopy(self.witness)]},
                                   {"id": "work2", "rights": "fixture-only",
                                    "witnesses": [copy.deepcopy(self.witness)]}]}
        self.lock = {"witnesses": {"w1": {"witness": "w1", "url": self.witness["url"],
                                         "bytes": len(self.source), "sha256": self.hash}}}

    def index(self):
        rb, lb = json.dumps(self.registry).encode(), json.dumps(self.lock).encode()
        return build_index(rb, lb, {"revision": "a"*40, "registryBlob": git_blob(rb),
                                    "lockBlob": git_blob(lb)})

    def record(self):
        return {"schemaVersion": 1, "workId": "work1", "witnessId": "w1",
                "editionId": edition_key("work1", "w1", "fixture edition"), "locator": "fixture range",
                "sourceId": 17, "sourceHash": self.hash, "sourceBytes": len(self.source),
                "passageStart": 0, "passageEnd": 9,
                "passageHash": hashlib.sha256(self.source[:9]).hexdigest(),
                "kind": "transcription", "evidenceStatus": "unreviewed"}

    def binding(self):
        return {"sourceId": 17, "witnessId": "w1", "sourceHash": self.hash,
                "sourceBytes": len(self.source)}

    def test_shared_witness_preserves_both_work_links(self):
        index = self.index()
        self.assertEqual(index["counts"], {"works": 2, "workWitnessLinks": 2, "lockedWitnesses": 1,
                                           "sharedWitnesses": 1, "missingEditionDescriptors": 0})
        self.assertEqual(index["sharedWitnessLinks"], {"w1": ["work1", "work2"]})
        self.assertNotEqual(index["links"][0]["editionId"], index["links"][1]["editionId"])
        self.assertFalse(summary(index)["actualWitnessBytesFetched"])
        self.assertTrue(all(r["numericSourceId"] is None for r in index["links"]))

    def test_duplicate_link(self):
        self.registry["works"][0]["witnesses"].append(copy.deepcopy(self.witness))
        with self.assertRaises(ValueError):
            self.index()

    def test_duplicate_work(self):
        self.registry["works"].append(copy.deepcopy(self.registry["works"][0]))
        with self.assertRaises(ValueError):
            self.index()

    def test_conflicting_provider_on_shared_id(self):
        self.registry["works"][1]["witnesses"][0]["url"] += "/different"
        with self.assertRaises(ValueError):
            self.index()

    def test_missing_and_orphan_lock(self):
        original = copy.deepcopy(self.lock)
        self.lock["witnesses"].clear()
        with self.assertRaises(ValueError):
            self.index()
        self.lock = original
        self.lock["witnesses"]["orphan"] = dict(self.lock["witnesses"]["w1"], witness="orphan")
        with self.assertRaises(ValueError):
            self.index()

    def test_publication_stale(self):
        self.registry["works"][0]["witnesses"][0]["publication"] = {
            "sha256": "0"*64, "decision": "cache_only"}
        with self.assertRaises(ValueError):
            self.index()

    def test_malformed_lock(self):
        self.lock["witnesses"]["w1"]["bytes"] = True
        with self.assertRaises(ValueError):
            self.index()

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            strict_json(b'{"witnesses":{},"witnesses":{}}')

    def test_production_input_rejects_forged_pin(self):
        with self.assertRaises(ValueError):
            project_pinned_source_ref(json.dumps(self.registry).encode(), json.dumps(self.lock).encode(),
                                      self.record(), self.source, [self.binding()])

    def test_exact_provisional_projection(self):
        # Synthetic byte fixtures exercise the adapter but do not represent corpus witnesses.
        out = _bound_source_ref(self.index(), self.record(), self.source, [self.binding()])
        self.assertEqual(out["sourceRef"]["sourceId"], 17)
        self.assertEqual(bytes(out["sourceRef"]["sourceHash"]).hex(), self.hash)
        self.assertEqual(out["evidenceStatus"], "unreviewed")
        self.assertFalse(out["bindingAuthenticated"])
        self.assertFalse(out["historicalSourceAuthenticated"])

    def test_missing_edition_is_unresolved(self):
        del self.registry["works"][0]["witnesses"][0]["edition"]
        index = self.index()
        self.assertEqual(index["counts"]["missingEditionDescriptors"], 1)
        with self.assertRaises(ValueError):
            _bound_source_ref(index, self.record(), self.source, [self.binding()])

    def test_wrong_work_edition_same_bytes(self):
        for change in ({"workId": "work2"}, {"workId": "not-a-work"},
                       {"editionId": "other-edition"}, {"witnessId": "other-witness"}):
            with self.assertRaises(ValueError):
                _bound_source_ref(self.index(), dict(self.record(), **change), self.source, [self.binding()])

    def test_lock_mismatch_even_for_self_consistent_bytes(self):
        changed = self.source[:-1] + b"x"
        record = dict(self.record(), sourceHash=hashlib.sha256(changed).hexdigest())
        with self.assertRaises(ValueError):
            _bound_source_ref(self.index(), record, changed, [self.binding()])

    def test_numeric_binding_fail_closed(self):
        for bindings in ([], [dict(self.binding(), sourceId=18)],
                         [dict(self.binding(), sourceId=True)], [dict(self.binding(), sourceHash="0"*64)],
                         [self.binding(), dict(self.binding(), sourceId=18)],
                         [self.binding(), self.binding()]):
            with self.assertRaises(ValueError):
                _bound_source_ref(self.index(), self.record(), self.source, bindings)

    def test_no_attestation_or_synthetic_projection(self):
        for change in ({"kind": "synthetic"}, {"evidenceStatus": "attested"}, {"evidenceStatus": "contested"}):
            with self.assertRaises(ValueError):
                _bound_source_ref(self.index(), dict(self.record(), **change), self.source, [self.binding()])


if __name__ == "__main__":
    unittest.main()
