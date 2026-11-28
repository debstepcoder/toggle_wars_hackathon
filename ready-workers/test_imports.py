import sqlite3
import unittest
from core import parse, convert, verified, on_time, prepare_queue, store_event, schema


class Rules(unittest.TestCase):
    def test_csv_and_independent_oracle(self):
        rows = parse("id,usd\na,1.25\nb,0.03\n")
        output = [convert(r, "cents") for r in rows]
        self.assertEqual(output, [["a",125],["b",3]])
        self.assertTrue(verified(rows, output))
        self.assertFalse(verified(rows, output[:1]))
        self.assertFalse(verified(rows, list(reversed(output))))
        self.assertFalse(verified(rows, [["a",125],["b",30]]))
        with self.assertRaises(ValueError):
            parse("id,usd\na,1.234\n")

    def test_expiry_and_bounds(self):
        self.assertTrue(on_time(1.0, 1.0))
        self.assertFalse(on_time(1.001, 1.0))
        self.assertEqual(prepare_queue([1]*8).qsize(), 8)
        with self.assertRaises(OverflowError):
            prepare_queue([1]*9)

    def test_duplicate_outcomes(self):
        db = sqlite3.connect(":memory:")
        schema(db)
        for _ in range(2):
            store_event(db, "batch", "batch_correct", {})
        self.assertEqual(db.execute("SELECT count(*) FROM outbox").fetchone()[0],1)
