#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PageRank: 零依赖的有向图节点重要性排名（幂迭代实现）。

只用 Python 标准库。模型把用户浏览行为刻画为随机游走：
  * 以概率 damping 沿当前节点的出链等概率跳转；
  * 以概率 1-damping 随机跳到任意节点（处理悬挂节点与不可达问题）。
通过幂迭代求转移矩阵的平稳分布，rank 越大表示节点越重要。
"""
from __future__ import annotations

from typing import Dict, Hashable, Iterable, List, Tuple

Edge = Tuple[Hashable, Hashable]


class PageRank:
    def __init__(
        self,
        damping: float = 0.85,
        tolerance: float = 1e-10,
        max_iter: int = 200,
    ) -> None:
        if not (0.0 <= damping < 1.0):
            raise ValueError("damping must be in [0, 1)")
        if tolerance <= 0:
            raise ValueError("tolerance must be positive")
        if max_iter < 1:
            raise ValueError("max_iter must be >= 1")
        self.damping = damping
        self.tolerance = tolerance
        self.max_iter = max_iter
        self.nodes: set = set()
        self.out_links: Dict[Hashable, set] = {}
        self.in_links: Dict[Hashable, set] = {}
        self.history: List[Dict[Hashable, float]] = []
        self.iterations = 0

    # ---- 构图 ----
    def add_node(self, node: Hashable) -> None:
        self.nodes.add(node)
        self.out_links.setdefault(node, set())
        self.in_links.setdefault(node, set())

    def add_edge(self, source: Hashable, target: Hashable) -> None:
        self.add_node(source)
        self.add_node(target)
        # set 去重，重复边只计一次出链
        if target not in self.out_links[source]:
            self.out_links[source].add(target)
            self.in_links[target].add(source)

    def add_edges(self, edges: Iterable[Edge]) -> None:
        for source, target in edges:
            self.add_edge(source, target)

    def out_degree(self, node: Hashable) -> int:
        return len(self.out_links.get(node, set()))

    # ---- 核心迭代 ----
    def compute(self) -> Dict[Hashable, float]:
        if not self.nodes:
            self.history = []
            self.iterations = 0
            return {}

        n = len(self.nodes)
        ordered: List[Hashable] = sorted(self.nodes, key=str)
        ranks = {node: 1.0 / n for node in ordered}
        self.history = [dict(ranks)]

        for step in range(1, self.max_iter + 1):
            # 悬挂节点（无出链）的总权重，均摊给所有节点
            dangling_weight = sum(
                ranks[node] for node in ordered if self.out_degree(node) == 0
            ) / n
            teleport = (1.0 - self.damping) / n
            new_ranks: Dict[Hashable, float] = {}
            for node in ordered:
                flow = sum(
                    ranks[src] / self.out_degree(src)
                    for src in self.in_links[node]
                )
                new_ranks[node] = teleport + self.damping * (
                    dangling_weight + flow
                )
            delta = max(abs(new_ranks[node] - ranks[node]) for node in ordered)
            ranks = new_ranks
            self.history.append(dict(ranks))
            self.iterations = step
            if delta < self.tolerance:
                break
        return dict(ranks)

    def ranking(self) -> List[Tuple[Hashable, float]]:
        scores = self.compute()
        return sorted(scores.items(), key=lambda kv: (-kv[1], str(kv[0])))


def pagerank(
    edges: Iterable[Edge],
    damping: float = 0.85,
    tolerance: float = 1e-10,
    max_iter: int = 200,
) -> Dict[Hashable, float]:
    """便捷函数：传入边列表直接返回节点分数字典。"""
    graph = PageRank(damping=damping, tolerance=tolerance, max_iter=max_iter)
    graph.add_edges(edges)
    return graph.compute()


if __name__ == "__main__":
    # 经典演示：一个小型网页引用图，含悬挂节点
    demo_edges = [
        ("A", "B"),
        ("A", "C"),
        ("B", "C"),
        ("C", "A"),
        ("D", "A"),  # D 只有一条出链
        ("E", "C"),  # E 为悬挂节点之外的额外结构
    ]
    g = PageRank()
    g.add_edges(demo_edges)
    g.add_node("F")  # 完全孤立节点
    scores = g.compute()
    print(f"converged after {g.iterations} iterations, "
          f"sum={sum(scores.values()):.6f}")
    for node, score in g.ranking():
        print(f"  {node}: {score:.4f}")
