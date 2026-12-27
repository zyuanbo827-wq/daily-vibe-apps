#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""max_flow 的单元测试（零依赖，标准库 unittest）。"""

import unittest

from max_flow import FlowNetwork


def build_clrs() -> FlowNetwork:
    # CLRS 经典 6 节点网络，最大流 / 最小割容量均为 23
    net = FlowNetwork(6)
    net.add_edge(0, 1, 16)
    net.add_edge(0, 2, 13)
    net.add_edge(1, 2, 10)
    net.add_edge(2, 1, 4)
    net.add_edge(1, 3, 12)
    net.add_edge(3, 2, 9)
    net.add_edge(2, 4, 14)
    net.add_edge(3, 5, 20)
    net.add_edge(4, 3, 7)
    net.add_edge(4, 5, 4)
    return net


class ConstructionTest(unittest.TestCase):
    def test_bad_n(self):
        with self.assertRaises(ValueError):
            FlowNetwork(1)
        with self.assertRaises(ValueError):
            FlowNetwork(0)

    def test_node_out_of_range(self):
        net = FlowNetwork(3)
        with self.assertRaises(ValueError):
            net.add_edge(0, 3, 5)
        with self.assertRaises(ValueError):
            net.add_edge(-1, 1, 5)

    def test_self_loop_rejected(self):
        net = FlowNetwork(3)
        with self.assertRaises(ValueError):
            net.add_edge(1, 1, 5)

    def test_negative_capacity_rejected(self):
        net = FlowNetwork(3)
        with self.assertRaises(ValueError):
            net.add_edge(0, 1, -1)

    def test_source_equals_sink(self):
        net = FlowNetwork(3)
        net.add_edge(0, 1, 5)
        with self.assertRaises(ValueError):
            net.max_flow(0, 0)

    def test_duplicate_edge_accumulates(self):
        net = FlowNetwork(2)
        net.add_edge(0, 1, 5)
        net.add_edge(0, 1, 7)
        self.assertEqual(net.max_flow(0, 1), 12)


class MaxFlowTest(unittest.TestCase):
    def test_single_path_bottleneck(self):
        net = FlowNetwork(3)
        net.add_edge(0, 1, 5)
        net.add_edge(1, 2, 3)
        self.assertEqual(net.max_flow(0, 2), 3)

    def test_two_parallel_paths(self):
        net = FlowNetwork(4)
        net.add_edge(0, 1, 3)
        net.add_edge(0, 2, 2)
        net.add_edge(1, 3, 3)
        net.add_edge(2, 3, 2)
        self.assertEqual(net.max_flow(0, 3), 5)

    def test_disconnected_is_zero(self):
        net = FlowNetwork(4)
        net.add_edge(0, 1, 5)
        net.add_edge(2, 3, 5)
        self.assertEqual(net.max_flow(0, 3), 0)

    def test_clrs_max_flow_is_23(self):
        net = build_clrs()
        self.assertEqual(net.max_flow(0, 5), 23)

    def test_repeated_call_is_idempotent(self):
        net = build_clrs()
        first = net.max_flow(0, 5)
        second = net.max_flow(0, 5)
        self.assertEqual(first, second)

    def test_flow_on_edge_within_capacity(self):
        net = FlowNetwork(3)
        net.add_edge(0, 1, 5)
        net.add_edge(1, 2, 3)
        net.max_flow(0, 2)
        self.assertEqual(net.flow_on(0, 1), 3)
        self.assertEqual(net.flow_on(1, 2), 3)
        # 实际流量不超过原始容量
        for u, v, cap in net.edges():
            self.assertLessEqual(net.flow_on(u, v), cap)

    def test_conservation_at_internal_nodes(self):
        net = build_clrs()
        net.max_flow(0, 5)
        self.assertTrue(net.check_flow_conservation(0, 5))


class MinCutTest(unittest.TestCase):
    def test_clrs_min_cut(self):
        net = build_clrs()
        reachable, cut = net.min_cut(0, 5)
        self.assertEqual(reachable, [0, 1, 2, 4])
        self.assertEqual(sorted(cut),
                         sorted([(1, 3, 12), (4, 3, 7), (4, 5, 4)]))
        self.assertEqual(sum(c for _, _, c in cut), 23)

    def test_min_cut_capacity_equals_max_flow(self):
        net = FlowNetwork(4)
        net.add_edge(0, 1, 3)
        net.add_edge(0, 2, 2)
        net.add_edge(1, 2, 2)
        net.add_edge(1, 3, 2)
        net.add_edge(2, 3, 3)
        flow = net.max_flow(0, 3)
        _, cut = net.min_cut(0, 3)
        self.assertEqual(sum(c for _, _, c in cut), flow)

    def test_min_cut_partitions_source_and_sink(self):
        net = build_clrs()
        reachable, _ = net.min_cut(0, 5)
        self.assertIn(0, reachable)
        self.assertNotIn(5, reachable)


if __name__ == "__main__":
    unittest.main(verbosity=2)
