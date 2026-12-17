# 2026-12-17 Segment Tree（通用线段树）

一个**零依赖、基于 monoid 的迭代式线段树**，在容量为 2 的幂的完全二叉树上维护
满足结合律的聚合操作，支持单点赋值与半开区间聚合查询。设计参考 AtCoder Library
的 `segtree`。

## 功能

- `SegmentTree(data, op, identity)`：从任意序列 O(n) 构建；
- 内建三种 monoid 工厂：`sum_tree` / `min_tree` / `max_tree`；
- `set(pos, value)` / `get(pos)`：单点赋值与读取，O(log n)，支持 `seg[i]` 语法；
- `prod(l, r)`：半开区间 `[l, r)` 聚合，O(log n)，空区间返回单位元；
- `all_prod()`：整区间聚合，O(1)；
- 支持**非交换 monoid**（如字符串拼接、矩阵乘法）：内部用左右两个累加器分别
  收集再合并，严格保持元素顺序；
- 完整的越界、非法区间、布尔索引与非可调用 `op` 校验。

## 运行方式

```powershell
# 演示
python segment_tree.py

# 单元测试（21 个用例）
python -m unittest test_segment_tree -v
```

## 实现要点

1. **容量对齐 2 的幂**：取不小于 `n` 的最小 `size`，叶子位于 `size .. size+n-1`，
   其余位置填单位元，因此 `n` 非 2 的幂时查询结果仍正确。
2. **自底向上构建**：`tree[i] = op(tree[2i], tree[2i+1])`，一次 O(n) 完成。
3. **点更新沿祖先链重算**：更新叶子后不断 `p >>= 1`，重算路径上每个内部节点。
4. **迭代式区间查询**：把 `[l, r)` 映射到树上后逐层向上，命中右侧节点并入左累加器、
   命中左侧节点并入右累加器，最后 `op(acc_left, acc_right)`，保证非交换操作顺序。
5. **复杂度**：构建 O(n)，点更新与区间查询 O(log n)，空间 O(size) ≤ 2n。

## 适用场景

区间求和 / 最值、滑动窗口聚合、时间序列与数据库范围统计、竞赛中的区间 DP；
传入自定义 `op` 与 `identity` 即可表达任意满足结合律的聚合（乘积、布尔与或、
矩阵乘法、按位运算等）。
