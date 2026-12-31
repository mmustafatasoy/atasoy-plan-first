from unittest import TestCase
from itertools import combinations
from planfirst.briefs import brief, describe_brief, modules
from planfirst.plans import guides


class BriefTests(TestCase):
    def test_combinations(self):
        all_ids = {g["id"] for g in guides()}
        for n in range(1,4):
            for names in combinations(modules(),n):
                for lang in ("tr","en"):
                    steps=brief(list(names),lang)
                    self.assertEqual([s["module"] for s in steps],list(names))
                    for step in steps:
                        self.assertTrue(set(step["guides"])<=all_ids)
                        self.assertEqual(len(step["guides"]),2)
                        self.assertIn(step["verify"],describe_brief(steps,lang))

    def test_limits(self):
        for names in ([],["game","game"],["linux","ci","android","web"],["custom"],[{}]):
            with self.assertRaises(ValueError):
                brief(names)
