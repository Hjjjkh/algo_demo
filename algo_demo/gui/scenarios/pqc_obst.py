"""后量子密码迁移规划（最优二叉搜索树场景）。

把“按算法出现频率组织弃用状态查询”映射为最优二叉搜索树（OBST）：

- 每个算法名 = 一个关键字（按字典序排列）；
- 算法出现频率 = 关键字权重，归一化为概率 p[1..n]；
- 场景不涉及失败搜索，虚结点概率 q 全取 0；
- 对比三个对象：字母序依次插入的退化链、按字典序取中位数建立的平衡 BST、
  以及按频率加权的最优二叉搜索树（OBST）。

输出三种树的平均比较次数（成功搜索，深度 + 1 口径）与每个关键字深度，
用于说明按频率加权的 OBST 不劣于平衡 BST，且明显优于字母序退化链。

政策背景与官方来源见项目 README 的“应用背景”一节。
本模块只依赖标准库与 ``algorithms.obst``，不导入任何 GUI 库。
所有内置数据均为**示例数据**，频率不代表任何真实流量统计。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

from algorithms.obst import OBSTResult, optimal_bst

# 场景要求的算法数量范围（含端点）
MIN_KEYS = 6
MAX_KEYS = 10


@dataclass(frozen=True)
class AlgorithmFrequency:
    """一个算法的示例出现频率。

    Attributes:
        name: 算法名（关键字）。
        frequency: 示例出现频率（正数，内部会归一化为概率）。
    """

    name: str
    frequency: float


@dataclass(frozen=True)
class DepthEntry:
    """单个算法在两棵树中的对比数据。

    Attributes:
        name: 算法名。
        frequency: 原始示例频率。
        probability: 归一化后的概率。
        obst_depth: 在最优二叉搜索树中的深度（根为 0）。
        balanced_depth: 在字母序平衡 BST 中的深度（根为 0）。
        alphabetic_depth: 在字母序依次插入的退化链中的深度（根为 0）。
    """

    name: str
    frequency: float
    probability: float
    obst_depth: int
    balanced_depth: int
    alphabetic_depth: int

    @property
    def obst_comparisons(self) -> float:
        return self.probability * (self.obst_depth + 1)

    @property
    def balanced_comparisons(self) -> float:
        return self.probability * (self.balanced_depth + 1)

    @property
    def alphabetic_comparisons(self) -> float:
        return self.probability * (self.alphabetic_depth + 1)


@dataclass
class ObstScenarioResult:
    """OBST 场景对比结果。

    Attributes:
        entries: 按字典序排列的每个算法对比数据。
        obst_cost: 最优二叉搜索树平均比较次数（成功搜索，深度 + 1）。
        balanced_cost: 字母序平衡 BST 平均比较次数。
        alphabetic_cost: 字母序退化链平均比较次数。
        improvement: 相对退化链改善量 = alphabetic_cost − obst_cost。
        improvement_ratio: 相对退化链改善比例 = improvement / alphabetic_cost。
        obst_height: 最优树高度（最大深度）。
        balanced_height: 平衡树高度（最大深度）。
        alphabetic_height: 退化链高度（最大深度）。
        raw: 底层 OBST 原始结果。
    """

    entries: List[DepthEntry]
    obst_cost: float
    balanced_cost: float
    alphabetic_cost: float
    improvement: float
    improvement_ratio: float
    obst_height: int
    balanced_height: int
    alphabetic_height: int
    raw: OBSTResult


class _BstNode:
    """字母序普通 BST 的内部结点。"""

    __slots__ = ("key", "left", "right")

    def __init__(self, key: str) -> None:
        self.key = key
        self.left: Optional["_BstNode"] = None
        self.right: Optional["_BstNode"] = None


def _alphabetic_depths(names: Sequence[str]) -> Dict[str, int]:
    """按给定顺序依次插入，构建普通 BST 并返回每个关键字的深度。

    输入已按字典序升序，逐条插入会退化为右斜链，深度为 0..n-1。

    Args:
        names: 已按字典序升序排列且唯一的算法名。

    Returns:
        算法名 -> 深度（根为 0）。

    Time: O(n^2) 最坏（此处为有序插入的 O(n) 期望）。
    """
    depths: dict = {}
    root: Optional[_BstNode] = None
    for name in names:
        if root is None:
            root = _BstNode(name)
            depths[name] = 0
            continue
        node = root
        depth = 0
        while True:
            depth += 1
            if name < node.key:
                if node.left is None:
                    node.left = _BstNode(name)
                    depths[name] = depth
                    break
                node = node.left
            else:
                if node.right is None:
                    node.right = _BstNode(name)
                    depths[name] = depth
                    break
                node = node.right
    return depths


def _balanced_depths(names: Sequence[str]) -> Dict[str, int]:
    """按字典序取中位数作根，递归构建平衡 BST 并返回每个关键字深度。

    Args:
        names: 已按字典序升序排列且唯一的算法名。

    Returns:
        算法名 -> 深度（根为 0）。

    Time: O(n)。
    """
    depths: Dict[str, int] = {}

    def build(lo: int, hi: int, depth: int) -> None:
        if lo > hi:
            return
        mid = (lo + hi) // 2
        depths[names[mid]] = depth
        build(lo, mid - 1, depth + 1)
        build(mid + 1, hi, depth + 1)

    build(0, len(names) - 1, 0)
    return depths


def build_obst_scenario(items: Sequence[AlgorithmFrequency]) -> ObstScenarioResult:
    """构建 OBST 场景并对比字母序普通 BST。

    Args:
        items: 算法名与示例频率列表，数量需在 6~10 之间。

    Returns:
        :class:`ObstScenarioResult` 对比结果。

    Raises:
        ValueError: 数量越界、名称重复/为空、频率非正或非数字。

    Time: O(n^3)（OBST 动态规划），n <= 10。
    """
    if not MIN_KEYS <= len(items) <= MAX_KEYS:
        raise ValueError(
            f"算法数量需在 {MIN_KEYS}~{MAX_KEYS} 之间，当前为 {len(items)}。"
        )

    normalized: List[AlgorithmFrequency] = []
    seen = set()
    for index, item in enumerate(items):
        if not isinstance(item, AlgorithmFrequency):
            raise ValueError(f"第 {index + 1} 条记录类型非法。")
        name = item.name.strip() if isinstance(item.name, str) else ""
        if not name:
            raise ValueError(f"第 {index + 1} 条记录的算法名不能为空。")
        if name in seen:
            raise ValueError(f"算法名重复：{name!r}。")
        seen.add(name)
        try:
            freq = float(item.frequency)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"算法“{name}”的示例频率不是合法数字：{item.frequency!r}"
            ) from exc
        if freq <= 0:
            raise ValueError(f"算法“{name}”的示例频率必须为正数：{freq:g}")
        normalized.append(AlgorithmFrequency(name, freq))

    normalized.sort(key=lambda entry: entry.name)
    names = [entry.name for entry in normalized]
    total = sum(entry.frequency for entry in normalized)
    probabilities = [entry.frequency / total for entry in normalized]

    # 场景只考虑成功搜索，虚结点概率全 0
    q = [0.0] * (len(names) + 1)
    raw = optimal_bst(probabilities, q)

    alphabetic_depth = _alphabetic_depths(names)
    balanced_depth = _balanced_depths(names)
    entries: List[DepthEntry] = []
    obst_cost = 0.0
    balanced_cost = 0.0
    alphabetic_cost = 0.0
    for index, entry in enumerate(normalized, start=1):
        probability = probabilities[index - 1]
        depth_entry = DepthEntry(
            name=entry.name,
            frequency=entry.frequency,
            probability=probability,
            obst_depth=raw.key_depths[index],
            balanced_depth=balanced_depth[entry.name],
            alphabetic_depth=alphabetic_depth[entry.name],
        )
        obst_cost += depth_entry.obst_comparisons
        balanced_cost += depth_entry.balanced_comparisons
        alphabetic_cost += depth_entry.alphabetic_comparisons
        entries.append(depth_entry)

    improvement = alphabetic_cost - obst_cost
    ratio = improvement / alphabetic_cost if alphabetic_cost > 0 else 0.0
    return ObstScenarioResult(
        entries=entries,
        obst_cost=obst_cost,
        balanced_cost=balanced_cost,
        alphabetic_cost=alphabetic_cost,
        improvement=improvement,
        improvement_ratio=ratio,
        obst_height=max(entry.obst_depth for entry in entries),
        balanced_height=max(entry.balanced_depth for entry in entries),
        alphabetic_height=max(entry.alphabetic_depth for entry in entries),
        raw=raw,
    )


def example_frequencies() -> List[AlgorithmFrequency]:
    """返回内置 8 条示例算法与示例频率（示例数据，非真实流量）。"""
    return [
        AlgorithmFrequency("DH-1024", 42.0),
        AlgorithmFrequency("DSA-1024", 18.0),
        AlgorithmFrequency("ECDH-P256", 95.0),
        AlgorithmFrequency("ECDSA-P256", 88.0),
        AlgorithmFrequency("RSA-1024", 130.0),
        AlgorithmFrequency("RSA-2048", 210.0),
        AlgorithmFrequency("RSA-3072", 64.0),
        AlgorithmFrequency("SHA1-RSA", 27.0),
    ]
