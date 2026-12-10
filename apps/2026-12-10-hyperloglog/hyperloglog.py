#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HyperLogLog: 零依赖的基数（distinct count）概率估计器。

只用 Python 标准库。核心思想：
  * 取元素的 64 位哈希，低 p 位选桶（共 m = 2**p 个寄存器）；
  * 剩余位中第一个 1 出现的位置（rank）写入对应寄存器，保留最大值；
  * 用各寄存器 rank 的调和平均估计基数，并在小基数区间做线性计数修正。

典型标准误差约 1.04 / sqrt(m)，内存固定为 m 字节，与元素总量无关。
"""
from __future__ import annotations

import math
from typing import Callable, Iterable, Optional

MASK64 = (1 << 64) - 1
MIN_PRECISION = 4
MAX_PRECISION = 16

# 64 位 FNV-1a 常量
_FNV_OFFSET = 14695981039346656037
_FNV_PRIME = 1099511628211
_SPLITMIX_GOLDEN = 0x9E3779B97F4A7C15


def splitmix64(x: int) -> int:
    """splitmix64 finalizer，让输出具备良好雪崩特性。"""
    x = (x + _SPLITMIX_GOLDEN) & MASK64
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & MASK64
    return x ^ (x >> 31)


def hash64(data: bytes) -> int:
    """稳定的 64 位哈希：FNV-1a 扩散字节，再经 splitmix64 混合。

    与 Python 内置 hash() 不同，该结果跨进程稳定且覆盖完整 64 位。
    """
    h = _FNV_OFFSET
    for byte in data:
        h = ((h ^ byte) * _FNV_PRIME) & MASK64
    return splitmix64(h)


def _to_bytes(item) -> bytes:
    if isinstance(item, bytes):
        return item
    if isinstance(item, str):
        return item.encode("utf-8")
    if isinstance(item, int):
        length = max(1, math.ceil(item.bit_length() / 8))
        return item.to_bytes(length, "big", signed=item < 0)
    return str(item).encode("utf-8")


def _alpha(m: int) -> float:
    if m == 16:
        return 0.673
    if m == 32:
        return 0.697
    if m == 64:
        return 0.709
    return 0.7213 / (1.0 + 1.079 / m)


class HyperLogLog:
    """固定精度的 HyperLogLog 基数估计器，可合并、可序列化。"""

    def __init__(
        self,
        precision: int = 12,
        hash_fn: Optional[Callable[[bytes], int]] = hash64,
    ) -> None:
        if not (MIN_PRECISION <= precision <= MAX_PRECISION):
            raise ValueError(
                f"precision must be in [{MIN_PRECISION}, {MAX_PRECISION}]"
            )
        self.precision = precision
        self.m = 1 << precision
        self._bucket_mask = self.m - 1
        self._alpha = _alpha(self.m)
        self._hash_fn = hash_fn
        self.registers = bytearray(self.m)

    # ---- 基础写入 ----
    def add(self, item) -> None:
        """加入一个元素；重复加入不影响估计结果。"""
        h = self._hash_fn(_to_bytes(item))
        index = h & self._bucket_mask
        word = h >> self.precision
        if word == 0:
            rank = 64 - self.precision + 1
        else:
            # 最低位的 1 的位置即 trailing-zero 数 + 1
            rank = (word & -word).bit_length()
        if rank > self.registers[index]:
            self.registers[index] = rank

    def add_all(self, items: Iterable) -> None:
        for item in items:
            self.add(item)

    # ---- 估计 ----
    def estimate(self) -> float:
        """返回基数的浮点估计值。"""
        zeros = self.registers.count(0)
        if zeros == self.m:
            return 0.0
        harmonic = sum(math.pow(2.0, -value) for value in self.registers)
        raw = self._alpha * self.m * self.m / harmonic
        # 小基数区间：存在空寄存器时改用线性计数，降低偏差
        if raw <= 2.5 * self.m and zeros != 0:
            return self.m * math.log(self.m / zeros)
        return raw

    def __len__(self) -> int:
        return round(self.estimate())

    # ---- 集合合并 ----
    def merge(self, other: "HyperLogLog") -> "HyperLogLog":
        """原地合并另一个同精度 HLL，结果估计两个集合的并集基数。"""
        if not isinstance(other, HyperLogLog):
            raise TypeError("can only merge another HyperLogLog")
        if other.precision != self.precision:
            raise ValueError("precision must match to merge")
        for i, value in enumerate(other.registers):
            if value > self.registers[i]:
                self.registers[i] = value
        return self

    def copy(self) -> "HyperLogLog":
        clone = HyperLogLog(self.precision, self._hash_fn)
        clone.registers = bytearray(self.registers)
        return clone

    # ---- 序列化 ----
    def to_bytes(self) -> bytes:
        """紧凑二进制：首字节为精度，其后为寄存器内容。"""
        return bytes([self.precision]) + bytes(self.registers)

    @classmethod
    def from_bytes(
        cls,
        payload: bytes,
        hash_fn: Optional[Callable[[bytes], int]] = hash64,
    ) -> "HyperLogLog":
        if len(payload) < 1:
            raise ValueError("empty payload")
        precision = payload[0]
        sketch = cls(precision, hash_fn)
        if len(payload) != 1 + sketch.m:
            raise ValueError(
                f"payload length {len(payload)} does not match precision {precision}"
            )
        sketch.registers = bytearray(payload[1:])
        return sketch

    def __repr__(self) -> str:
        return f"HyperLogLog(precision={self.precision}, estimate={len(self)})"


if __name__ == "__main__":
    # 简单演示：与精确去重计数对比
    for n in (100, 1_000, 10_000, 100_000):
        sketch = HyperLogLog(precision=12)
        sketch.add_all(f"user-{i}" for i in range(n))
        est = len(sketch)
        print(
            f"exact={n:>7}  hll={est:>7}  error={abs(est - n) / n:.2%}  "
            f"memory={len(sketch.to_bytes())} bytes"
        )
