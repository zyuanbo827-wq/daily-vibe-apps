# -*- coding: utf-8 -*-
"""零依赖卡尔曼滤波器（Kalman Filter）。

包含两部分：
1. ``KalmanFilter1D``：标量状态的一维卡尔曼滤波，公式直观，适合入门。
2. ``KalmanFilter``：通用多维卡尔曼滤波，状态转移矩阵 F、观测矩阵 H、
   过程噪声协方差 Q、测量噪声协方差 R 均可配置，矩阵运算全部用标准库实现。

仅使用 Python 标准库（``math``、``random``），无任何第三方依赖。
"""

from __future__ import annotations

import math
import random
from typing import List, Optional, Sequence

Matrix = List[List[float]]
Vector = List[float]


# ---------------------------------------------------------------------------
# 矩阵与向量工具
# ---------------------------------------------------------------------------
def zeros(rows: int, cols: int) -> Matrix:
    if rows <= 0 or cols <= 0:
        raise ValueError("matrix dimensions must be positive")
    return [[0.0 for _ in range(cols)] for _ in range(rows)]


def identity(n: int) -> Matrix:
    result = zeros(n, n)
    for i in range(n):
        result[i][i] = 1.0
    return result


def transpose(a: Matrix) -> Matrix:
    _require_matrix(a)
    return [[a[i][j] for i in range(len(a))] for j in range(len(a[0]))]


def matmul(a: Matrix, b: Matrix) -> Matrix:
    """矩阵乘法 a @ b。"""
    _require_matrix(a)
    _require_matrix(b)
    if len(a[0]) != len(b):
        raise ValueError(
            f"shape mismatch for matmul: {_shape(a)} vs {_shape(b)}"
        )
    rows, inner, cols = len(a), len(b), len(b[0])
    b_t = transpose(b)
    out = zeros(rows, cols)
    for i in range(rows):
        ai = a[i]
        for j in range(cols):
            bj = b_t[j]
            total = 0.0
            for k in range(inner):
                total += ai[k] * bj[k]
            out[i][j] = total
    return out


def matadd(a: Matrix, b: Matrix) -> Matrix:
    _require_matrix(a)
    _require_matrix(b)
    if _shape(a) != _shape(b):
        raise ValueError(f"shape mismatch for add: {_shape(a)} vs {_shape(b)}")
    return [
        [a[i][j] + b[i][j] for j in range(len(a[0]))]
        for i in range(len(a))
    ]


def matsub(a: Matrix, b: Matrix) -> Matrix:
    _require_matrix(a)
    _require_matrix(b)
    if _shape(a) != _shape(b):
        raise ValueError(f"shape mismatch for sub: {_shape(a)} vs {_shape(b)}")
    return [
        [a[i][j] - b[i][j] for j in range(len(a[0]))]
        for i in range(len(a))
    ]


def inverse(a: Matrix) -> Matrix:
    """高斯-约旦消元求逆（带部分主元），仅支持非奇异方阵。"""
    _require_matrix(a)
    n = len(a)
    if len(a[0]) != n:
        raise ValueError("inverse requires a square matrix")
    aug = [row[:] + identity(n)[i] for i, row in enumerate(a)]

    for col in range(n):
        pivot = col
        best = abs(aug[col][col])
        for r in range(col + 1, n):
            if abs(aug[r][col]) > best:
                best = abs(aug[r][col])
                pivot = r
        if best < 1e-15:
            raise ValueError("matrix is singular or nearly singular")
        if pivot != col:
            aug[col], aug[pivot] = aug[pivot], aug[col]

        pivot_value = aug[col][col]
        for j in range(2 * n):
            aug[col][j] /= pivot_value
        for r in range(n):
            if r == col:
                continue
            factor = aug[r][col]
            if factor == 0.0:
                continue
            for j in range(2 * n):
                aug[r][j] -= factor * aug[col][j]

    return [row[n:] for row in aug]


def matvec(a: Matrix, v: Vector) -> Vector:
    """矩阵乘向量 a @ v。"""
    _require_matrix(a)
    if len(a[0]) != len(v):
        raise ValueError(
            f"shape mismatch for matvec: {_shape(a)} vs {len(v)}"
        )
    return [sum(a[i][k] * v[k] for k in range(len(v))) for i in range(len(a))]


def vadd(a: Vector, b: Vector) -> Vector:
    if len(a) != len(b):
        raise ValueError("vector length mismatch for add")
    return [a[i] + b[i] for i in range(len(a))]


def vsub(a: Vector, b: Vector) -> Vector:
    if len(a) != len(b):
        raise ValueError("vector length mismatch for sub")
    return [a[i] - b[i] for i in range(len(a))]


def _require_matrix(a: object) -> None:
    if not a or not isinstance(a, list) or not isinstance(a[0], list):
        raise ValueError("expected a non-empty list-of-lists matrix")
    width = len(a[0])
    if width == 0 or any(len(row) != width for row in a):
        raise ValueError("all matrix rows must be non-empty and equal length")


def _shape(a: Matrix) -> tuple:
    return len(a), len(a[0])


# ---------------------------------------------------------------------------
# 一维卡尔曼滤波
# ---------------------------------------------------------------------------
class KalmanFilter1D:
    """标量状态卡尔曼滤波。

    状态模型 x_k = x_{k-1}（随机游走，过程噪声方差 Q），
    观测模型 z_k = x_k + v（测量噪声方差 R）。
    """

    def __init__(self, x: float, P: float, Q: float, R: float) -> None:
        for name, value in (("P", P), ("Q", Q), ("R", R)):
            if value < 0:
                raise ValueError(f"{name} must be non-negative")
        self.x = float(x)
        self.P = float(P)
        self.Q = float(Q)
        self.R = float(R)

    def predict(self, u: float = 0.0) -> None:
        """预测步：可选控制量 u（如已知的位移）。"""
        self.x += u
        self.P += self.Q

    def update(self, z: float) -> None:
        """更新步：用测量值 z 修正状态。"""
        if self.P + self.R <= 0:
            raise ZeroDivisionError(
                "P + R must be positive to compute Kalman gain"
            )
        gain = self.P / (self.P + self.R)
        residual = z - self.x
        self.x += gain * residual
        self.P *= 1.0 - gain

    @property
    def gain(self) -> float:
        """当前若进行更新会使用的卡尔曼增益。"""
        return self.P / (self.P + self.R)


# ---------------------------------------------------------------------------
# 通用多维卡尔曼滤波
# ---------------------------------------------------------------------------
class KalmanFilter:
    """线性多维卡尔曼滤波。

    参数
    ----
    x: 初始状态向量（长度 n）。
    P: 初始状态协方差（n×n）。
    F: 状态转移矩阵（n×n）。
    H: 观测矩阵（m×n）。
    Q: 过程噪声协方差（n×n）。
    R: 测量噪声协方差（m×m）。
    """

    def __init__(
        self,
        x: Sequence[float],
        P: Matrix,
        F: Matrix,
        H: Matrix,
        Q: Matrix,
        R: Matrix,
    ) -> None:
        self.x: Vector = [float(v) for v in x]
        n = len(self.x)
        self._check_square(P, n, "P")
        self._check_square(F, n, "F")
        self._check_square(Q, n, "Q")
        if len(H[0]) != n:
            raise ValueError("H must have the same number of columns as state")
        m = len(H)
        self._check_square(R, m, "R")
        self.P, self.F, self.H, self.Q, self.R = P, F, H, Q, R
        self._n, self._m = n, m

    def predict(self, B: Optional[Matrix] = None, u: Optional[Vector] = None) -> None:
        """预测步：x = F x (+ B u)，P = F P F^T + Q。"""
        self.x = matvec(self.F, self.x)
        if B is not None and u is not None:
            if len(B[0]) != len(u):
                raise ValueError("B and u dimensions do not match")
            self.x = vadd(self.x, matvec(B, u))
        fp = matmul(self.F, self.P)
        self.P = matadd(matmul(fp, transpose(self.F)), self.Q)

    def update(self, z: Sequence[float]) -> None:
        """更新步：用观测向量 z 修正状态与协方差。"""
        if len(z) != self._m:
            raise ValueError(
                f"measurement length must be {self._m}, got {len(z)}"
            )
        measurement = [float(v) for v in z]
        h_t = transpose(self.H)
        # 创新（残差）及其协方差
        predicted_measurement = matvec(self.H, self.x)
        residual = vsub(measurement, predicted_measurement)
        s = matadd(matmul(matmul(self.H, self.P), h_t), self.R)
        # 卡尔曼增益 K = P H^T S^-1
        gain = matmul(matmul(self.P, h_t), inverse(s))
        self.x = vadd(self.x, matvec(gain, residual))
        i = identity(self._n)
        self.P = matmul(matsub(i, matmul(gain, self.H)), self.P)

    @staticmethod
    def _check_square(mat: Matrix, size: int, name: str) -> None:
        _require_matrix(mat)
        if _shape(mat) != (size, size):
            raise ValueError(f"{name} must be {size}x{size}, got {_shape(mat)}")


# ---------------------------------------------------------------------------
# 演示
# ---------------------------------------------------------------------------
def demo_1d() -> None:
    print("=== 一维：恒定电压估计（真值 10.0 V）===")
    rng = random.Random(42)
    true_voltage = 10.0
    kf = KalmanFilter1D(x=0.0, P=1000.0, Q=0.0, R=1.0)
    estimates = []
    for step in range(50):
        noisy = true_voltage + rng.gauss(0.0, 1.0)
        kf.predict()
        kf.update(noisy)
        estimates.append(kf.x)
    print(f"初始估计 0.0，初始不确定度 P=1000")
    print(f"第 1 次更新后估计: {estimates[0]:.4f}")
    print(f"第 10 次更新后估计: {estimates[9]:.4f}")
    print(f"第 50 次更新后估计: {estimates[-1]:.4f}，P={kf.P:.5f}")
    print(f"最终误差: {abs(estimates[-1] - true_voltage):.4f} V\n")


def demo_2d() -> None:
    print("=== 二维：匀速直线运动跟踪（位置 + 速度）===")
    rng = random.Random(7)
    dt = 1.0
    F = [[1.0, dt], [0.0, 1.0]]
    H = [[1.0, 0.0]]  # 只能观测位置
    Q = [[0.001, 0.0], [0.0, 0.001]]
    R = [[1.0]]
    # 初始猜测：位置 0、速度 0，不确定度较大
    kf = KalmanFilter(
        x=[0.0, 0.0],
        P=[[100.0, 0.0], [0.0, 100.0]],
        F=F, H=H, Q=Q, R=R,
    )
    true_pos, true_vel = 0.0, 2.0
    print("真值: 初始位置 0，速度 2，每秒位置 +2")
    for step in range(1, 11):
        true_pos += true_vel * dt
        measurement = [true_pos + rng.gauss(0.0, 1.0)]
        kf.predict()
        kf.update(measurement)
        if step in (1, 5, 10):
            print(
                f"t={step:2d}  观测位置={measurement[0]:6.2f}  "
                f"估计位置={kf.x[0]:6.2f}  估计速度={kf.x[1]:5.2f}"
            )
    print(f"最终位置误差 {abs(kf.x[0] - true_pos):.3f}，"
          f"速度误差 {abs(kf.x[1] - true_vel):.3f}")


if __name__ == "__main__":
    demo_1d()
    demo_2d()
