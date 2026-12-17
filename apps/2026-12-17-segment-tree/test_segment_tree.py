"""segment_tree 的单元测试。"""

import random
import unittest
from functools import reduce

from segment_tree import (
    MAX_IDENTITY,
    MIN_IDENTITY,
    SUM_IDENTITY,
    SegmentTree,
)


class TestSumTree(unittest.TestCase):
    def test_build_and_full_prod(self):
        data = [3, -1, 4, 1, 5, 9, -2, 6]
        seg = SegmentTree.sum_tree(data)
        self.assertEqual(seg.all_prod(), sum(data))
        self.assertEqual(len(seg), 8)

    def test_subrange_prod(self):
        data = [3, -1, 4, 1, 5, 9, -2, 6]
        seg = SegmentTree.sum_tree(data)
        self.assertEqual(seg.prod(2, 6), 4 + 1 + 5 + 9)
        self.assertEqual(seg.prod(0, 1), 3)
        self.assertEqual(seg.prod(7, 8), 6)
        self.assertEqual(seg.prod(0, 8), sum(data))

    def test_empty_range_returns_identity(self):
        seg = SegmentTree.sum_tree([1, 2, 3])
        self.assertEqual(seg.prod(2, 2), SUM_IDENTITY)

    def test_point_update(self):
        data = [3, -1, 4, 1, 5, 9, -2, 6]
        seg = SegmentTree.sum_tree(data)
        seg.set(2, 40)
        self.assertEqual(seg.get(2), 40)
        self.assertEqual(seg.all_prod(), sum(data) - 4 + 40)
        self.assertEqual(seg.prod(2, 4), 41)

    def test_magic_getset(self):
        seg = SegmentTree.sum_tree([1, 2, 3])
        self.assertEqual(seg[1], 2)
        seg[1] = 10
        self.assertEqual(seg[1], 10)
        self.assertEqual(seg.all_prod(), 14)


class TestMinMaxTree(unittest.TestCase):
    def test_min_tree(self):
        data = [3, -1, 4, 1, 5, 9, -2, 6]
        seg = SegmentTree.min_tree(data)
        self.assertEqual(seg.all_prod(), -2)
        self.assertEqual(seg.prod(2, 6), 1)
        self.assertEqual(seg.identity, MIN_IDENTITY)

    def test_max_tree(self):
        data = [3, -1, 4, 1, 5, 9, -2, 6]
        seg = SegmentTree.max_tree(data)
        self.assertEqual(seg.all_prod(), 9)
        self.assertEqual(seg.prod(0, 3), 4)
        self.assertEqual(seg.identity, MAX_IDENTITY)

    def test_min_after_update(self):
        seg = SegmentTree.min_tree([5, 2, 8])
        seg.set(1, 20)
        self.assertEqual(seg.all_prod(), 5)


class TestCustomMonoid(unittest.TestCase):
    def test_noncommutative_string_concat(self):
        seg = SegmentTree(["a", "b", "c", "d"], lambda a, b: a + b, "")
        self.assertEqual(seg.all_prod(), "abcd")
        self.assertEqual(seg.prod(1, 4), "bcd")
        self.assertEqual(seg.prod(0, 2), "ab")
        self.assertEqual(seg.prod(2, 2), "")

    def test_product_monoid(self):
        data = [2, 3, 4, 5]
        seg = SegmentTree(data, lambda a, b: a * b, 1)
        self.assertEqual(seg.all_prod(), 120)
        self.assertEqual(seg.prod(1, 3), 12)

    def test_string_order_preserved_after_update(self):
        seg = SegmentTree(["x", "y", "z"], lambda a, b: a + b, "")
        seg.set(0, "X")
        self.assertEqual(seg.all_prod(), "Xyz")
        self.assertEqual(seg.prod(0, 2), "Xy")


class TestEdgeCases(unittest.TestCase):
    def test_empty_tree(self):
        seg = SegmentTree.sum_tree([])
        self.assertEqual(len(seg), 0)
        self.assertEqual(seg.all_prod(), SUM_IDENTITY)
        self.assertEqual(seg.prod(0, 0), SUM_IDENTITY)

    def test_single_element(self):
        seg = SegmentTree.sum_tree([7])
        self.assertEqual(seg.all_prod(), 7)
        self.assertEqual(seg.prod(0, 1), 7)
        seg.set(0, 11)
        self.assertEqual(seg.all_prod(), 11)

    def test_non_power_of_two_sizes(self):
        for n in (1, 2, 3, 5, 6, 7, 9, 13):
            data = [(i * 7) % 11 - 5 for i in range(n)]
            seg = SegmentTree.sum_tree(data)
            for l in range(n + 1):
                for r in range(l, n + 1):
                    self.assertEqual(
                        seg.prod(l, r),
                        sum(data[l:r]),
                        msg=f"n={n} range=[{l},{r})",
                    )

    def test_repeated_updates(self):
        data = list(range(10))
        seg = SegmentTree.sum_tree(data)
        for pos in range(10):
            seg.set(pos, pos * pos)
        self.assertEqual(seg.all_prod(), sum(i * i for i in range(10)))
        self.assertEqual(seg.prod(3, 7), sum(i * i for i in range(3, 7)))


class TestErrors(unittest.TestCase):
    def setUp(self):
        self.seg = SegmentTree.sum_tree([1, 2, 3, 4])

    def test_get_out_of_range(self):
        with self.assertRaises(IndexError):
            self.seg.get(4)
        with self.assertRaises(IndexError):
            self.seg.get(-1)

    def test_set_out_of_range(self):
        with self.assertRaises(IndexError):
            self.seg.set(4, 0)
        with self.assertRaises(IndexError):
            self.seg.set(-1, 0)

    def test_prod_invalid_range(self):
        with self.assertRaises(IndexError):
            self.seg.prod(1, 5)
        with self.assertRaises(IndexError):
            self.seg.prod(-1, 2)
        with self.assertRaises(IndexError):
            self.seg.prod(2, 1)

    def test_bool_index_rejected(self):
        with self.assertRaises(TypeError):
            self.seg.get(True)
        with self.assertRaises(TypeError):
            self.seg.set(False, 9)

    def test_non_callable_op(self):
        with self.assertRaises(TypeError):
            SegmentTree([1, 2], None, 0)


class TestRandomizedAgainstBruteForce(unittest.TestCase):
    def test_random_queries_and_updates(self):
        rng = random.Random(20261217)
        data = [rng.randint(-50, 50) for _ in range(37)]
        seg = SegmentTree.sum_tree(data)
        brute = list(data)

        for _ in range(300):
            kind = rng.randint(0, 1)
            if kind == 0:
                pos = rng.randrange(len(brute))
                value = rng.randint(-50, 50)
                seg.set(pos, value)
                brute[pos] = value
            else:
                l = rng.randrange(len(brute) + 1)
                r = rng.randrange(l, len(brute) + 1)
                self.assertEqual(seg.prod(l, r), sum(brute[l:r]))

        self.assertEqual(seg.all_prod(), reduce(lambda a, b: a + b, brute, 0))
        self.assertEqual(seg.all_prod(), seg.prod(0, len(brute)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
