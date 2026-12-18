# 2026-12-18 FFT 快速傅里叶变换

一个**零依赖**的傅里叶变换工具：同时提供朴素 O(n²) DFT 与迭代式 Cooley-Tukey
radix-2 FFT（O(n log n)），仅用标准库 `cmath` / `math`，支持实数与复数输入，
可用于信号频谱分析与教学。

## 功能

- `fft(x)` / `ifft(X)`：快速正/逆变换；输入长度非 2 的幂时**自动补零**到下一个
  2 的幂，逆变换可无损还原原始样本；
- `dft(x)` / `idft(X)`：朴素 O(n²) 实现，作为对照基准与教学参考；
- `rfft(x)`：实信号单边频谱（长度 N/2+1，含 Nyquist）；
- `magnitude(X)`：复数频谱幅度；
- `fftfreq(n, d)` / `rfftfreq(n, d)`：各 bin 对应频率（与 `numpy.fft.fftfreq`
  同构，Nyquist bin 取负号），`d` 为采样间隔；
- 工具函数 `next_power_of_two` / `is_power_of_two`。

## 运行方式

```powershell
# 演示
python fft.py

# 单元测试（19 个用例）
python -m unittest test_fft -v
```

## 实现要点

1. **位反转排列**：先按 bit-reversal 重排样本，使后续蝶形运算可在连续内存上进行。
2. **蝶形分层合并**：对长度 2,4,8,… 逐层计算，每级用旋转因子
   `w = exp(∓2πi/len)` 做蝶形 `u±v·w`，整体 O(n log n)。
3. **逆变换**：旋转因子取正号并在末尾除以 N；实现中通过 `inverse` 开关复用同一函数。
4. **自动补零**：非 2 幂长度尾部补 0，不改变原有频谱，仅提高频率采样密度。
5. **数值验证**：FFT 与朴素 DFT 逐点对比、Parseval 能量守恒、线性性质、
   逆变换往返误差约 1e-16（机器精度）。

## 适用场景

周期信号频率成分分析、滤波与卷积的频域实现、音频/振动/生物医学信号（如 ECG、
EEG）的频谱观察，以及理解分治与复数旋转因子的教学场景。
