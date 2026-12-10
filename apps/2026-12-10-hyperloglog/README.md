# HyperLogLog 基数估计器（2026-12-10）

零依赖（Python 标准库）实现的 **HyperLogLog** 概率数据结构，用于在固定内存下估计海量数据的去重基数（distinct count），对应 Redis `PFCOUNT` / `PFADD` / `PFMERGE` 的底层算法。

## 功能

- 可配置精度 `p ∈ [4, 16]`，寄存器数 `m = 2^p`，内存固定为 `m + 1` 字节，与元素总量无关
- 元素写入、基数估计、同精度草图合并（并集语义）、紧凑二进制序列化
- 内置稳定的 64 位哈希（FNV-1a + splitmix64 finalizer），跨进程结果一致，不依赖 Python 带随机化的内置 `hash()`
- 小基数区间自动切换线性计数（linear counting）修正偏差
- 支持 `str` / `bytes` / `int` 等多种输入类型，哈希函数可注入，便于测试

## 运行方式

```powershell
# 演示：与精确去重计数对比误差
python hyperloglog.py

# 单元测试（20 个用例）
python -m unittest test_hyperloglog -v
```

代码内调用：

```python
from hyperloglog import HyperLogLog

sketch = HyperLogLog(precision=12)
sketch.add_all(f"user-{i}" for i in range(100_000))
print(len(sketch))                 # 约 100000，标准误差约 1.6%

payload = sketch.to_bytes()       # 持久化 / 网络传输
restored = HyperLogLog.from_bytes(payload)

other = HyperLogLog(precision=12)
sketch.merge(other)               # 并集基数
```

## 实现要点

1. **64 位布局**：哈希低 `p` 位定位寄存器，剩余位中第一个 1 的位置（rank，即 trailing-zero 数 + 1）写入寄存器并保留最大值；剩余位全 0 时 rank 取 `64 - p + 1`。
2. **调和平均估计**：`raw = α·m² / Σ 2^(-M[j])`，常数 `α` 按 `m` 取 0.673 / 0.697 / 0.709 / `0.7213/(1+1.079/m)`。
3. **偏差修正**：当 `raw ≤ 2.5m` 且存在空寄存器时，改用 `m·ln(m/zeros)` 线性计数；64 位哈希下大基数负修正阈值不会触及，故省略。
4. **哈希设计**：FNV-1a 逐字节扩散，再经 splitmix64 混合保证雪崩，测试中以标准 splitmix64 已知向量和位翻转统计验证。
5. **合并与序列化**：合并即寄存器逐位取 max；序列化格式为「首字节精度 + 寄存器字节」，并校验长度一致性。

## 误差与精度

理论标准误差约 `1.04 / √m`：

| 精度 p | 寄存器数 m | 内存 | 标准误差 |
|---|---|---|---|
| 8 | 256 | 257 B | ~6.5% |
| 10 | 1024 | 1025 B | ~3.3% |
| 12 | 4096 | 4097 B | ~1.6% |
| 14 | 16384 | 16385 B | ~0.8% |

实测 `p=12` 下 100 / 1k / 1 万 / 10 万元素的误差分别为 0.00% / 1.10% / 0.06% / 1.67%。

## 与精确计数的取舍

HyperLogLog 牺牲精确性换取固定内存与可合并性，适合 UV 统计、大规模去重监控等场景；需要精确结果或集合成员回查时应使用 `set` 或 Bloom Filter 等结构。
