#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HyperLogLog 的 unittest 覆盖：哈希性质、寄存器语义、估计、合并、序列化。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from hyperloglog import (  # noqa: E402
    HyperLogLog,
    hash64,
    splitmix64,
    MASK64,
)


class HashFunctionTests(unittest.TestCase):
    def test_splitmix64_known_vector(self):
        # 标准 splitmix64 从 state=0 推进一次的已知输出
        self.assertEqual(splitmix64(0), 0xE220A8397B1DCDAF)

    def test_splitmix64_stays_64bit_and_distinct(self):
        seen = set()
        for x in range(1000):
            y = splitmix64(x)
            self.assertLessEqual(y, MASK64)
            self.assertGreaterEqual(y, 0)
            seen.add(y)
        self.assertEqual(len(seen), 1000)

    def test_splitmix64_avalanche(self):
        # 相邻输入的输出应有充分的位翻转（64 位下经验上约一半）
        flips = [
            (splitmix64(x) ^ splitmix64(x + 1)).bit_count()
            for x in range(200)
        ]
        self.assertGreater(min(flips), 8)
        self.assertLess(max(flips), 60)

    def test_hash64_known_and_stable(self):
        self.assertEqual(hash64(b"abc"), 0x29E32C04EC3F9C30)
        self.assertEqual(hash64(b""), 0xC3817C016BA4FF30)
        self.assertEqual(hash64(b"abc"), hash64(b"abc"))

    def test_hash64_distinguishes_inputs(self):
        values = {hash64(str(i).encode()) for i in range(5000)}
        self.assertEqual(len(values), 5000)


class RegisterSemanticsTests(unittest.TestCase):
    def setUp(self):
        # 用可控哈希精确验证 index / rank
        self.s = HyperLogLog(precision=4)

    def test_precision_validation(self):
        for bad in (3, 17, 0, -1):
            with self.assertRaises(ValueError):
                HyperLogLog(bad)
        for good in (4, 10, 16):
            self.assertEqual(HyperLogLog(good).m, 1 << good)

    def test_empty_estimate_is_zero(self):
        self.assertEqual(self.s.estimate(), 0.0)
        self.assertEqual(len(self.s), 0)

    def test_rank_and_index_with_injected_hash(self):
        values = [
            (16, 0, 1),    # index=0, word=1, rank=1
            (256, 0, 5),   # word=16 -> trailing zeros 4 -> rank 5
            (1, 1, 61),    # word=0 -> rank = 64-4+1
        ]
        for h, expected_index, expected_rank in values:
            sketch = HyperLogLog(precision=4, hash_fn=lambda _b, h=h: h)
            sketch.add("x")
            self.assertEqual(sketch.registers[expected_index], expected_rank)
            self.assertEqual(sketch.registers.count(0), 15)

    def test_register_keeps_max_rank(self):
        sketch = HyperLogLog(precision=4, hash_fn=lambda _b: 16)   # rank 1
        sketch.add("a")
        sketch._hash_fn = lambda _b: 256                           # rank 5
        sketch.add("b")
        sketch._hash_fn = lambda _b: 16                            # rank 1 不覆盖
        sketch.add("c")
        self.assertEqual(sketch.registers[0], 5)

    def test_repeated_add_does_not_change(self):
        sketch = HyperLogLog(precision=8)
        for _ in range(100):
            sketch.add("same-item")
        self.assertEqual(len(sketch), 1)
        self.assertEqual(sketch.registers.count(0), sketch.m - 1)

    def test_mixed_input_types(self):
        sketch = HyperLogLog(precision=8)
        sketch.add("text")
        sketch.add(b"bytes")
        sketch.add(12345)
        sketch.add_all([1, 2, 3])
        self.assertEqual(len(sketch), 6)


class EstimateAccuracyTests(unittest.TestCase):
    def test_linear_counting_branch(self):
        # 小基数且存在空寄存器，应走线性计数分支并接近精确值
        sketch = HyperLogLog(precision=12)
        sketch.add_all(f"k{i}" for i in range(50))
        self.assertGreater(sketch.registers.count(0), 0)
        self.assertAlmostEqual(len(sketch), 50, delta=5)

    def test_accuracy_across_scales(self):
        cases = [(100, 0.10), (1000, 0.10), (10000, 0.08), (100000, 0.05)]
        for n, tolerance in cases:
            with self.subTest(n=n):
                sketch = HyperLogLog(precision=12)
                sketch.add_all(f"user-{i}" for i in range(n))
                est = len(sketch)
                self.assertLess(abs(est - n) / n, tolerance)

    def test_higher_precision_is_better(self):
        low = HyperLogLog(precision=8)
        high = HyperLogLog(precision=14)
        low.add_all(f"v{i}" for i in range(20000))
        high.add_all(f"v{i}" for i in range(20000))
        err_low = abs(len(low) - 20000) / 20000
        err_high = abs(len(high) - 20000) / 20000
        self.assertLess(err_high, err_low + 0.02)


class MergeTests(unittest.TestCase):
    def test_merge_matches_register_max(self):
        a = HyperLogLog(precision=10)
        b = HyperLogLog(precision=10)
        a.add_all(f"a-{i}" for i in range(1000))
        b.add_all(f"b-{i}" for i in range(1000))
        expected = bytearray(
            max(x, y) for x, y in zip(a.registers, b.registers)
        )
        a.merge(b)
        self.assertEqual(a.registers, expected)

    def test_union_estimate(self):
        a = HyperLogLog(precision=12)
        b = HyperLogLog(precision=12)
        a.add_all(str(i) for i in range(5000))
        b.add_all(str(i) for i in range(3000, 10000))  # 2000 重叠
        a.merge(b)
        self.assertAlmostEqual(len(a), 10000, delta=800)

    def test_merge_rejects_mismatch(self):
        with self.assertRaises(ValueError):
            HyperLogLog(precision=10).merge(HyperLogLog(precision=11))
        with self.assertRaises(TypeError):
            HyperLogLog(precision=10).merge("not a sketch")

    def test_copy_is_independent(self):
        a = HyperLogLog(precision=10)
        a.add("x")
        clone = a.copy()
        clone.add("y")
        self.assertNotEqual(a.registers, clone.registers)
        self.assertEqual(len(a), 1)


class SerializationTests(unittest.TestCase):
    def test_roundtrip_preserves_state(self):
        sketch = HyperLogLog(precision=11)
        sketch.add_all(f"s{i}" for i in range(3000))
        payload = sketch.to_bytes()
        self.assertEqual(len(payload), 1 + sketch.m)
        restored = HyperLogLog.from_bytes(payload)
        self.assertEqual(restored.precision, 11)
        self.assertEqual(restored.registers, sketch.registers)
        self.assertEqual(restored.estimate(), sketch.estimate())

    def test_corrupt_payload_rejected(self):
        with self.assertRaises(ValueError):
            HyperLogLog.from_bytes(b"")
        good = HyperLogLog(precision=8).to_bytes()
        with self.assertRaises(ValueError):
            HyperLogLog.from_bytes(good[:-1])
        with self.assertRaises(ValueError):
            HyperLogLog.from_bytes(bytes([20]) + b"\x00" * 100)


if __name__ == "__main__":
    unittest.main(verbosity=2)
