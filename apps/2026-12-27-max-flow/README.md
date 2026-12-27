# 最大流 / 最小割（Edmonds-Karp）

零依赖、仅使用 Python 标准库实现的网络流教学应用。用 Edmonds-Karp 算法
（在残量网络上以 BFS 反复寻找最短增广路）计算单源单汇最大流，
并依据最大流最小割定理给出一个最小割。

## 功能

- `FlowNetwork(n)`：构造含 `n` 个节点（编号 `0 ... n-1`）的有向容量网络；
- `add_edge(u, v, capacity)`：添加有向边，重复添加同一条边容量累加；
- `max_flow(source, sink)`：Edmonds-Karp 求最大流，重复调用结果幂等；
- `flow_on(u, v)`：查询某条边当前承载的实际流量；
- `min_cut(source, sink)`：返回 `(reachable, cut_edges)`，
  即源点在残量网络中的可达集合与跨越该划分的割边（含容量）；
- `check_flow_conservation(source, sink)`：校验中间节点入流等于出流；
- `edges()`：列出全部原始边。

## 运行方式

在本目录下执行：

```powershell
# 演示（CLRS 经典网络，最大流 23）
python max_flow.py

# 单元测试
python -m unittest test_max_flow -v
```

作为模块调用：

```python
from max_flow import FlowNetwork

net = FlowNetwork(4)
net.add_edge(0, 1, 3)
net.add_edge(0, 2, 2)
net.add_edge(1, 3, 3)
net.add_edge(2, 3, 2)
print(net.max_flow(0, 3))   # 5
reachable, cut = net.min_cut(0, 3)
```

## 实现要点

- 同时维护原始容量矩阵 `_capacity` 与动态残量矩阵 `_residual`；
- 每次 BFS 在残量网络（残量 `> 0` 的边）上找一条源到汇的最短路径；
  回溯取路径上最小残量作为瓶颈，正向边减、反向边加，完成一次增广；
- 反向边提供“撤销/回流”能力，使算法能纠正先前的流量分配；
- 当 BFS 无法到达汇点时算法终止，累计增广量即最大流；
- 此时再做一次残量 BFS，源点可达集合为 `S`、其余为 `T`，
  跨越 `S -> T` 的原始边构成最小割，其容量之和等于最大流；
- 容量支持整数与浮点数；新增边会使已求解缓存失效。

## 边界与说明

- 不支持自环、负容量；节点编号必须落在 `[0, n-1]`；
- 采用邻接矩阵，节点数较多时内存为 O(n²)，适合教学与小规模网络；
- Edmonds-Karp 时间复杂度为 O(V·E²)；
- 仅处理单源单汇，多源多汇可通过添加超级源/超级汇转换。
