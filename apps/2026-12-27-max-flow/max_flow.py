#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""最大流 / 最小割教学实现（零依赖，仅用 Python 标准库）。

使用 Edmonds-Karp 算法：在残量网络上反复用 BFS 寻找最短增广路，
沿该路推送瓶颈流量，直到不存在源点到汇点的增广路为止。
根据最大流最小割定理，此时残量网络中从源点可达的节点集合即给出一个最小割。
"""

from __future__ import annotations

from collections import deque
from typing import List, Optional, Sequence, Tuple

__all__ = ["FlowNetwork"]


class FlowNetwork:
    """有向容量网络，内部用邻接容量矩阵表示。

    节点编号为 ``0 ... n-1`` 的整数；容量可为整数或浮点数。
    重复添加同一条边会累加容量。
    """

    def __init__(self, n: int) -> None:
        if not isinstance(n, int) or n < 2:
            raise ValueError("n must be an integer >= 2")
        self.n = n
        # 原始容量与动态残量（含反向边）
        self._capacity: List[List[float]] = [[0.0] * n for _ in range(n)]
        self._residual: List[List[float]] = [[0.0] * n for _ in range(n)]
        self._max_flow: Optional[float] = None
        self._source: Optional[int] = None
        self._sink: Optional[int] = None

    def _check_node(self, v: int) -> None:
        if not isinstance(v, int) or not 0 <= v < self.n:
            raise ValueError(f"node must be an integer in [0, {self.n - 1}]")

    def add_edge(self, u: int, v: int, capacity: float) -> None:
        """添加一条有向边 u -> v，容量为 capacity。"""
        self._check_node(u)
        self._check_node(v)
        if u == v:
            raise ValueError("self loops are not supported")
        if capacity < 0:
            raise ValueError("capacity must be non-negative")
        self._capacity[u][v] += capacity
        self._residual[u][v] += capacity
        # 新加入边后，之前的求解结果不再对应当前网络
        self._max_flow = None

    def edges(self) -> List[Tuple[int, int, float]]:
        """返回全部原始有向边 ``(u, v, capacity)``。"""
        return [
            (u, v, self._capacity[u][v])
            for u in range(self.n)
            for v in range(self.n)
            if self._capacity[u][v] > 0
        ]

    def flow_on(self, u: int, v: int) -> float:
        """返回边 u -> v 上当前承载的实际流量。"""
        self._check_node(u)
        self._check_node(v)
        return self._capacity[u][v] - self._residual[u][v]

    def _bfs(self, source: int, sink: Optional[int] = None
             ) -> Tuple[List[Optional[int]], List[bool]]:
        """BFS 遍历残量网络，返回 parent 数组与访问标记。"""
        parent: List[Optional[int]] = [None] * self.n
        visited = [False] * self.n
        visited[source] = True
        queue = deque([source])
        while queue:
            u = queue.popleft()
            if sink is not None and u == sink:
                break
            for v in range(self.n):
                if not visited[v] and self._residual[u][v] > 0:
                    visited[v] = True
                    parent[v] = u
                    queue.append(v)
        return parent, visited

    def max_flow(self, source: int, sink: int) -> float:
        """计算 source 到 sink 的最大流并返回。"""
        self._check_node(source)
        self._check_node(sink)
        if source == sink:
            raise ValueError("source and sink must differ")
        # 网络未变且已求解时直接返回缓存，保证重复调用幂等
        if (self._max_flow is not None and self._source == source
                and self._sink == sink):
            return self._max_flow

        total = 0.0
        while True:
            parent, visited = self._bfs(source, sink)
            if not visited[sink]:
                break  # 无增广路
            # 回溯增广路并求瓶颈容量
            bottleneck = float("inf")
            v = sink
            while v != source:
                u = parent[v]
                bottleneck = min(bottleneck, self._residual[u][v])
                v = u
            # 更新残量：正向减少、反向增加
            v = sink
            while v != source:
                u = parent[v]
                self._residual[u][v] -= bottleneck
                self._residual[v][u] += bottleneck
                v = u
            total += bottleneck

        self._max_flow = total
        self._source = source
        self._sink = sink
        return total

    def min_cut(self, source: int,
                sink: int) -> Tuple[List[int], List[Tuple[int, int, float]]]:
        """返回最小割 ``(reachable, cut_edges)``。

        ``reachable`` 为最终残量网络中源点可达节点；
        ``cut_edges`` 为跨越该划分的原始边及其容量，容量之和等于最大流。
        """
        if self._max_flow is None:
            self.max_flow(source, sink)
        elif self._source != source or self._sink != sink:
            self.max_flow(source, sink)
        _, visited = self._bfs(source)
        reachable = [v for v in range(self.n) if visited[v]]
        cut_edges: List[Tuple[int, int, float]] = []
        for u in reachable:
            for v in range(self.n):
                if not visited[v] and self._capacity[u][v] > 0:
                    cut_edges.append((u, v, self._capacity[u][v]))
        return reachable, cut_edges

    def check_flow_conservation(self, source: int,
                                sink: int) -> bool:
        """校验中间节点流量守恒（入流 == 出流）。"""
        for v in range(self.n):
            if v in (source, sink):
                continue
            inflow = sum(self.flow_on(u, v) for u in range(self.n))
            outflow = sum(self.flow_on(v, w) for w in range(self.n))
            if abs(inflow - outflow) > 1e-9:
                return False
        return True


def _demo() -> None:
    # CLRS《算法导论》经典示例（s=0, t=4），最大流为 23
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
    source, sink = 0, 5
    flow = net.max_flow(source, sink)
    reachable, cut = net.min_cut(source, sink)
    print("max flow:", flow)
    print("conservation holds:", net.check_flow_conservation(source, sink))
    print("min-cut reachable:", reachable)
    print("cut edges:", cut)
    print("cut capacity:", sum(c for _, _, c in cut))


if __name__ == "__main__":
    _demo()
