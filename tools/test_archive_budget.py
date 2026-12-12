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

    def test_every_required_set_and_budget_against_exhaustive_search(self):
        items = [
            ("a", "v1", 6),
            ("b", "v1", 2),
            ("c", "v1", 2),
            ("d", "v2", 4),
            ("e", "v2", 1),
            ("f", "v3", 3),
        ]
        keys = [key for key, _, _ in items]
        subsets = [
            set(picked) for count in range(len(items) + 1) for picked in combinations(keys, count)
        ]
        scored = [(picked, outcomes(items, picked)) for picked in subsets]
        for required in subsets:
            eligible = [score for picked, score in scored if required <= picked]
            for budget in range(sum(size for _, _, size in items) + 2):
                with self.subTest(required=required, budget=budget):
                    feasible = [score for score in eligible if score[1] <= budget]
                    if not feasible:
                        with self.assertRaisesRegex(ValueError, "exceeding"):
                            plan_single_revocation(items, budget, required_ids=required)
                        continue
                    selected = plan_single_revocation(items, budget, required_ids=iter(required))
                    self.assertLessEqual(required, selected)
                    self.assertLessEqual(selected, set(keys))
                    self.assertEqual(outcomes(items, selected), min(feasible))

    def test_required_object_breaks_size_ties_and_reports_shortfall(self):
        items = [("a", "v1", 6), ("b", "v1", 6), ("x", "v2", 1), ("y", "v2", 1)]
        for sequence in (items, list(reversed(items))):
            self.assertEqual(plan_single_revocation(sequence, 7, required_ids=["b"]), {"b", "x"})
        with self.assertRaisesRegex(ValueError, "need 7 rewrite bytes.*5-byte budget by 2 bytes"):
            plan_single_revocation(items, 5, required_ids=["b", "y"])

    def test_invalid_or_unknown_required_ids(self):
        items = [("a", "v1", 1)]
        for ids in (None, "a", b"a", [""], ["  "], [1], [[]], ["a", "a"]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                plan_single_revocation(items, 1, required_ids=ids)
        with self.assertRaisesRegex(ValueError, "Unknown required object ID: 'b'"):
            plan_single_revocation(items, 0, required_ids=["b"])
        self.assertEqual(plan_single_revocation([], 0, required_ids=[]), set())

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
