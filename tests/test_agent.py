import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent import SAMPLE, Ledger, money, parse_receipt  # noqa: E402


class TestParse(unittest.TestCase):
    def test_sample_clean(self):
        r = parse_receipt(SAMPLE)
        self.assertEqual(r.merchant, "Warung Bu Sari")
        self.assertEqual(r.total, 66000)
        self.assertEqual(r.computed_total, 66000)
        self.assertEqual(r.problems(), [])
        self.assertEqual([i.category for i in r.items], ["food", "food", "food"])

    def test_total_mismatch_flagged(self):
        r = parse_receipt("Toko X\nKopi 1 x 8000 = 8000\nTotal 10000\nTunai 20000\nKembali 10000")
        self.assertTrue(any("Printed total" in p for p in r.problems()))

    def test_change_mismatch_flagged(self):
        r = parse_receipt("Toko X\nKopi 8000\nTotal 8000\nTunai 10000\nKembali 5000")
        self.assertTrue(any("Change should be" in p for p in r.problems()))

    def test_money_formats(self):
        self.assertEqual(money("15.000"), 15000)
        self.assertEqual(money("Rp15rb"), 15000)
        self.assertEqual(money("1,5jt"), 1500000)

    def test_ledger_persists_and_summarizes(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ledger.json"
            Ledger(path).add(parse_receipt(SAMPLE), source="a.txt")
            again = Ledger(path)
            s = again.summary()
            self.assertEqual(s["receipts"], 1)
            self.assertEqual(s["total_spent"], 66000)
            self.assertIn("Nasi Ayam", again.to_csv())


if __name__ == "__main__":
    unittest.main()
