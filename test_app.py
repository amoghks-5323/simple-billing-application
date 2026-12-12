import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import json
from app import totals, connect, save, export

class BillingTests(unittest.TestCase):
    def test_rates(self):
        result = totals([("Notebook", 2, "100.00")], "10", "18")
        self.assertEqual(str(result[-1]), "212.40")

    def test_rounding(self):
        self.assertEqual(str(totals([("Pen", 1, "1.05")], "0", "10")[-1]), "1.16")

    def test_invalid(self):
        for rate in ("-1", "101", "NaN"):
            with self.assertRaises(ValueError):
                totals([], rate, "0")

    def test_history_and_pdf(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            db = connect(path / "test.db")
            bill = ["Sample", "", "2026-12-12", [["A & B", 2, "50.00"]]*90, "0", "0"]
            self.assertEqual(save(db, bill), 1)
            self.assertEqual(save(db, bill), 2)
            db.close()
            db = connect(path / "test.db")
            saved = json.loads(db.execute("SELECT data FROM bills WHERE id=1").fetchone()[0])
            db.close()
            self.assertEqual(saved, bill)
            file = path / "test.pdf"
            export(file, 1, saved)
            self.assertGreater(file.read_bytes().count(b"/Type /Page\n"), 1)
