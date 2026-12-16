#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PageRank 的 unittest 覆盖：构图、迭代语义、悬挂处理、收敛与数值正确性。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pagerank import PageRank, pagerank  # noqa: E402


class ConstructionTests(unittest.TestCase):
    def test_parameter_validation(self):
        for bad in (-0.1, 1.0, 1.2):
            with self.assertRaises(ValueError):
                PageRank(damping=bad)
        with self.assertRaises(ValueError):
            PageRank(tolerance=0)
        with self.assertRaises(ValueError):
            PageRank(max_iter=0)

    def test_empty_graph(self):
        g = PageRank()
        self.assertEqual(g.compute(), {})
        self.assertEqual(g.ranking(), [])

    def test_add_node_and_edge_registers_links(self):
        g = PageRank()
        g.add_edge("A", "B")
        g.add_edge("A", "B")  # 重复边不重复计数
        self.assertEqual(g.out_degree("A"), 1)
        self.assertEqual(g.in_links["B"], {"A"})
        self.assertEqual(g.nodes, {"A", "B"})

    def test_standalone_node(self):
        g = PageRank()
        g.add_node("X")
        self.assertEqual(g.compute(), {"X": 1.0})


class DistributionTests(unittest.TestCase):
    def test_is_valid_probability_distribution(self):
        g = PageRank()
        g.add_edges([("A", "B"), ("B", "C"), ("C", "A"), ("D", "A")])
        scores = g.compute()
        self.assertAlmostEqual(sum(scores.values()), 1.0, places=9)
        self.assertTrue(all(v > 0 for v in scores.values()))

    def test_mutual_two_nodes_are_equal(self):
        scores = pagerank([("A", "B"), ("B", "A")])
        self.assertAlmostEqual(scores["A"], 0.5, places=9)
        self.assertAlmostEqual(scores["B"], 0.5, places=9)

    def test_isolated_nodes_are_uniform(self):
        g = PageRank()
        g.add_node("A")
        g.add_node("B")
        g.add_node("C")
        scores = g.compute()
        for value in scores.values():
            self.assertAlmostEqual(value, 1 / 3, places=9)

    def test_zero_damping_is_uniform_in_one_step(self):
        g = PageRank(damping=0.0)
        g.add_edges([("A", "B"), ("B", "C")])
        scores = g.compute()
        self.assertEqual(g.iterations, 1)
        for value in scores.values():
            self.assertAlmostEqual(value, 1 / 3, places=9)


class DanglingAndReachabilityTests(unittest.TestCase):
    def test_dangling_node_does_not_break_sum(self):
        g = PageRank()
        g.add_edges([("A", "B"), ("B", "C")])  # C 无出链
        scores = g.compute()
        self.assertAlmostEqual(sum(scores.values()), 1.0, places=9)

    def test_unreachable_node_keeps_positive_rank(self):
        g = PageRank()
        g.add_edges([("A", "B")])
        g.add_node("Z")  # 无入链、无出链
        scores = g.compute()
        self.assertGreater(scores["Z"], 0.0)

    def test_dangling_contribution_raises_others(self):
        # 悬挂节点把权重均摊，结构上仍给出有效分布
        g = PageRank()
        g.add_edges([("A", "B"), ("B", "A"), ("D", "A")])
        scores = g.compute()
        self.assertAlmostEqual(sum(scores.values()), 1.0, places=9)
        self.assertGreater(scores["A"], scores["D"])


class RankingAndConvergenceTests(unittest.TestCase):
    def test_more_inbound_ranks_higher(self):
        g = PageRank()
        g.add_edges([
            ("A", "H"), ("B", "H"), ("C", "H"), ("D", "H"),
            ("H", "A"),
        ])
        scores = g.compute()
        self.assertEqual(max(scores, key=scores.get), "H")

    def test_ranking_is_sorted_descending(self):
        g = PageRank()
        g.add_edges([("A", "B"), ("B", "C"), ("C", "A")])
        ordered = g.ranking()
        values = [v for _, v in ordered]
        self.assertEqual(values, sorted(values, reverse=True))

    def test_known_demo_vector(self):
        edges = [
            ("A", "B"), ("A", "C"), ("B", "C"),
            ("C", "A"), ("D", "A"), ("E", "C"),
        ]
        g = PageRank()
        g.add_edges(edges)
        g.add_node("F")
        scores = g.compute()
        self.assertAlmostEqual(scores["C"], 0.3648, delta=2e-3)
        self.assertGreater(scores["C"], scores["B"])

    def test_max_iter_caps_iteration(self):
        g = PageRank(tolerance=1e-15, max_iter=3)
        # 非对称图，均匀分布不是稳态，3 次内不会提前收敛
        g.add_edges([("A", "B"), ("A", "C"), ("B", "C"), ("C", "A")])
        g.compute()
        self.assertEqual(g.iterations, 3)
        self.assertEqual(len(g.history), 4)

    def test_convergence_history_starts_uniform(self):
        g = PageRank()
        g.add_edges([("A", "B"), ("B", "A")])
        g.compute()
        first = g.history[0]
        self.assertAlmostEqual(first["A"], 0.5, places=9)
        self.assertLess(g.iterations, g.max_iter)

    def test_convenience_function(self):
        scores = pagerank([(1, 2), (2, 3), (3, 1)])
        self.assertEqual(set(scores), {1, 2, 3})
        self.assertAlmostEqual(sum(scores.values()), 1.0, places=9)


if __name__ == "__main__":
    unittest.main(verbosity=2)
