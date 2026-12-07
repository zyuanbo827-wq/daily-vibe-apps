# 2026-12-07 Snowflake ID 生成器

零依赖的 **Snowflake 分布式唯一 ID 生成器**，仅使用 Python 3.13 标准库，支持毫秒级趋势递增、时钟回拨检测与多线程并发。

## 功能

- 生成 64 bit 全局唯一 ID，单节点每毫秒最多 4096 个，序列号耗尽后自动等待下一毫秒；
- 可从 ID 反向解析出毫秒时间戳（含 UTC `datetime`）、数据中心 ID、机器 ID、序列号；
- 时钟回拨保护：默认直接抛出 `ClockMovedBackError`，也可配置容忍毫秒数等待追平；
- 线程安全；时钟与 sleep 均可注入，便于确定性测试。

## 64 位布局

```text
 1 bit      41 bit 毫秒时间戳          5 bit       5 bit        12 bit
 符号位  (相对 epoch，约 69.7 年)    数据中心 ID   机器 ID      序列号
   0    | 0..2^41-1                 | 0..31      | 0..31      | 0..4095
        bit 63                     bit 22       bit 17       bit 12..0
```

组装公式：

```text
id = (当前毫秒 - epoch) << 22 | datacenter_id << 17 | worker_id << 12 | sequence
```

默认 epoch 为 `2020-01-01T00:00:00Z`（`1577836800000`），可在构造时替换。

## 运行方式

运行全部单元测试（18 个用例）：

```powershell
cd apps/2026-12-07-snowflake-id
python -m unittest test_snowflake -v
```

快速体验：

```python
from snowflake import SnowflakeGenerator

gen = SnowflakeGenerator(worker_id=7, datacenter_id=3)
new_id = gen.next_id()
print(new_id)
print(SnowflakeGenerator.as_bits(new_id))
print(gen.parse(new_id))
print(gen.parse(new_id).datetime_utc)
```

## 实现要点

- **时间源**：使用 `time.time_ns() // 1_000_000` 取毫秒，避免 `time.time()` 浮点精度问题；
- **并发控制**：`threading.Lock` 保护“上次时间戳 + 序列号”临界区，保证多线程下 ID 不重复；
- **同毫秒序列**：序列号 `(seq + 1) & 4095` 自然回绕，回绕到 0 表示本毫秒耗尽，进入下一毫秒后从 0 开始；
- **时钟回拨**：区分“容忍内等待”与“超容忍报错”，等待后仍未追平则保守抛错，避免重复 ID；
- **容量校验**：相对时间戳为负（当前时间早于 epoch）或超过 41 bit 上限时抛出 `SnowflakeError`；
- **依赖注入**：`time_func` / `sleep_func` 可替换为虚拟时钟，测试无需真实等待即可覆盖溢出与回拨边界。

## 适用场景与对比

| 维度 | Snowflake ID | UUID v4 |
|---|---|---|
| 长度 | 64 bit，可直接存 `BIGINT` | 128 bit，通常以字符串存储 |
| 有序性 | 按时间趋势递增，利于数据库索引 | 随机，索引页分裂明显 |
| 内嵌信息 | 含时间戳与机器标识，可解析 | 不含业务信息 |
| 依赖 | 需要时钟与节点编号分配 | 本地生成，无协调 |

适用于订单号、消息 ID、数据库主键等需要紧凑、有序且可追溯的场景；多节点部署时需为每个实例分配唯一的 `datacenter_id / worker_id` 组合。
