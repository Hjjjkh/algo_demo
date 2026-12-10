"""带时限作业排序（贪心 + 并查集）单元测试。

覆盖：指导书示例、边界（n=1、全部时限为 1、时限极大、大 n 性能）、
异常（空输入、时限非正、收益非正）以及随机对拍（与 O(n^2) 朴素贪心）。
"""

from __future__ import annotations

import random
import time
import unittest

from algorithms.job_schedule import naive_schedule, schedule_jobs


class TestJobExamples(unittest.TestCase):
    """正常示例用例。"""

    def test_guide_example(self) -> None:
        """指导书示例：d=2 1 2 1，p=100 10 15 27 -> 收益 127，序列 (3, 0)。"""
        result = schedule_jobs([2, 1, 2, 1], [100, 10, 15, 27])
        self.assertAlmostEqual(result.total_profit, 127.0, places=6)
        self.assertEqual(result.job_sequence_zero_based, [3, 0])
        self.assertEqual(result.job_sequence_one_based, [4, 1])
        self.assertEqual(result.schedule, [(1, 3), (2, 0)])
        self.assertEqual(result.dropped, [1, 2])

    def test_stable_sort_same_profit(self) -> None:
        """收益相同时按下标升序处理：下标小的先占用最晚空闲槽 2。"""
        # 两个作业收益相同，均为 10，时限都足够
        # 下标 0 先处理，占用槽 2；下标 1 次之，占用槽 1
        result = schedule_jobs([2, 2], [10.0, 10.0])
        self.assertEqual(result.schedule, [(1, 1), (2, 0)])
        self.assertEqual(result.job_sequence_zero_based, [1, 0])


class TestJobBoundary(unittest.TestCase):
    """边界用例。"""

    def test_single_job(self) -> None:
        """n = 1。"""
        result = schedule_jobs([1], [5.0])
        self.assertAlmostEqual(result.total_profit, 5.0)
        self.assertEqual(result.job_sequence_zero_based, [0])

    def test_all_deadline_one(self) -> None:
        """全部时限为 1：只能选收益最大的作业。"""
        result = schedule_jobs([1, 1, 1, 1, 1], [3, 9, 2, 7, 9])
        self.assertAlmostEqual(result.total_profit, 9.0)
        self.assertEqual(len(result.schedule), 1)
        # 收益 9 有两个（下标 1 和 4），稳定排序选下标小的 1
        self.assertEqual(result.job_sequence_zero_based, [1])

    def test_huge_deadline(self) -> None:
        """时限极大时应截断为 min(d, n)，不会开辟巨大数组。"""
        result = schedule_jobs([1000000, 1000000, 1000000], [5.0, 4.0, 3.0])
        self.assertEqual(result.max_slot, 3)
        self.assertAlmostEqual(result.total_profit, 12.0)
        # 收益降序：作业 0 占槽 3、作业 1 占槽 2、作业 2 占槽 1
        self.assertEqual(result.schedule, [(1, 2), (2, 1), (3, 0)])
        self.assertEqual(result.job_sequence_zero_based, [2, 1, 0])

    def test_deadline_exceeds_n_only_part_used(self) -> None:
        """部分作业时限超过 n，应被截断，且总槽数为 n。"""
        result = schedule_jobs([1, 100, 100], [10.0, 20.0, 30.0])
        self.assertEqual(result.max_slot, 3)
        self.assertAlmostEqual(result.total_profit, 60.0)

    def test_snapshot_not_recorded_for_large_n(self) -> None:
        """n > 30 时不记录 parent 快照。"""
        deadlines = list(range(1, 41))
        profits = [float(x) for x in range(40, 0, -1)]
        result = schedule_jobs(deadlines, profits)
        self.assertFalse(result.snapshots_recorded)
        for step in result.steps:
            self.assertIsNone(step.parent_snapshot)

    def test_snapshot_recorded_for_small_n(self) -> None:
        """n <= 30 时记录 parent 快照。"""
        result = schedule_jobs([2, 1], [5.0, 3.0])
        self.assertTrue(result.snapshots_recorded)
        self.assertTrue(all(step.parent_snapshot is not None for step in result.steps))

    def test_large_performance(self) -> None:
        """n = 999 的性能用例，应在 1 秒内完成。"""
        rng = random.Random(99)
        n = 999
        deadlines = [rng.randint(1, n) for _ in range(n)]
        profits = [float(rng.randint(1, 1000)) for _ in range(n)]
        start = time.perf_counter()
        result = schedule_jobs(deadlines, profits)
        elapsed = time.perf_counter() - start
        self.assertEqual(len(result.schedule), len({slot for slot, _ in result.schedule}))
        self.assertLess(elapsed, 1.0, f"大 n 用时过长：{elapsed:.3f}s")


class TestJobInvalid(unittest.TestCase):
    """异常用例。"""

    def test_empty(self) -> None:
        """空输入应抛 ValueError。"""
        with self.assertRaises(ValueError):
            schedule_jobs([], [])

    def test_length_mismatch(self) -> None:
        """时限与收益数量不一致应抛 ValueError。"""
        with self.assertRaises(ValueError):
            schedule_jobs([1, 2], [10.0])

    def test_zero_deadline(self) -> None:
        """时限为 0 应抛 ValueError。"""
        with self.assertRaises(ValueError):
            schedule_jobs([0, 1], [10.0, 20.0])

    def test_negative_deadline(self) -> None:
        """负时限应抛 ValueError。"""
        with self.assertRaises(ValueError):
            schedule_jobs([-1], [10.0])

    def test_non_positive_profit(self) -> None:
        """非正收益应抛 ValueError。"""
        with self.assertRaises(ValueError):
            schedule_jobs([1, 2], [0.0, 5.0])

    def test_non_numeric_profit(self) -> None:
        """非数字收益应抛 ValueError。"""
        with self.assertRaises(ValueError):
            schedule_jobs([1], ["x"])

    def test_too_many_jobs(self) -> None:
        """作业数 >= 1000 应抛 ValueError。"""
        with self.assertRaises(ValueError):
            schedule_jobs([1] * 1000, [1.0] * 1000)


class TestJobRandomized(unittest.TestCase):
    """随机对拍：并查集版本 vs O(n^2) 朴素贪心。"""

    def test_random_against_naive(self) -> None:
        """随机 200 组，收益与调度方案一致。"""
        rng = random.Random(314)
        for _ in range(200):
            n = rng.randint(1, 30)
            deadlines = [rng.randint(1, n) for _ in range(n)]
            profits = [float(rng.randint(1, 100)) for _ in range(n)]
            result = schedule_jobs(deadlines, profits)
            naive_profit, naive_sched = naive_schedule(deadlines, profits)
            self.assertAlmostEqual(
                result.total_profit,
                naive_profit,
                places=9,
                msg=f"d={deadlines}, p={profits}",
            )
            self.assertEqual(
                result.schedule, naive_sched, msg=f"d={deadlines}, p={profits}"
            )


if __name__ == "__main__":
    unittest.main()
