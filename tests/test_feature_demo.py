from unittest import TestCase
from tools.feature_demo import example


class FeatureDemoTest(TestCase):
    def test_changed_input_and_repeated_failure(self):
        steps = example()
        self.assertEqual([(s["hits"], s["misses"]) for s in steps[:3]],[(0,2),(2,0),(1,1)])
        self.assertEqual(steps[0]["stack"],["FastAPI","React"])
        self.assertEqual(steps[2]["stack"],["FastAPI","Vue"])
        self.assertEqual([s["blocked"] for s in steps[3:]],[False,True,True,False])
