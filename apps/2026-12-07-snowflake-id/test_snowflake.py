"""SnowflakeGenerator 的单元测试（unittest，仅标准库）。

通过可注入的 FakeClock 确定性地验证序列号、毫秒切换、时钟回拨等边界行为，
另含一个真实时钟的多线程唯一性测试。
"""
from __future__ import annotations

import threading
import unittest
from datetime import timezone

from snowflake import (
    DEFAULT_EPOCH_MS,
    MAX_DATACENTER_ID,
    MAX_ELAPSED_MS,
    MAX_WORKER_ID,
    SEQUENCE_MASK,
    ClockMovedBackError,
    SnowflakeError,
    SnowflakeGenerator,
)

START_MS = 1_700_000_000_000


class FakeClock:
    """可控的毫秒时钟；sleep 直接推进虚拟时间，避免真实等待。"""

    def __init__(self, start_ms: int = START_MS):
        self.ms = start_ms
        self.sleep_calls = 0

    def __call__(self) -> int:
        return self.ms

    def advance(self, milliseconds: int) -> None:
        self.ms += milliseconds

    def sleep(self, seconds: float) -> None:
        self.sleep_calls += 1
        self.ms += max(1, int(round(seconds * 1000)))


def make_generator(**kwargs) -> tuple[SnowflakeGenerator, FakeClock]:
    clock = FakeClock()
    gen = SnowflakeGenerator(
        worker_id=kwargs.pop("worker_id", 7),
        datacenter_id=kwargs.pop("datacenter_id", 3),
        time_func=clock,
        sleep_func=clock.sleep,
        **kwargs,
    )
    return gen, clock


class ConfigurationTests(unittest.TestCase):
    def test_worker_id_out_of_range(self):
        with self.assertRaises(ValueError):
            SnowflakeGenerator(worker_id=MAX_WORKER_ID + 1)
        with self.assertRaises(ValueError):
            SnowflakeGenerator(worker_id=-1)

    def test_datacenter_id_out_of_range(self):
        with self.assertRaises(ValueError):
            SnowflakeGenerator(worker_id=0, datacenter_id=MAX_DATACENTER_ID + 1)
        with self.assertRaises(ValueError):
            SnowflakeGenerator(worker_id=0, datacenter_id=-1)

    def test_negative_epoch_and_wait(self):
        with self.assertRaises(ValueError):
            SnowflakeGenerator(worker_id=0, epoch_ms=-1)
        with self.assertRaises(ValueError):
            SnowflakeGenerator(worker_id=0, max_backward_wait_ms=-1)


class SingleThreadTests(unittest.TestCase):
    def test_first_id_fields(self):
        gen, clock = make_generator()
        parsed = gen.parse(gen.next_id())
        self.assertEqual(parsed.sequence, 0)
        self.assertEqual(parsed.worker_id, 7)
        self.assertEqual(parsed.datacenter_id, 3)
        self.assertEqual(parsed.timestamp_ms, START_MS)

    def test_id_within_63_bits_and_positive(self):
        gen, _ = make_generator()
        snowflake_id = gen.next_id()
        self.assertGreaterEqual(snowflake_id, 0)
        self.assertLess(snowflake_id, 1 << 63)
        bits = SnowflakeGenerator.as_bits(snowflake_id)
        self.assertEqual(len(bits), 64)
        self.assertEqual(bits[0], "0")

    def test_sequences_within_same_millisecond(self):
        gen, _ = make_generator()
        ids = [gen.next_id() for _ in range(SEQUENCE_MASK + 1)]  # 4096 个
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(set(ids)), len(ids))
        sequences = [gen.parse(i).sequence for i in ids]
        self.assertEqual(sequences, list(range(SEQUENCE_MASK + 1)))
        timestamps = {gen.parse(i).timestamp_ms for i in ids}
        self.assertEqual(timestamps, {START_MS})

    def test_sequence_overflow_waits_for_next_millisecond(self):
        gen, clock = make_generator()
        for _ in range(SEQUENCE_MASK + 1):
            gen.next_id()
        # 第 4097 个 ID 时虚拟时钟尚未推进，应触发内部 sleep 并进入下一毫秒。
        overflow_id = gen.next_id()
        self.assertGreaterEqual(clock.sleep_calls, 1)
        parsed = gen.parse(overflow_id)
        self.assertEqual(parsed.sequence, 0)
        self.assertEqual(parsed.timestamp_ms, START_MS + 1)

    def test_new_millisecond_resets_sequence(self):
        gen, clock = make_generator()
        gen.next_id()
        gen.next_id()
        clock.advance(5)
        parsed = gen.parse(gen.next_id())
        self.assertEqual(parsed.sequence, 0)
        self.assertEqual(parsed.timestamp_ms, START_MS + 5)

    def test_parse_roundtrip_and_datetime(self):
        gen, _ = make_generator(worker_id=21, datacenter_id=18)
        snowflake_id = gen.next_id()
        parsed = gen.parse(snowflake_id)
        rebuilt = (
            ((parsed.timestamp_ms - gen.epoch_ms) << 22)
            | (parsed.datacenter_id << 17)
            | (parsed.worker_id << 12)
            | parsed.sequence
        )
        self.assertEqual(rebuilt, snowflake_id)
        dt = parsed.datetime_utc
        self.assertEqual(dt.tzinfo, timezone.utc)
        self.assertEqual(dt.timestamp(), parsed.timestamp_ms / 1000)

    def test_parse_invalid_id(self):
        gen, _ = make_generator()
        with self.assertRaises(ValueError):
            gen.parse(-1)
        with self.assertRaises(ValueError):
            gen.parse(1 << 63)

    def test_current_time_earlier_than_epoch(self):
        gen, _ = make_generator(epoch_ms=START_MS + 1000)
        with self.assertRaises(SnowflakeError):
            gen.next_id()

    def test_elapsed_exceeds_41_bit_capacity(self):
        # 用大起始时间的 FakeClock 与小正 epoch 构造超限 elapsed，避免负 epoch。
        clock = FakeClock(start_ms=MAX_ELAPSED_MS + 1001)
        gen = SnowflakeGenerator(
            worker_id=0,
            epoch_ms=1000,
            time_func=clock,
            sleep_func=clock.sleep,
        )
        with self.assertRaises(SnowflakeError):
            gen.next_id()

    def test_elapsed_at_capacity_boundary_allowed(self):
        clock = FakeClock(start_ms=MAX_ELAPSED_MS + 1000)
        gen = SnowflakeGenerator(
            worker_id=0,
            epoch_ms=1000,
            time_func=clock,
            sleep_func=clock.sleep,
        )
        snowflake_id = gen.next_id()  # elapsed 恰好等于 41 bit 上限
        self.assertGreaterEqual(snowflake_id, 0)
        self.assertEqual(clock.sleep_calls, 0)


class ClockRollbackTests(unittest.TestCase):
    def test_rollback_raises_by_default(self):
        gen, clock = make_generator()
        gen.next_id()
        clock.advance(-5)
        with self.assertRaises(ClockMovedBackError) as ctx:
            gen.next_id()
        self.assertEqual(ctx.exception.last_ms, START_MS)
        self.assertEqual(ctx.exception.current_ms, START_MS - 5)

    def test_rollback_within_tolerance_waits(self):
        gen, clock = make_generator(max_backward_wait_ms=10)
        gen.next_id()
        clock.advance(-3)
        snowflake_id = gen.next_id()  # 不抛异常，sleep 追平后继续
        self.assertGreaterEqual(clock.sleep_calls, 1)
        self.assertEqual(gen.parse(snowflake_id).timestamp_ms, START_MS)

    def test_rollback_beyond_tolerance_raises(self):
        gen, clock = make_generator(max_backward_wait_ms=10)
        gen.next_id()
        clock.advance(-20)
        with self.assertRaises(ClockMovedBackError):
            gen.next_id()

    def test_still_behind_after_wait_raises(self):
        clock = FakeClock()

        def sleep_keeps_behind(seconds):
            clock.sleep_calls += 1
            # 等待后时钟只前进 1ms，仍落后于 last_ms
            clock.ms += 1

        gen = SnowflakeGenerator(
            worker_id=1,
            max_backward_wait_ms=10,
            time_func=clock,
            sleep_func=sleep_keeps_behind,
        )
        gen.next_id()
        clock.advance(-5)
        with self.assertRaises(ClockMovedBackError):
            gen.next_id()


class ThreadSafetyTests(unittest.TestCase):
    def test_concurrent_ids_are_unique(self):
        gen = SnowflakeGenerator(worker_id=11, datacenter_id=1)
        produced = []
        lock = threading.Lock()
        threads = []

        def worker():
            local = [gen.next_id() for _ in range(500)]
            with lock:
                produced.extend(local)

        for _ in range(8):
            t = threading.Thread(target=worker)
            threads.append(t)
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(produced), 4000)
        self.assertEqual(len(set(produced)), 4000)
        for snowflake_id in produced:
            parsed = gen.parse(snowflake_id)
            self.assertEqual(parsed.worker_id, 11)
            self.assertEqual(parsed.datacenter_id, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
