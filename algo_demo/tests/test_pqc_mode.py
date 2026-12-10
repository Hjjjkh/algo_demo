"""后量子密码迁移规划众数场景单元测试。

覆盖：内置 20 条示例、并列众数、全部相同、单条、空输入、空名称、
编码映射与名称还原、占比计算。所有数据均为示例数据。
"""

from __future__ import annotations

import unittest

from gui.scenarios.pqc_mode import (
    analyze_handshake_algorithms,
    example_handshakes,
    split_names,
)


class TestExample(unittest.TestCase):
    """内置 20 条示例。"""

    def setUp(self) -> None:
        self.result = analyze_handshake_algorithms(example_handshakes())

    def test_total(self) -> None:
        self.assertEqual(self.result.total, 20)

    def test_single_mode(self) -> None:
        self.assertEqual(len(self.result.modes), 1)
        self.assertEqual(self.result.modes[0].name, "X25519")

    def test_mode_count_and_ratio(self) -> None:
        self.assertEqual(self.result.max_count, 8)
        self.assertAlmostEqual(self.result.ratio, 0.4)
        self.assertAlmostEqual(self.result.modes[0].ratio, 0.4)

    def test_distinct_sorted_by_count(self) -> None:
        counts = [entry.count for entry in self.result.distinct]
        self.assertEqual(counts, sorted(counts, reverse=True))
        self.assertEqual(len(self.result.distinct), 5)

    def test_distinct_counts_sum(self) -> None:
        self.assertEqual(sum(entry.count for entry in self.result.distinct), 20)

    def test_example_is_isolated(self) -> None:
        first = example_handshakes()
        first.clear()
        self.assertEqual(len(example_handshakes()), 20)


class TestTiesAndEdges(unittest.TestCase):
    """并列众数、全部相同、单条。"""

    def test_tie_lists_all_modes(self) -> None:
        result = analyze_handshake_algorithms(["A", "A", "B", "B", "C"])
        self.assertEqual(result.max_count, 2)
        self.assertEqual([entry.name for entry in result.modes], ["A", "B"])
        self.assertAlmostEqual(result.ratio, 0.4)

    def test_all_same(self) -> None:
        result = analyze_handshake_algorithms(["X", "X", "X", "X"])
        self.assertEqual(len(result.modes), 1)
        self.assertEqual(result.modes[0].name, "X")
        self.assertEqual(result.max_count, 4)
        self.assertAlmostEqual(result.ratio, 1.0)

    def test_single(self) -> None:
        result = analyze_handshake_algorithms(["ONLY"])
        self.assertEqual(result.max_count, 1)
        self.assertAlmostEqual(result.ratio, 1.0)

    def test_tie_three_way(self) -> None:
        result = analyze_handshake_algorithms(["A", "B", "C"])
        self.assertEqual([entry.name for entry in result.modes], ["A", "B", "C"])
        self.assertEqual(result.max_count, 1)


class TestMapping(unittest.TestCase):
    """名称与整数编码的一一映射。"""

    def test_codes_restored(self) -> None:
        names = ["RSA", "X25519", "RSA", "DHE"]
        result = analyze_handshake_algorithms(names)
        by_name = {entry.name: entry for entry in result.distinct}
        self.assertEqual(by_name["RSA"].code, 2)
        self.assertEqual(by_name["X25519"].code, 3)
        self.assertEqual(by_name["DHE"].code, 1)
        # 编码按字典序分配且互不相同
        codes = [entry.code for entry in result.distinct]
        self.assertEqual(sorted(codes), [1, 2, 3])

    def test_mode_name_restored(self) -> None:
        result = analyze_handshake_algorithms(["RSA", "X25519", "RSA"])
        self.assertEqual(result.modes[0].name, "RSA")
        self.assertEqual(result.max_count, 2)


class TestInvalid(unittest.TestCase):
    """非法输入。"""

    def test_empty(self) -> None:
        with self.assertRaises(ValueError):
            analyze_handshake_algorithms([])

    def test_blank_name(self) -> None:
        with self.assertRaises(ValueError):
            analyze_handshake_algorithms(["A", "  "])

    def test_non_string(self) -> None:
        with self.assertRaises(ValueError):
            analyze_handshake_algorithms(["A", 1])  # type: ignore[list-item]


class TestSplit(unittest.TestCase):
    """文本拆分。"""

    def test_split_mixed(self) -> None:
        names = split_names("A B\nC,D，E\n")
        self.assertEqual(names, ["A", "B", "C", "D", "E"])

    def test_split_empty(self) -> None:
        self.assertEqual(split_names("  \n "), [])


if __name__ == "__main__":
    unittest.main()
