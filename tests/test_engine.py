import unittest
from engine import recommend, next_question
class EngineTest(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(id=1,mood='light',minutes=10,ingredients=['egg']),dict(id=2,mood='heavy',minutes=40,ingredients=['meat'])]
    def test_exclusion(self):
        self.assertEqual([r['id'] for r in recommend(self.rows,{'exclude':['egg']})],[2])
    def test_time(self):
        self.assertEqual(len(recommend(self.rows,{'mode':'cook','max_minutes':15})),1)
    def test_start(self):
        self.assertEqual(next_question(self.rows,{})['key'],'mode')
