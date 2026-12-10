"""后量子密码迁移规划 OBST 场景单元测试。

覆盖：内置 8 条示例对比结果、字典序排序、概率归一化、字母序退化链、
自定义数量边界（6~10）与非法输入。所有频率均为示例数据。
"""

from __future__ import annotations

import unittest

from gui.scenarios.pqc_obst import (
    MAX_KEYS,
    MIN_KEYS,
    AlgorithmFrequency,
    build_obst_scenario,
    example_frequencies,
)


def _make_items(n: int) -> list:
    """构造 n 条升序算法名与递增示例频率。"""
    return [AlgorithmFrequency(f"ALG-{i:02d}", float(i + 1)) for i in range(n)]


class TestExample(unittest.TestCase):
    """内置 8 条示例的对比结果。"""

    def setUp(self) -> None:
        self.result = build_obst_scenario(example_frequencies())

    def test_key_count(self) -> None:
        self.assertEqual(len(self.result.entries), 8)

    def test_entries_sorted(self) -> None:
        names = [entry.name for entry in self.result.entries]
        self.assertEqual(names, sorted(names))

    def test_probabilities_sum_to_one(self) -> None:
        total = sum(entry.probability for entry in self.result.entries)
        self.assertAlmostEqual(total, 1.0, places=9)

    def test_total_frequency(self) -> None:
        total = sum(entry.frequency for entry in self.result.entries)
        self.assertAlmostEqual(total, 674.0)

    def test_obst_better_than_alphabetic(self) -> None:
        self.assertLess(self.result.obst_cost, self.result.alphabetic_cost)
        self.assertGreater(self.result.improvement, 0.0)
        self.assertGreater(self.result.improvement_ratio, 0.0)

    def test_three_way_order(self) -> None:
        # 最优 BST ≤ 平衡 BST ≤ 字母序退化链
        self.assertLessEqual(self.result.obst_cost, self.result.balanced_cost)
        self.assertLessEqual(self.result.balanced_cost, self.result.alphabetic_cost)

    def test_heights(self) -> None:
        self.assertEqual(self.result.alphabetic_height, 7)
        self.assertEqual(self.result.balanced_height, 3)
        self.assertLessEqual(self.result.obst_height, self.result.alphabetic_height)
        self.assertLess(self.result.balanced_height, self.result.alphabetic_height)

    def test_balanced_cost_formula(self) -> None:
        expected = sum(
            entry.probability * (entry.balanced_depth + 1)
            for entry in self.result.entries
        )
        self.assertAlmostEqual(self.result.balanced_cost, expected, places=9)

    def test_balanced_root_is_median(self) -> None:
        root = min(self.result.entries, key=lambda entry: entry.balanced_depth)
        self.assertEqual(root.balanced_depth, 0)
        median_index = (len(self.result.entries) - 1) // 2
        self.assertEqual(root.name, self.result.entries[median_index].name)

    def test_alphabetic_chain_depths(self) -> None:
        depths = [entry.alphabetic_depth for entry in self.result.entries]
        self.assertEqual(depths, list(range(8)))

    def test_obst_strictly_better_by_ratio(self) -> None:
        # 示例数据下最优树应明显优于字母序退化链
        self.assertGreater(self.result.improvement_ratio, 0.3)

    def test_q_zero_identity(self) -> None:
        # 虚结点概率全 0 时两种口径相等
        self.assertAlmostEqual(self.result.raw.cost, self.result.raw.textbook_cost)
        self.assertAlmostEqual(self.result.obst_cost, self.result.raw.cost)

    def test_alphabetic_cost_formula(self) -> None:
        expected = sum(
            entry.probability * (index + 1)
            for index, entry in enumerate(self.result.entries)
        )
        self.assertAlmostEqual(self.result.alphabetic_cost, expected, places=9)

    def test_example_is_isolated(self) -> None:
        first = example_frequencies()
        first.clear()
        self.assertEqual(len(example_frequencies()), 8)


class TestNormalizationAndOrder(unittest.TestCase):
    """归一化与排序。"""

    def test_scale_invariance(self) -> None:
        base = build_obst_scenario(_make_items(6))
        scaled = build_obst_scenario(
            [AlgorithmFrequency(f"ALG-{i:02d}", float((i + 1) * 10)) for i in range(6)]
        )
        self.assertAlmostEqual(base.obst_cost, scaled.obst_cost, places=9)
        self.assertAlmostEqual(base.alphabetic_cost, scaled.alphabetic_cost, places=9)

    def test_unsorted_input_is_sorted(self) -> None:
        items = _make_items(6)[::-1]
        result = build_obst_scenario(items)
        names = [entry.name for entry in result.entries]
        self.assertEqual(names, sorted(names))


class TestKeyCountBounds(unittest.TestCase):
    """数量必须在 6~10 之间。"""

    def test_min_and_max_accepted(self) -> None:
        self.assertEqual(len(build_obst_scenario(_make_items(MIN_KEYS)).entries), MIN_KEYS)
        self.assertEqual(len(build_obst_scenario(_make_items(MAX_KEYS)).entries), MAX_KEYS)

    def test_below_min_rejected(self) -> None:
        with self.assertRaises(ValueError):
            build_obst_scenario(_make_items(MIN_KEYS - 1))

    def test_above_max_rejected(self) -> None:
        with self.assertRaises(ValueError):
            build_obst_scenario(_make_items(MAX_KEYS + 1))


class TestInvalid(unittest.TestCase):
    """非法输入。"""

    def test_empty_name(self) -> None:
        items = _make_items(6)
        items[0] = AlgorithmFrequency("  ", 1.0)
        with self.assertRaises(ValueError):
            build_obst_scenario(items)

    def test_duplicate_name(self) -> None:
        items = _make_items(6)
        items[1] = AlgorithmFrequency(items[0].name, 2.0)
        with self.assertRaises(ValueError):
            build_obst_scenario(items)

    def test_non_positive_frequency(self) -> None:
        items = _make_items(6)
        items[0] = AlgorithmFrequency("ALG-X", 0.0)
        with self.assertRaises(ValueError):
            build_obst_scenario(items)

    def test_non_numeric_frequency(self) -> None:
        items = _make_items(6)
        items[0] = AlgorithmFrequency("ALG-X", "x")  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            build_obst_scenario(items)

    def test_wrong_type(self) -> None:
        items = _make_items(6)
        items[0] = ("ALG-X", 1.0)  # type: ignore[assignment]
        with self.assertRaises(ValueError):
            build_obst_scenario(items)


if __name__ == "__main__":
    unittest.main()
