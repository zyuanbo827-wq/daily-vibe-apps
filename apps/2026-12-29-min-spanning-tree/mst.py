# -*- coding: utf-8 -*-
"""最小生成树（Minimum Spanning Tree, MST）零依赖实现。

同时提供两种经典算法：
1. ``kruskal``：按边权排序 + 并查集（Union-Find）贪心选边，适合稀疏图。
2. ``prim``：从起始节点出发，用最小堆扩展连接代价最小的节点，适合稠密图。

仅使用 Python 标准库（``heapq``、``math``），无第三方依赖。
"""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field
from typing import List, Tuple

Edge = Tuple[int, int, float]


class DisconnectedGraph(ValueError):
    """图不连通、无法生成覆盖全部节点的生成树时抛出。"""


@dataclass(frozen=True)
class MSTResult:
    """最小生成树结果。

    ``weight`` 为总权重，``edges`` 为入选边 (u, v, weight) 的列表。
    """

    weight: float
    edges: List[Edge] = field(default_factory=list)

    @property
    def edge_count(self) -> int:
        return len(self.edges)


class Graph:
    """无向带权图，节点编号为 0 到 n-1。"""

    def __init__(self, n: int) -> None:
        if n <= 0:
            raise ValueError("graph must contain at least one node")
        self.n = n
        self.adj: List[List[Tuple[int, float]]] = [[] for _ in range(n)]
        self.edges: List[Edge] = []

    def add_edge(self, u: int, v: int, weight: float) -> None:
        self._check_node(u)
        self._check_node(v)
        if u == v:
            raise ValueError("self loops are not allowed in an MST")
        if math.isnan(weight):
            raise ValueError("edge weight must not be NaN")
        w = float(weight)
        self.adj[u].append((v, w))
        self.adj[v].append((u, w))
        # 统一按 (小节点, 大节点) 记录，便于结果比较
        a, b = (u, v) if u < v else (v, u)
        self.edges.append((a, b, w))

    def _check_node(self, node: int) -> None:
        if not isinstance(node, int) or node < 0 or node >= self.n:
            raise ValueError(f"node {node} out of range [0, {self.n - 1}]")


# ---------------------------------------------------------------------------
# 并查集（Kruskal 内部使用）
# ---------------------------------------------------------------------------
class _DisjointSet:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x: int) -> int:
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != x:  # 路径压缩
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True


# ---------------------------------------------------------------------------
# Kruskal
# ---------------------------------------------------------------------------
def kruskal(graph: Graph) -> MSTResult:
    """Kruskal 算法：边权升序贪心，并用并查集跳过会成环的边。"""
    ordered = sorted(graph.edges, key=lambda e: (e[2], e[0], e[1]))
    dsu = _DisjointSet(graph.n)
    chosen: List[Edge] = []
    total = 0.0
    for u, v, w in ordered:
        if dsu.union(u, v):
            chosen.append((u, v, w))
            total += w
            if len(chosen) == graph.n - 1:
                break
    if len(chosen) != graph.n - 1:
        raise DisconnectedGraph("graph is disconnected, no spanning tree exists")
    return MSTResult(total, chosen)


# ---------------------------------------------------------------------------
# Prim
# ---------------------------------------------------------------------------
def prim(graph: Graph, start: int = 0) -> MSTResult:
    """Prim 算法（最小堆实现）：每次加入连接当前树代价最小的节点。"""
    graph._check_node(start)
    in_tree = [False] * graph.n
    best_key = [math.inf] * graph.n
    parent = [-1] * graph.n
    best_key[start] = 0.0
    heap: List[Tuple[float, int]] = [(0.0, start)]
    total = 0.0

    while heap:
        key, u = heapq.heappop(heap)
        if in_tree[u]:
            continue
        in_tree[u] = True
        total += key
        for v, w in graph.adj[u]:
            if not in_tree[v] and w < best_key[v]:
                best_key[v] = w
                parent[v] = u
                heapq.heappush(heap, (w, v))

    if not all(in_tree):
        raise DisconnectedGraph("graph is disconnected, no spanning tree exists")

    chosen: List[Edge] = []
    for v in range(graph.n):
        if v == start:
            continue
        u = parent[v]
        a, b = (u, v) if u < v else (v, u)
        chosen.append((a, b, best_key[v]))
    chosen.sort(key=lambda e: (e[2], e[0], e[1]))
    return MSTResult(total, chosen)


def min_spanning_tree(graph: Graph, start: int = 0) -> MSTResult:
    """默认使用 Prim 求最小生成树的便捷入口。"""
    return prim(graph, start)


# ---------------------------------------------------------------------------
# 演示
# ---------------------------------------------------------------------------
def build_demo_graph() -> Graph:
    # 一个 6 节点的无向带权图
    g = Graph(6)
    g.add_edge(0, 1, 4)
    g.add_edge(0, 2, 3)
    g.add_edge(1, 2, 5)
    g.add_edge(1, 3, 10)
    g.add_edge(2, 3, 8)
    g.add_edge(2, 4, 6)
    g.add_edge(3, 4, 2)
    g.add_edge(3, 5, 7)
    g.add_edge(4, 5, 1)
    return g


def main() -> None:
    g = build_demo_graph()
    print("=== 6 节点无向带权图的最小生成树 ===")
    k_result = kruskal(g)
    p_result = prim(g)
    print("Kruskal 结果：")
    for u, v, w in k_result.edges:
        print(f"  边 ({u}, {v}) 权重 {w:g}")
    print(f"  总权重 = {k_result.weight:g}，边数 = {k_result.edge_count}")
    print("Prim 结果：")
    for u, v, w in p_result.edges:
        print(f"  边 ({u}, {v}) 权重 {w:g}")
    print(f"  总权重 = {p_result.weight:g}，边数 = {p_result.edge_count}")
    print(f"两算法总权重一致: {math.isclose(k_result.weight, p_result.weight)}")


if __name__ == "__main__":
    main()
