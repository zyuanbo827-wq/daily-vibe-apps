# -*- coding: utf-8 -*-
"""kalman.py 的单元测试，仅使用标准库 unittest。"""

import math
import random
import unittest

import kalman as kf
from kalman import (
    KalmanFilter,
    KalmanFilter1D,
    identity,
    inverse,
    matadd,
    matmul,
    matvec,
    matsub,
    transpose,
    vadd,
    vsub,
    zeros,
)


class MatrixToolsTest(unittest.TestCase):
    def test_zeros_and_identity(self):
        z = zeros(2, 3)
        self.assertEqual(z, [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]])
        self.assertEqual(identity(3), [[1, 0, 0], [0, 1, 0], [0, 0, 1]])

    def test_zeros_rejects_bad_dimensions(self):
        with self.assertRaises(ValueError):
            zeros(0, 3)
        with self.assertRaises(ValueError):
            zeros(2, -1)

    def test_transpose(self):
        self.assertEqual(transpose([[1, 2, 3], [4, 5, 6]]),
                         [[1, 4], [2, 5], [3, 6]])

    def test_matmul_golden(self):
        a = [[1, 2], [3, 4], [5, 6]]
        b = [[7, 8, 9], [10, 11, 12]]
        expected = [
            [27, 30, 33],
            [61, 68, 75],
            [95, 106, 117],
        ]
        self.assertEqual(matmul(a, b), expected)

    def test_matmul_shape_mismatch(self):
        with self.assertRaises(ValueError):
            matmul([[1, 2]], [[1, 2]])

    def test_matadd_matsub(self):
        a = [[1, 2], [3, 4]]
        b = [[5, 6], [7, 8]]
        self.assertEqual(matadd(a, b), [[6, 8], [10, 12]])
        self.assertEqual(matsub(b, a), [[4, 4], [4, 4]])
        with self.assertRaises(ValueError):
            matadd(a, [[1, 2, 3]])

    def test_inverse_2x2_golden(self):
        # [[4,7],[2,6]] 的行列式为 10，逆矩阵 = 1/10 * [[6,-7],[-2,4]]
        inv = inverse([[4.0, 7.0], [2.0, 6.0]])
        expected = [[0.6, -0.7], [-0.2, 0.4]]
        for i in range(2):
            for j in range(2):
                self.assertAlmostEqual(inv[i][j], expected[i][j])

    def test_inverse_identity_relation(self):
        a = [[2.0, 1.0, 0.0], [1.0, 3.0, 1.0], [0.0, 1.0, 2.0]]
        product = matmul(a, inverse(a))
        for i in range(3):
            for j in range(3):
                target = 1.0 if i == j else 0.0
                self.assertAlmostEqual(product[i][j], target, places=10)

    def test_inverse_singular_and_non_square(self):
        with self.assertRaises(ValueError):
            inverse([[1.0, 2.0], [2.0, 4.0]])
        with self.assertRaises(ValueError):
            inverse([[1.0, 2.0, 3.0]])

    def test_matvec_and_vector_ops(self):
        self.assertEqual(matvec([[1, 2], [3, 4]], [5, 6]), [17, 39])
        self.assertEqual(vadd([1, 2], [3, 4]), [4, 6])
        self.assertEqual(vsub([1, 2], [3, 4]), [-2, -2])
        with self.assertRaises(ValueError):
            matvec([[1, 2]], [1, 2, 3])

    def test_invalid_matrix_rejected(self):
        with self.assertRaises(ValueError):
            transpose([[1, 2], [3]])
        with self.assertRaises(ValueError):
            matmul([], [])


class KalmanFilter1DTest(unittest.TestCase):
    def test_negative_variance_rejected(self):
        with self.assertRaises(ValueError):
            KalmanFilter1D(0, -1, 1, 1)
        with self.assertRaises(ValueError):
            KalmanFilter1D(0, 1, -1, 1)

    def test_single_update_golden(self):
        filt = KalmanFilter1D(x=0.0, P=10.0, Q=0.0, R=1.0)
        self.assertAlmostEqual(filt.gain, 10.0 / 11.0)
        filt.update(5.0)
        self.assertAlmostEqual(filt.x, 50.0 / 11.0)
        self.assertAlmostEqual(filt.P, 10.0 / 11.0)

    def test_perfect_measurement(self):
        filt = KalmanFilter1D(x=0.0, P=10.0, Q=0.0, R=0.0)
        filt.update(7.0)
        self.assertAlmostEqual(filt.x, 7.0)
        self.assertAlmostEqual(filt.P, 0.0)

    def test_predict_grows_uncertainty(self):
        filt = KalmanFilter1D(x=5.0, P=2.0, Q=3.0, R=1.0)
        filt.predict(u=4.0)
        self.assertAlmostEqual(filt.x, 9.0)
        self.assertAlmostEqual(filt.P, 5.0)

    def test_zero_uncertainty_update_raises(self):
        filt = KalmanFilter1D(x=1.0, P=0.0, Q=0.0, R=0.0)
        with self.assertRaises(ZeroDivisionError):
            filt.update(2.0)

    def test_convergence_to_constant_truth(self):
        # 测量恒等于真值，估计应单调逼近真值，且 P 持续下降。
        filt = KalmanFilter1D(x=0.0, P=100.0, Q=0.0, R=1.0)
        prev_p = filt.P
        for _ in range(30):
            filt.predict()
            filt.update(8.0)
            self.assertLess(filt.P, prev_p)
            prev_p = filt.P
        # Q=0 时误差按约 1/n 衰减，30 轮后已非常接近真值。
        self.assertLess(abs(filt.x - 8.0), 0.01)

    def test_noisy_estimation_with_seed(self):
        rng = random.Random(123)
        filt = KalmanFilter1D(x=0.0, P=1000.0, Q=0.0, R=1.0)
        for _ in range(80):
            z = 10.0 + rng.gauss(0.0, 1.0)
            filt.predict()
            filt.update(z)
        self.assertLess(abs(filt.x - 10.0), 0.3)
        self.assertLess(filt.P, 0.05)


class KalmanFilterNDTest(unittest.TestCase):
    def _make_1x1(self, x, p, q, r):
        return KalmanFilter(
            x=[x], P=[[p]], F=[[1.0]], H=[[1.0]],
            Q=[[q]], R=[[r]],
        )

    def test_dimension_validation(self):
        with self.assertRaises(ValueError):
            KalmanFilter(x=[0, 0], P=[[1, 0]], F=[[1, 0], [0, 1]],
                         H=[[1, 0]], Q=[[1, 0], [0, 1]], R=[[1]])
        with self.assertRaises(ValueError):
            KalmanFilter(x=[0, 0], P=[[1, 0], [0, 1]],
                         F=[[1, 0], [0, 1]], H=[[1]],
                         Q=[[1, 0], [0, 1]], R=[[1]])

    def test_measurement_length_validation(self):
        filt = self._make_1x1(0, 1, 0, 1)
        with self.assertRaises(ValueError):
            filt.update([1.0, 2.0])

    def test_matches_1d_filter(self):
        nd = self._make_1x1(0.0, 10.0, 0.0, 1.0)
        one = KalmanFilter1D(0.0, 10.0, 0.0, 1.0)
        rng = random.Random(9)
        for _ in range(20):
            z = 5.0 + rng.gauss(0.0, 1.0)
            nd.predict()
            nd.update([z])
            one.predict()
            one.update(z)
            self.assertAlmostEqual(nd.x[0], one.x, places=10)
            self.assertAlmostEqual(nd.P[0][0], one.P, places=10)

    def test_perfect_observation_converges(self):
        filt = self._make_1x1(0.0, 100.0, 0.0, 0.0001)
        for _ in range(10):
            filt.predict()
            filt.update([3.5])
        self.assertAlmostEqual(filt.x[0], 3.5, places=3)

    def test_2d_tracking_accuracy(self):
        dt = 1.0
        filt = KalmanFilter(
            x=[0.0, 0.0],
            P=[[100.0, 0.0], [0.0, 100.0]],
            F=[[1.0, dt], [0.0, 1.0]],
            H=[[1.0, 0.0]],
            Q=[[0.001, 0.0], [0.0, 0.001]],
            R=[[1.0]],
        )
        rng = random.Random(7)
        true_pos, true_vel = 0.0, 2.0
        for _ in range(20):
            true_pos += true_vel
            filt.predict()
            filt.update([true_pos + rng.gauss(0.0, 1.0)])
        self.assertLess(abs(filt.x[1] - true_vel), 0.3)
        self.assertLess(abs(filt.x[0] - true_pos), 1.0)

    def test_covariance_stays_symmetric(self):
        filt = KalmanFilter(
            x=[0.0, 0.0],
            P=[[5.0, 0.0], [0.0, 5.0]],
            F=[[1.0, 1.0], [0.0, 1.0]],
            H=[[1.0, 0.0]],
            Q=[[0.1, 0.0], [0.0, 0.1]],
            R=[[1.0]],
        )
        for _ in range(10):
            filt.predict()
            filt.update([1.0])
            self.assertAlmostEqual(filt.P[0][1], filt.P[1][0], places=10)

    def test_predict_with_control_input(self):
        # x = F x + B u，给定确定控制量后状态精确变化。
        filt = KalmanFilter(
            x=[0.0, 0.0],
            P=[[1.0, 0.0], [0.0, 1.0]],
            F=[[1.0, 0.0], [0.0, 1.0]],
            H=[[1.0, 0.0]],
            Q=[[0.0, 0.0], [0.0, 0.0]],
            R=[[1.0]],
        )
        filt.predict(B=[[1.0], [1.0]], u=[3.0])
        self.assertEqual(filt.x, [3.0, 3.0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
