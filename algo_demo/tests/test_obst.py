"""最优二叉搜索树（动态规划）单元测试。

覆盖：指导书示例、算法导论示例、边界（n=1）、异常（长度错、负数、
概率和不为 1、空输入）以及暴力枚举对拍（n <= 6，随机 200 组）。
"""

from __future__ import annotations

import random
import unittest

from algorithms.obst import brute_force_obst, optimal_bst

# 指导书示例
GUIDE_P = [0.04, 0.09, 0.08, 0.02, 0.12, 0.14]
GUIDE_Q = [0.06, 0.08, 0.10, 0.07, 0.05, 0.05, 0.10]

# 《算法导论》示例
CLRS_P = [0.15, 0.10, 0.05, 0.10, 0.20]
CLRS_Q = [0.05, 0.10, 0.05, 0.05, 0.05, 0.10]


class TestOBSTExamples(unittest.TestCase):
    """正常示例用例。"""

    def test_guide_example(self) -> None:
        """指导书示例：textbook_cost 应约 2.52，CLRS 口径 cost 为 3.03。"""
        result = optimal_bst(GUIDE_P, GUIDE_Q)
        self.assertAlmostEqual(result.textbook_cost, 2.52, places=6)
        self.assertAlmostEqual(result.cost, 3.03, places=6)
        self.assertEqual(result.n, 6)

    def test_clrs_example(self) -> None:
        """算法导论示例：CLRS 口径 cost 应约 2.75。"""
        result = optimal_bst(CLRS_P, CLRS_Q)
        self.assertAlmostEqual(result.cost, 2.75, places=6)
        self.assertAlmostEqual(brute_force_obst(CLRS_P, CLRS_Q), 2.75, places=6)

    def test_textbook_cost_differs_by_sum_q(self) -> None:
        """两种口径恒满足 textbook_cost = cost - Σq。"""
        for p, q in ((GUIDE_P, GUIDE_Q), (CLRS_P, CLRS_Q)):
            result = optimal_bst(p, q)
            self.assertAlmostEqual(
                result.cost - result.textbook_cost, sum(q), places=9
            )

    def test_relations_structure(self) -> None:
        """结构描述应覆盖所有关键字且格式正确。"""
        result = optimal_bst(CLRS_P, CLRS_Q)
        self.assertTrue(result.relations[0].endswith("是根"))
        joined = " ".join(result.relations)
        for key in range(1, len(CLRS_P) + 1):
            self.assertIn(f"k{key}", joined)
        self.assertIn("是", joined)

    def test_key_and_dummy_depths(self) -> None:
        """实结点与虚结点深度应齐全，root 深度为 0。"""
        result = optimal_bst(CLRS_P, CLRS_Q)
        self.assertEqual(set(result.key_depths.keys()), set(range(1, len(CLRS_P) + 1)))
        self.assertEqual(set(result.dummy_depths.keys()), set(range(0, len(CLRS_P) + 1)))
        self.assertEqual(min(result.key_depths.values()), 0)


class TestOBSTBoundary(unittest.TestCase):
    """边界用例。"""

    def test_n_equals_one(self) -> None:
        """n = 1：只有一个关键字与两个虚结点。"""
        result = optimal_bst([1.0], [0.0, 0.0])
        self.assertAlmostEqual(result.cost, 1.0, places=10)
        self.assertEqual(result.tree.kind, "key")
        self.assertEqual(result.tree.index, 1)

    def test_n_equals_one_with_dummy(self) -> None:
        """n = 1，虚结点占一定概率。"""
        result = optimal_bst([0.5], [0.25, 0.25])
        # 关键字概率 0.5，两个虚结点各 0.25，成本 = 0.5*1 + 0.25*2*2 = 1.5
        self.assertAlmostEqual(result.cost, 1.5, places=10)


class TestOBSTInvalid(unittest.TestCase):
    """异常用例。"""

    def test_empty(self) -> None:
        """空关键字概率应抛 ValueError。"""
        with self.assertRaises(ValueError):
            optimal_bst([], [0.0])

    def test_length_mismatch(self) -> None:
        """虚结点个数不等于 n+1 应抛 ValueError。"""
        with self.assertRaises(ValueError):
            optimal_bst([0.5, 0.5], [1.0])

    def test_negative_value(self) -> None:
        """含负概率应抛 ValueError。"""
        with self.assertRaises(ValueError):
            optimal_bst([0.5, -0.1], [0.1, 0.1, 0.4])

    def test_sum_not_one(self) -> None:
        """概率和不为 1 应抛 ValueError。"""
        with self.assertRaises(ValueError):
            optimal_bst([0.5, 0.5], [0.5, 0.5, 0.5])

    def test_non_numeric(self) -> None:
        """非数字应抛 ValueError。"""
        with self.assertRaises(ValueError):
            optimal_bst([0.5, "x"], [0.1, 0.1, 0.3])


class TestOBSTRandomized(unittest.TestCase):
    """随机对拍：与暴力枚举比较。"""

    def test_random_against_bruteforce(self) -> None:
        """随机 200 组，n <= 6，DP 结果与暴力枚举一致。"""
        rng = random.Random(2025)
        for _ in range(200):
            n = rng.randint(1, 6)
            weights = [rng.random() for _ in range(2 * n + 1)]
            total = sum(weights)
            probs = [w / total for w in weights]
            p = probs[:n]
            q = probs[n:]
            dp_result = optimal_bst(p, q)
            brute = brute_force_obst(p, q)
            self.assertAlmostEqual(
                dp_result.cost, brute, places=9, msg=f"n={n}, p={p}, q={q}"
            )


if __name__ == "__main__":
    unittest.main()
