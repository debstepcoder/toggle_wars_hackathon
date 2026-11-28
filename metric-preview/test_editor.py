import sqlite3
import unittest

from editor import formulas, initialize, save_first


class EditorRules(unittest.TestCase):
    def test_order_and_identity_weights(self):
        self.assertEqual(formulas(((10,), (90, 90, 90), (), ())), (70, 25, 70))
        self.assertEqual(formulas(((10,), (90, 90, 90), (), (), ())), (70, 20, 56))
        self.assertEqual(formulas(((), ())), (None, 0, 0))

    def test_first_save_and_sequence(self):
        db = sqlite3.connect(":memory:")
        initialize(db)
        db.execute("INSERT INTO participants VALUES ('p','A')")
        db.commit()
        with self.assertRaises(ValueError):
            save_first(db, "p", 2, "shopper")
        self.assertTrue(save_first(db, "p", 1, "identity"))
        self.assertFalse(save_first(db, "p", 1, "order"))
        self.assertTrue(save_first(db, "p", 2, "shopper"))
        self.assertEqual(db.execute("SELECT task,choice,event FROM saves ORDER BY task").fetchall(),
                         [(1,"identity","aov_wrong"),(2,"shopper","revenue_correct")])
