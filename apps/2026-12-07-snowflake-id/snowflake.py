"""Snowflake 分布式唯一 ID 生成器（零依赖，仅使用 Python 3.13 标准库）。

64 位 ID 布局（与 Twitter Snowflake 一致）::

    1 bit 符号位 | 41 bit 毫秒时间戳 | 5 bit 数据中心 ID | 5 bit 机器 ID | 12 bit 序列号
        0          相对自定义 epoch      0..31              0..31           每毫秒 0..4095

特性：
- 同一毫秒内通过 12 bit 序列号最多生成 4096 个 ID，序列号耗尽后自动等待下一毫秒；
- 线程安全（内部使用 Lock）；
- 内置时钟回拨检测：默认直接抛出 ``ClockMovedBackError``，也可配置容忍阈值等待追平；
- 时钟与 sleep 均可注入，便于在测试中确定性地验证边界行为。
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone

WORKER_ID_BITS = 5
DATACENTER_ID_BITS = 5
SEQUENCE_BITS = 12

MAX_WORKER_ID = (1 << WORKER_ID_BITS) - 1            # 31
MAX_DATACENTER_ID = (1 << DATACENTER_ID_BITS) - 1    # 31
SEQUENCE_MASK = (1 << SEQUENCE_BITS) - 1             # 4095

WORKER_ID_SHIFT = SEQUENCE_BITS                      # 12
DATACENTER_ID_SHIFT = SEQUENCE_BITS + WORKER_ID_BITS                       # 17
TIMESTAMP_SHIFT = SEQUENCE_BITS + WORKER_ID_BITS + DATACENTER_ID_BITS      # 22

# 默认 epoch：2020-01-01T00:00:00Z 对应的毫秒时间戳
DEFAULT_EPOCH_MS = 1_577_836_800_000
MAX_ELAPSED_MS = (1 << 41) - 1


class SnowflakeError(Exception):
    """Snowflake 生成器相关错误的基类。"""


class ClockMovedBackError(SnowflakeError):
    """系统时钟发生回拨、且超出配置的等待容忍范围时抛出。"""

    def __init__(self, last_ms: int, current_ms: int):
        self.last_ms = last_ms
        self.current_ms = current_ms
        super().__init__(
            f"clock moved backwards by {last_ms - current_ms} ms "
            f"(last={last_ms}, now={current_ms})")


@dataclass(frozen=True)
class ParsedId:
    """解析后的 Snowflake ID 各字段。"""

    timestamp_ms: int
    worker_id: int
    datacenter_id: int
    sequence: int

    @property
    def datetime_utc(self) -> datetime:
        """将毫秒时间戳转换为 UTC 时区的 ``datetime``。"""
        return datetime.fromtimestamp(self.timestamp_ms / 1000, tz=timezone.utc)


def _real_clock_ms() -> int:
    """基于 ``time.time_ns`` 获取当前毫秒时间戳，避免浮点精度损失。"""
    return time.time_ns() // 1_000_000


class SnowflakeGenerator:
    """Snowflake ID 生成器。

    :param worker_id: 机器 ID，取值范围 [0, 31]。
    :param datacenter_id: 数据中心 ID，取值范围 [0, 31]。
    :param epoch_ms: 自定义 epoch（毫秒），41 bit 时间戳相对该值计算。
    :param max_backward_wait_ms: 时钟回拨容忍毫秒数；0 表示任何回拨都直接抛错，
        大于 0 时回拨不超过该值则 sleep 等待时钟追平。
    :param time_func: 可注入的毫秒时钟函数（测试用）。
    :param sleep_func: 可注入的 sleep 函数（测试用），单位秒。
    """

    def __init__(self,
                 worker_id: int,
                 datacenter_id: int = 0,
                 epoch_ms: int = DEFAULT_EPOCH_MS,
                 max_backward_wait_ms: int = 0,
                 time_func=_real_clock_ms,
                 sleep_func=time.sleep):
        if not 0 <= worker_id <= MAX_WORKER_ID:
            raise ValueError(
                f"worker_id must be in [0, {MAX_WORKER_ID}], got {worker_id}")
        if not 0 <= datacenter_id <= MAX_DATACENTER_ID:
            raise ValueError(
                f"datacenter_id must be in [0, {MAX_DATACENTER_ID}], "
                f"got {datacenter_id}")
        if epoch_ms < 0:
            raise ValueError("epoch_ms must be non-negative")
        if max_backward_wait_ms < 0:
            raise ValueError("max_backward_wait_ms must be non-negative")

        self.worker_id = worker_id
        self.datacenter_id = datacenter_id
        self.epoch_ms = epoch_ms
        self.max_backward_wait_ms = max_backward_wait_ms
        self._now = time_func
        self._sleep = sleep_func

        self._lock = threading.Lock()
        self._last_ms = -1
        self._sequence = 0

    def _wait_next_millis(self, last_ms: int) -> int:
        """阻塞直到毫秒时钟严格大于 ``last_ms``。"""
        ms = self._now()
        while ms <= last_ms:
            self._sleep(max((last_ms - ms + 1) / 1000.0, 0.001))
            ms = self._now()
        return ms

    def next_id(self) -> int:
        """生成下一个全局唯一、按时间趋势递增的 64 bit ID。"""
        with self._lock:
            ms = self._now()

            if ms < self._last_ms:
                # 时钟回拨：在容忍范围内等待追平，否则直接报错。
                backward = self._last_ms - ms
                if backward <= self.max_backward_wait_ms:
                    self._sleep(backward / 1000.0)
                    ms = self._now()
                    if ms < self._last_ms:
                        raise ClockMovedBackError(self._last_ms, ms)
                else:
                    raise ClockMovedBackError(self._last_ms, ms)

            if ms == self._last_ms:
                self._sequence = (self._sequence + 1) & SEQUENCE_MASK
                if self._sequence == 0:
                # 当前毫秒 4096 个序列号已耗尽，等待下一毫秒后从 0 重新开始。
                    ms = self._wait_next_millis(self._last_ms)
            else:
                self._sequence = 0

            elapsed = ms - self.epoch_ms
            if elapsed < 0:
                raise SnowflakeError(
                    f"current time {ms} is earlier than epoch {self.epoch_ms}")
            if elapsed > MAX_ELAPSED_MS:
                raise SnowflakeError(
                    "elapsed milliseconds exceed the 41-bit capacity")

            self._last_ms = ms
            return (
                (elapsed << TIMESTAMP_SHIFT)
                | (self.datacenter_id << DATACENTER_ID_SHIFT)
                | (self.worker_id << WORKER_ID_SHIFT)
                | self._sequence
            )

    def parse(self, snowflake_id: int) -> ParsedId:
        """从 ID 中反向解析出时间戳、数据中心、机器与序列号。"""
        if snowflake_id < 0 or snowflake_id >= (1 << 63):
            raise ValueError("not a valid non-negative 63-bit snowflake id")
        sequence = snowflake_id & SEQUENCE_MASK
        worker_id = (snowflake_id >> WORKER_ID_SHIFT) & MAX_WORKER_ID
        datacenter_id = (snowflake_id >> DATACENTER_ID_SHIFT) & MAX_DATACENTER_ID
        elapsed = snowflake_id >> TIMESTAMP_SHIFT
        return ParsedId(
            timestamp_ms=elapsed + self.epoch_ms,
            worker_id=worker_id,
            datacenter_id=datacenter_id,
            sequence=sequence,
        )

    @staticmethod
    def as_bits(snowflake_id: int) -> str:
        """以 64 位二进制字符串形式展示 ID（便于观察各字段位布局）。"""
        return format(snowflake_id, "064b")
