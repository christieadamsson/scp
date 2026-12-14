"""Quick, dependency-free regression tests; run python test_extensions.py."""
import unittest
from scp_reader import Instance
import multicover
import conflicts


def small_instance():
    # Elements 0,1,2. Four subsets with overlapping coverage.
    covers = [[0, 1], [1, 2], [0, 2], [0, 1, 2], [0, 1, 2]]
    by = [[j for j, els in enumerate(covers) if i in els] for i in range(3)]
    return Instance("test", 3, 5, [3, 3, 4, 6, 8], by, covers)


class ExtensionTests(unittest.TestCase):
    def test_multi_feasible(self):
        model = multicover.make_uniform(small_instance(), 2)
        self.assertFalse(multicover.is_feasible(model, {3}))
        self.assertTrue(multicover.is_feasible(model, {0, 1, 2}))
        for solve in (multicover.solve_grasp, multicover.variable_neighborhood_search):
            sol = solve(model)
            self.assertTrue(multicover.is_feasible(model, sol))

    def test_multi_impossible(self):
        inst = small_instance()
        with self.assertRaises(ValueError):
            multicover.make_uniform(inst, 5)

    def test_conflicts(self):
        inst = small_instance()
        model = conflicts.make_random_conflicts(inst, 4, seed=7)
        self.assertTrue(conflicts.is_feasible(model, set(model.witness)))
        pair = next(iter(model.pairs))
        self.assertFalse(conflicts.is_feasible(model, set(model.witness) | set(pair)))
        for solve in (conflicts.solve_grasp, conflicts.variable_neighborhood_search):
            sol = solve(model)
            self.assertTrue(conflicts.is_feasible(model, sol))

    def test_conflict_impossible_count(self):
        with self.assertRaises(ValueError):
            conflicts.make_random_conflicts(small_instance(), 100000)


if __name__ == "__main__":
    unittest.main()
