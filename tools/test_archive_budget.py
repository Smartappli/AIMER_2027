import unittest
from itertools import combinations

from tools.archive_budget import plan_single_revocation


def outcomes(items, selected):
    generations = {source for _, source, _ in items}
    recovered = min(
        (
            sum(key in selected or source != revoked for key, source, _ in items)
            for revoked in generations
        ),
        default=0,
    )
    written = sum(size for key, _, size in items if key in selected)
    return -recovered, written


class ArchiveBudgetTests(unittest.TestCase):
    def test_planner_matches_exhaustive_search_under_every_integer_budget(self):
        for items in (
            [],
            [("a", "only", 5)],
            [("a", "old", 6), ("b", "old", 2), ("c", "older", 1)],
            [("a", "v1", 2), ("b", "v1", 8), ("c", "v2", 4), ("d", "v2", 4)],
            [
                ("a", "v1", 7),
                ("b", "v1", 4),
                ("c", "v1", 6),
                ("d", "v2", 1),
                ("e", "v2", 3),
                ("f", "v0", 2),
            ],
        ):
            keys = {key for key, _, _ in items}
            candidates = [
                outcomes(items, set(picked))
                for count in range(len(items) + 1)
                for picked in combinations(keys, count)
            ]
            for budget in range(sum(size for _, _, size in items) + 2):
                with self.subTest(items=items, budget=budget):
                    selected = plan_single_revocation(iter(items), budget)
                    self.assertLessEqual(selected, keys)
                    self.assertEqual(
                        outcomes(items, selected),
                        min(score for score in candidates if score[1] <= budget),
                    )

    def test_no_spending_until_the_worst_case_improves_and_stable_ties(self):
        items = [("b", "older", 2), ("a", "older", 2), ("y", "old", 2), ("z", "old", 3)]
        self.assertEqual(plan_single_revocation(items, 3), set())
        self.assertEqual(plan_single_revocation(items, 6), {"a", "y"})
        self.assertEqual(plan_single_revocation(reversed(items), 6), {"a", "y"})

    def test_invalid_budget_ids_generations_and_sizes(self):
        for budget in (-1, True, 2.5):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                plan_single_revocation([], budget)
        for items in (
            [("", "v1", 1)],
            [("a", " ", 1)],
            [("a", "v1", 0)],
            [("a", "v1", 1.5)],
            [("a", "v1", True)],
            [("a", "v1", -1)],
            [("a", "v1")],
            [("a", "v1", 1), ("a", "v2", 1)],
        ):
            with self.subTest(items=items), self.assertRaises(ValueError):
                plan_single_revocation(items, 100)
