"""众数问题（分治法）单元测试。

覆盖：指导书示例、并列众数、边界（n=1、全部相同、大 n 性能）、
异常（空输入、非整数）以及随机对拍。
"""

from __future__ import annotations

import random
import time
import unittest
from collections import Counter

from algorithms.mode import brute_force_modes, find_modes


class TestModeExamples(unittest.TestCase):
    """正常示例用例。"""

    def test_guide_example(self) -> None:
        """指导书示例：1 2 2 2 3 5 -> 众数 2，重数 3。"""
        result = find_modes([1, 2, 2, 2, 3, 5])
        self.assertEqual(result.modes, [2])
        self.assertEqual(result.max_count, 3)
        self.assertEqual(result.sorted_data, [1, 2, 2, 2, 3, 5])
        self.assertTrue(result.counter_consistent)

    def test_tie_modes(self) -> None:
        """并列众数：1 1 2 2 3 -> 众数 1 和 2，重数各为 2。"""
        result = find_modes([1, 1, 2, 2, 3])
        self.assertEqual(result.modes, [1, 2])
        self.assertEqual(result.max_count, 2)
        self.assertTrue(result.counter_consistent)

    def test_tie_modes_three_way(self) -> None:
        """三个并列众数：多元素均出现 3 次。"""
        result = find_modes([5, 5, 5, 7, 7, 7, 9, 9, 9, 1])
        self.assertEqual(result.modes, [5, 7, 9])
        self.assertEqual(result.max_count, 3)
        self.assertTrue(result.counter_consistent)

    def test_tie_modes_all_same_count(self) -> None:
        """所有元素各不相同（均为 1 次并列）时，应全部返回。"""
        data = [4, 1, 3, 2, 5]
        result = find_modes(data)
        self.assertEqual(result.modes, [1, 2, 3, 4, 5])
        self.assertEqual(result.max_count, 1)
        self.assertTrue(result.counter_consistent)


class TestModeBoundary(unittest.TestCase):
    """边界用例。"""

    def test_single_element(self) -> None:
        """n = 1。"""
        result = find_modes([42])
        self.assertEqual(result.modes, [42])
        self.assertEqual(result.max_count, 1)

    def test_all_identical(self) -> None:
        """全部元素相同。"""
        result = find_modes([9] * 100)
        self.assertEqual(result.modes, [9])
        self.assertEqual(result.max_count, 100)

    def test_negative_numbers(self) -> None:
        """负整数也能正常处理。"""
        result = find_modes([-3, -3, -1, 0, -1, -1])
        self.assertEqual(result.modes, [-1])
        self.assertEqual(result.max_count, 3)

    def test_log_truncation(self) -> None:
        """日志超过上限时截断，且标记 truncated_log。"""
        data = list(range(500)) + [0] * 3
        result = find_modes(data, max_log=50)
        self.assertLessEqual(len(result.steps), 50)
        self.assertTrue(result.truncated_log)

    def test_large_performance(self) -> None:
        """n = 100000 的性能用例，应在 2 秒内完成。"""
        rng = random.Random(2024)
        data = [rng.randint(0, 999) for _ in range(100000)]
        start = time.perf_counter()
        result = find_modes(data)
        elapsed = time.perf_counter() - start
        self.assertEqual(result.max_count, Counter(data).most_common(1)[0][1])
        self.assertLess(elapsed, 2.0, f"大 n 用时过长：{elapsed:.3f}s")


class TestModeInvalid(unittest.TestCase):
    """异常用例。"""

    def test_empty_input(self) -> None:
        """空输入应抛 ValueError。"""
        with self.assertRaises(ValueError):
            find_modes([])

    def test_non_integer(self) -> None:
        """含非整数应抛 ValueError。"""
        with self.assertRaises(ValueError):
            find_modes([1, "a", 3])

    def test_float_rejected(self) -> None:
        """浮点数应被拒绝（严格整数多重集）。"""
        with self.assertRaises(ValueError):
            find_modes([1.0, 2.0])

    def test_bool_rejected(self) -> None:
        """布尔值不应被当作整数。"""
        with self.assertRaises(ValueError):
            find_modes([True, False, True])


class TestModeRandomized(unittest.TestCase):
    """随机对拍：与 Counter 暴力解法比较。"""

    def test_random_against_counter(self) -> None:
        """随机 200 组，与 Counter 结果一致。"""
        rng = random.Random(7)
        for _ in range(200):
            n = rng.randint(1, 40)
            data = [rng.randint(-10, 10) for _ in range(n)]
            result = find_modes(data)
            expected_modes, expected_count = brute_force_modes(data)
            self.assertEqual(result.modes, expected_modes, msg=f"data={data}")
            self.assertEqual(result.max_count, expected_count, msg=f"data={data}")
            self.assertTrue(result.counter_consistent)


if __name__ == "__main__":
    unittest.main()
