import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from audit_corpus_proof import audit, EXPECTED, MARKERS


class AuditControls(unittest.TestCase):
    def test_receipt_mutations(self):
        rows=[f"'{x}' depends on axioms: [propext, Quot.sound]" for x in sorted(EXPECTED)]
        good="\n".join(rows+list(MARKERS))
        audit(good)
        for bad in ("\n".join(rows[1:]+list(MARKERS)),good+"\n"+rows[0],
                    good.replace("propext","sorryAx"),good.replace("Quot.sound","Classical.choice"),
                    good.replace(MARKERS[0],""),good+"\n'Forged' does not depend on any axioms"):
            with self.assertRaises(ValueError):
                audit(bad)


if __name__=="__main__":
    unittest.main()
