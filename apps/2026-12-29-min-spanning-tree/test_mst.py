# -*- coding: utf-8 -*-
"""mst.py 的单元测试，仅使用标准库 unittest。"""

import math
import unittest

import mst
from mst import (
    DisconnectedGraph,
    Graph,
    MSTResult,
    _DisjointSet,
    kruskal,
    min_spanning_tree,
    prim,
)


class GraphValidationTest(unittest.TestCase):
    def test_bad_node_count(self):
        with self.assertRaises(ValueError):
            Graph(0)

    def test_node_out_of_range(self):
        g = Graph(3)
        with self.assertRaises(ValueError):
            g.add_edge(0, 3, 1)
        with self.assertRaises(ValueError):
            g.add_edge(-1, 2, 1)

    def test_self_loop_rejected(self):
        g = Graph(3)
        with self.assertRaises(ValueError):
            g.add_edge(1, 1, 2)

    def test_nan_weight_rejected(self):
        g = Graph(3)
        with self.assertRaises(ValueError):
            g.add_edge(0, 1, float("nan"))


class DisjointSetTest(unittest.TestCase):
    def test_union_and_find(self):
        dsu = _DisjointSet(4)
        self.assertTrue(dsu.union(0, 1))
        self.assertTrue(dsu.union(2, 3))
        self.assertEqual(dsu.find(0), dsu.find(1))
        self.assertNotEqual(dsu.find(0), dsu.find(2))
        # 已在同一集合再次 union 返回 False
        self.assertFalse(dsu.union(1, 0))
        self.assertTrue(dsu.union(1, 3))
        self.assertEqual(dsu.find(0), dsu.find(3))


class MSTAlgorithmTest(unittest.TestCase):
    def test_single_node(self):
        g = Graph(1)
        for result in (kruskal(g), prim(g)):
            self.assertEqual(result.weight, 0.0)
            self.assertEqual(result.edge_count, 0)
            self.assertIsInstance(result, MSTResult)

    def test_two_nodes_golden(self):
        g = Graph(2)
        g.add_edge(0, 1, 7)
        for result in (kruskal(g), prim(g)):
            self.assertEqual(result.weight, 7.0)
            self.assertEqual(result.edges, [(0, 1, 7.0)])

    def test_demo_graph_both_algorithms(self):
        g = mst.build_demo_graph()
        k, p = kruskal(g), prim(g)
        self.assertEqual(k.weight, 16.0)
        self.assertEqual(p.weight, 16.0)
        self.assertEqual(k.edge_count, 5)       # n - 1
        self.assertEqual(p.edge_count, 5)
        self.assertEqual(k.edges, p.edges)

    def test_tree_has_no_cycle(self):
        g = mst.build_demo_graph()
        result = min_spanning_tree(g)
        dsu = _DisjointSet(g.n)
        for u, v, _ in result.edges:
            self.assertTrue(dsu.union(u, v))  # 任意边都不应连接已连通的两点

    def test_disconnected_graph(self):
        g = Graph(4)
        g.add_edge(0, 1, 1)
        g.add_edge(2, 3, 2)
        with self.assertRaises(DisconnectedGraph):
            kruskal(g)
        with self.assertRaises(DisconnectedGraph):
            prim(g)

    def test_negative_weights(self):
        # MST 对负权重同样成立。
        g = Graph(3)
        g.add_edge(0, 1, -1)
        g.add_edge(1, 2, -2)
        g.add_edge(0, 2, 5)
        for result in (kruskal(g), prim(g)):
            self.assertEqual(result.weight, -3.0)
            self.assertEqual(result.edge_count, 2)

    def test_parallel_and_equal_weight_edges(self):
        g = Graph(3)
        g.add_edge(0, 1, 2)
        g.add_edge(0, 1, 4)   # 平行边，应选更便宜的
        g.add_edge(1, 2, 2)
        g.add_edge(0, 2, 2)   # 多个等权边也应得到合法生成树
        result = kruskal(g)
        self.assertEqual(result.edge_count, 2)
        self.assertEqual(result.weight, 4.0)

    def test_prim_start_node_independent_weight(self):
        g = mst.build_demo_graph()
        weights = {prim(g, start=s).weight for s in range(g.n)}
        self.assertEqual(weights, {16.0})

    def test_float_weights_sum(self):
        g = Graph(3)
        g.add_edge(0, 1, 0.1)
        g.add_edge(1, 2, 0.2)
        result = kruskal(g)
        self.assertTrue(math.isclose(result.weight, 0.3, rel_tol=0, abs_tol=1e-12))


if __name__ == "__main__":
    unittest.main(verbosity=2)
