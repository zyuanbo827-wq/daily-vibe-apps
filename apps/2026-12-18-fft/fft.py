"""快速傅里叶变换（FFT）零依赖实现。

包含：
- dft / idft：朴素 O(n^2) 离散傅里叶变换，用于对照与教学；
- fft / ifft：迭代式 Cooley-Tukey radix-2，O(n log n)，输入长度若非 2 的幂
  会自动补零到下一个 2 的幂；
- rfft / rfftfreq：实信号单边频谱与对应频率；
- fftfreq：全频段 bin 频率（与 numpy.fft.fftfreq 同构）。

仅使用 Python 标准库 cmath / math，支持实数与复数输入。
"""

from __future__ import annotations

import cmath
import math
from typing import List, Sequence, Union

Number = Union[int, float, complex]
TWO_PI = 2.0 * math.pi


def next_power_of_two(n: int) -> int:
    """返回不小于 n 的最小 2 的幂；n<=0 时返回 1。"""
    if n <= 1:
        return 1
    return 1 << (n - 1).bit_length()


def is_power_of_two(n: int) -> bool:
    return n >= 1 and (n & (n - 1)) == 0


def _to_complex(data: Sequence[Number]) -> List[complex]:
    return [complex(v) for v in data]


# ---- 朴素 DFT ----
def dft(x: Sequence[Number]) -> List[complex]:
    """朴素离散傅里叶变换：X[k] = sum_n x[n] exp(-2πi kn/N)。"""
    n = len(x)
    if n == 0:
        return []
    a = _to_complex(x)
    return [
        sum(
            (a[m] * cmath.exp(-1j * TWO_PI * k * m / n) for m in range(n)),
            0j,
        )
        for k in range(n)
    ]


def idft(X: Sequence[Number]) -> List[complex]:
    """朴素逆离散傅里叶变换。"""
    n = len(X)
    if n == 0:
        return []
    a = _to_complex(X)
    return [
        sum(
            (a[m] * cmath.exp(1j * TWO_PI * k * m / n) for m in range(n)),
            0j,
        )
        / n
        for k in range(n)
    ]


# ---- 迭代式 radix-2 FFT ----
def _fft_radix2(a: List[complex], inverse: bool = False) -> List[complex]:
    n = len(a)
    # 位反转（bit-reversal）排列
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]

    sign = 1.0 if inverse else -1.0
    length = 2
    while length <= n:
        wlen = cmath.exp(sign * 1j * TWO_PI / length)
        half = length >> 1
        for start in range(0, n, length):
            w = 1 + 0j
            for k in range(half):
                u = a[start + k]
                v = a[start + k + half] * w
                a[start + k] = u + v
                a[start + k + half] = u - v
                w *= wlen
        length <<= 1

    if inverse:
        for i in range(n):
            a[i] /= n
    return a


def fft(x: Sequence[Number]) -> List[complex]:
    """计算 FFT；非 2 的幂长度自动补零，返回补零后的频谱。"""
    if not x:
        return []
    padded = _to_complex(x)
    target = next_power_of_two(len(padded))
    padded.extend([0j] * (target - len(padded)))
    return _fft_radix2(padded, inverse=False)


def ifft(X: Sequence[Number]) -> List[complex]:
    """计算逆 FFT；输入长度须为 2 的幂（fft 的输出天然满足）。"""
    if not X:
        return []
    a = _to_complex(X)
    if not is_power_of_two(len(a)):
        raise ValueError("ifft input length must be a power of two")
    return _fft_radix2(a, inverse=True)


# ---- 实信号便捷接口 ----
def rfft(x: Sequence[Number]) -> List[complex]:
    """实信号单边频谱，返回长度 N/2+1（含 Nyquist）。"""
    spectrum = fft(x)
    return spectrum[: len(spectrum) // 2 + 1]


def magnitude(X: Sequence[complex]) -> List[float]:
    """返回复数频谱的幅度（模）。"""
    return [abs(v) for v in X]


def fftfreq(n: int, d: float = 1.0) -> List[float]:
    """返回 n 点 FFT 各 bin 的频率；d 为采样间隔（秒）。"""
    if n <= 0:
        return []
    if d <= 0:
        raise ValueError("sample spacing d must be positive")
    base = n // 2
    return [
        (k if k < base else k - n) / (n * d)
        for k in range(n)
    ]


def rfftfreq(n: int, d: float = 1.0) -> List[float]:
    """返回 rfft 各 bin 对应的频率（0 到 Nyquist）。"""
    if n <= 0:
        return []
    if d <= 0:
        raise ValueError("sample spacing d must be positive")
    return [k / (n * d) for k in range(n // 2 + 1)]


def _demo() -> None:
    # 采样：8 点、采样间隔 1，信号含直流与一个 1 周期余弦
    n = 8
    signal = [1.0 + math.cos(TWO_PI * k / n) for k in range(n)]
    spectrum = fft(signal)
    print("signal   :", [round(v, 3) for v in signal])
    print("|FFT|    :", [round(abs(v), 3) for v in spectrum])
    print("freqs    :", fftfreq(n))
    recovered = ifft(spectrum)
    print("ifft err :", max(abs(recovered[i] - signal[i]) for i in range(n)))
    print("rfft len :", len(rfft(signal)))


if __name__ == "__main__":
    _demo()
