import unittest
from engine import rank, next_question, learn, decision
from api import CATALOG,DISHES
class EngineTest(unittest.TestCase):
    def test_first_question(self):self.assertEqual(next_question(CATALOG,{})["key"],"mood")
    def test_skip(self):
        self.assertEqual(next_question(CATALOG,{"mood":None})["key"],"mode")
    def test_time(self):
        self.assertTrue(all(d["minutes"]<=15 for d in rank(CATALOG,{"mode":"cook","max_minutes":15})))
    def test_hard_exclusion_alias(self):
        rows=rank(CATALOG,{},{"exclude":["грибы","рыба","сыр"]})
        self.assertTrue(rows)
        for d in rows:self.assertFalse(set(d["ingredients"])&{"шампиньоны","лосось","треска","сыр","пармезан","фета","моцарелла"})
    def test_pantry(self):
        rows=rank(CATALOG,{"mode":"cook","pantry":["помидоры","макароны","чеснок","оливковое масло"]})
        self.assertEqual(rows[0]["id"],"tomato-pasta")
        self.assertEqual(rows[0]["missing"],[])
    def test_feedback(self):
        profile=learn({},DISHES['burger'],"liked")
        self.assertGreater(profile["weights"]["protein:мясо"],0)
        for _ in range(99):profile=learn(profile,DISHES['burger'],"liked")
        self.assertLessEqual(profile["weights"]["protein:мясо"],2)
    def test_delivery_not_cook_time(self):
        self.assertEqual(len(rank(CATALOG,{"mode":"delivery","max_minutes":5})),len(CATALOG))
    def test_finish(self):self.assertIsNone(decision(CATALOG,{"finish":True}, {})["question"])
    def test_reject(self):self.assertNotIn("burger",[d["id"] for d in rank(CATALOG,{"rejected":["burger"]})])
