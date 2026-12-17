"""通用迭代式线段树（iterative segment tree）。

设计参考 AtCoder Library 的 segtree：在一棵容量为 2 的幂的完全二叉树上维护
满足结合律的二元操作（monoid），支持：

- 从序列 O(n) 构建；
- 单点赋值 set / 读取 get，O(log n)；
- 半开区间 [l, r) 聚合查询 prod，O(log n)；
- 整区间聚合 all_prod，O(1)。

op 只需满足结合律，不要求满足交换律（内部用左右两个累加器保证顺序），
因此字符串拼接、矩阵乘法等非交换 monoid 也能正确工作。
"""

from __future__ import annotations

from typing import Any, Callable, List, Sequence

# 内建 monoid 的单位元
SUM_IDENTITY = 0
MIN_IDENTITY = float("inf")
MAX_IDENTITY = float("-inf")


def _sum_op(a: Any, b: Any) -> Any:
    return a + b


def _min_op(a: Any, b: Any) -> Any:
    return a if a < b else b


def _max_op(a: Any, b: Any) -> Any:
    return a if a > b else b


class SegmentTree:
    """基于 monoid 的迭代式线段树。

    参数:
        data: 初始序列，会被复制，不会被原地修改。
        op: 满足结合律的二元聚合函数 op(a, b)。
        identity: monoid 单位元 e，满足 op(e, x) == op(x, e) == x。
    """

    def __init__(
        self,
        data: Sequence[Any],
        op: Callable[[Any, Any], Any],
        identity: Any,
    ) -> None:
        if not callable(op):
            raise TypeError("op must be a callable taking two arguments")
        self._op = op
        self._identity = identity

        n = len(data)
        size = 1
        while size < n:
            size <<= 1
        self._n = n
        self._size = size
        tree: List[Any] = [identity] * (2 * size)
        for i, value in enumerate(data):
            tree[size + i] = value
        for i in range(size - 1, 0, -1):
            tree[i] = op(tree[i << 1], tree[(i << 1) | 1])
        self._tree = tree

    # ---- 便捷工厂：内建 monoid ----
    @classmethod
    def sum_tree(cls, data: Sequence[Any]) -> "SegmentTree":
        """求和线段树，单位元为 0（也适用于乘法语义之外的可加类型）。"""
        return cls(data, _sum_op, SUM_IDENTITY)

    @classmethod
    def min_tree(cls, data: Sequence[Any]) -> "SegmentTree":
        """最小值线段树，单位元为 +inf。"""
        return cls(data, _min_op, MIN_IDENTITY)

    @classmethod
    def max_tree(cls, data: Sequence[Any]) -> "SegmentTree":
        """最大值线段树，单位元为 -inf。"""
        return cls(data, _max_op, MAX_IDENTITY)

    # ---- 基本属性 ----
    def __len__(self) -> int:
        return self._n

    @property
    def identity(self) -> Any:
        return self._identity

    def _check_index(self, pos: int) -> None:
        if not isinstance(pos, int) or isinstance(pos, bool):
            raise TypeError("position must be an integer")
        if pos < 0 or pos >= self._n:
            raise IndexError(f"position {pos} out of range [0, {self._n})")

    def _check_range(self, left: int, right: int) -> None:
        if not isinstance(left, int) or isinstance(left, bool):
            raise TypeError("left must be an integer")
        if not isinstance(right, int) or isinstance(right, bool):
            raise TypeError("right must be an integer")
        if left < 0 or right > self._n or left > right:
            raise IndexError(
                f"invalid range [{left}, {right}) for length {self._n}"
            )

    # ---- 单点操作 ----
    def get(self, pos: int) -> Any:
        """读取位置 pos 的当前值。"""
        self._check_index(pos)
        return self._tree[self._size + pos]

    def __getitem__(self, pos: int) -> Any:
        return self.get(pos)

    def set(self, pos: int, value: Any) -> None:
        """把位置 pos 赋值为 value，并沿祖先链向上更新。"""
        self._check_index(pos)
        p = self._size + pos
        self._tree[p] = value
        p >>= 1
        while p:
            self._tree[p] = self._op(
                self._tree[p << 1], self._tree[(p << 1) | 1]
            )
            p >>= 1

    def __setitem__(self, pos: int, value: Any) -> None:
        self.set(pos, value)

    # ---- 区间聚合 ----
    def prod(self, left: int, right: int) -> Any:
        """返回半开区间 [left, right) 上的聚合结果；空区间返回单位元。"""
        self._check_range(left, right)
        if left == right:
            return self._identity

        op = self._op
        tree = self._tree
        l = left + self._size
        r = right + self._size
        acc_left = self._identity
        acc_right = self._identity

        while l < r:
            if l & 1:
                acc_left = op(acc_left, tree[l])
                l += 1
            if r & 1:
                r -= 1
                acc_right = op(tree[r], acc_right)
            l >>= 1
            r >>= 1
        return op(acc_left, acc_right)

    def all_prod(self) -> Any:
        """返回整个序列的聚合结果，空树返回单位元。"""
        return self._tree[1] if self._n else self._identity


def _demo() -> None:
    data = [3, -1, 4, 1, 5, 9, -2, 6]
    seg = SegmentTree.sum_tree(data)
    print("data      :", data)
    print("sum [2,6) :", seg.prod(2, 6))
    print("min [0,8) :", SegmentTree.min_tree(data).all_prod())
    print("max [3,7) :", SegmentTree.max_tree(data).all_prod())
    seg.set(2, 40)
    print("after set(2,40), sum [0,8):", seg.all_prod())
    words = SegmentTree(["a", "b", "c", "d"], _sum_op, "")
    print("concat [1,4):", words.prod(1, 4))


if __name__ == "__main__":
    _demo()
