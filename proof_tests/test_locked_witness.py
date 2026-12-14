import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from replay_locked_witness import (run,strict_json,load_inputs,verify_source,read_records,trace_units,
                                   join_loci,selected_receipts,sha,git_blob,REGISTRY,LOCK,REFERENCE,RECORDS,
                                   PROVIDER_BLOB,SOURCE_SHA,SOURCE_BYTES)


class LockedWitnessControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.upstream=Path(os.environ["UPSTREAM_CHECKOUT"])
        cls.path=Path(os.environ["LOCKED_WITNESS"])
        cls.raw=cls.path.read_bytes()
        cls.data,cls.identity,cls.qa,cls.abwab=load_inputs(cls.upstream)
        cls.registry=strict_json(cls.data[REGISTRY])
        cls.lock=strict_json(cls.data[LOCK])
        cls.reference=strict_json(cls.data[REFERENCE])
        cls.records=read_records(cls.data[RECORDS])
        cls.result=run(cls.upstream,cls.path)

    def test_exact_actual_source_byte_identity(self):
        self.assertEqual((len(self.raw),sha(self.raw),git_blob(self.raw)),(SOURCE_BYTES,SOURCE_SHA,PROVIDER_BLOB))

    def test_all_canonical_units_and_candidate_links(self):
        self.assertEqual(self.result["counts"],{"canonicalRecordDigestsReplayed":207,
             "rawBoundingIntervals":207,"candidateActions":34,"candidateLocusLinks":44,
             "distinctLinkedReceipts":35,"recordsWithoutPageSpan":1,"actualSourceRefs":0})
        self.assertFalse(self.result["releaseAuthorized"])

    def test_every_raw_bounding_range_rehashes_and_is_ordered(self):
        end=0
        for receipt in self.result["receipts"]:
            a,b=receipt["passageStart"],receipt["passageEnd"]
            self.assertTrue(end<=a<b<=len(self.raw))
            self.assertEqual(sha(self.raw[a:b]),receipt["rawPassageSha256"])
            self.raw[a:b].decode("utf-8")
            self.assertEqual(receipt["replayedNormalizedSha256"],receipt["normalizedRecordSha256"])
            end=b

    def test_normalized_digest_not_raw_passage_digest(self):
        self.assertTrue(any(r["normalizedRecordSha256"]!=r["rawPassageSha256"] for r in self.result["receipts"]))

    def test_no_primary_text_or_numeric_source_ref_exported(self):
        for row in self.result["receipts"]:
            self.assertIsNone(row["numericSourceId"])
            self.assertIsNone(row["sourceRef"])
            self.assertFalse(row["sourceRefEligible"])
            self.assertFalse(row["historicalAuthenticationPerformed"])
            self.assertNotIn("excerpt_ar",row)
            self.assertNotIn("text",row)

    def test_linked_receipt_inventory(self):
        linked=selected_receipts(self.result)
        self.assertEqual(len(linked["receipts"]),35)
        self.assertEqual(len(linked["candidateLinks"]),44)
        self.assertTrue(all(r["sourceRef"] is None for r in linked["receipts"]))
        self.assertFalse(linked["releaseAuthorized"])

    def test_unlinked_missing_page_span_retained(self):
        missing=[r for r in self.result["receipts"] if r["pageSpan"] is None]
        self.assertEqual(len(missing),1)
        self.assertNotIn(missing[0]["recordId"],{l["recordId"] for l in self.result["candidateLinks"]})

    def test_tampered_raw_bytes_rejected(self):
        for raw in (self.raw[:-1], bytes([self.raw[0]^1])+self.raw[1:]):
            with self.assertRaises(ValueError):
                verify_source(raw,self.registry,self.lock,self.reference)

    def test_changed_authority_or_lock_rejected(self):
        altered=copy.deepcopy(self.lock)
        altered["witnesses"][self.result["witnessLock"]["witnessId"]]["sha256"]="0"*64
        with self.assertRaises(ValueError):
            verify_source(self.raw,self.registry,altered,self.reference)

    def test_changed_record_digest_or_locator_rejected(self):
        for change in ({"sha256":"0"*64},{"locator":"src:wrong"},{"page_span":[1,1]}):
            rows=list(self.records); r,h=rows[0];rows[0]=(dict(r,**change),h)
            with self.assertRaises(ValueError):
                trace_units(self.raw,rows,self.qa,self.abwab,self.result["witnessLock"])

    def test_duplicate_record_rejected(self):
        with self.assertRaises(ValueError):
            read_records(self.data[RECORDS]+self.data[RECORDS])

    def test_changed_candidate_locus_rejected(self):
        ref=copy.deepcopy(self.reference)
        ref["proposals"][0]["source_loci"][0]["record_id"]="missing"
        with self.assertRaises(ValueError):
            join_loci(ref,self.result["receipts"])

    def test_changed_pinned_loader_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for path,raw in self.data.items():
                (p/path).parent.mkdir(parents=True,exist_ok=True);(p/path).write_bytes(raw)
            (p/"pipeline/usul_corpus/qa.py").write_bytes(self.data["pipeline/usul_corpus/qa.py"]+b"\n")
            with self.assertRaises(ValueError):
                load_inputs(p)


if __name__=="__main__":
    unittest.main()
