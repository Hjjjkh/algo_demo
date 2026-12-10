"""众数问题（分治法）。

给定一个整数多重集，求出现次数最多的元素（众数）及其重数。
若存在并列众数，则全部返回。

算法思路：
1. 先对数据原地排序，使相同元素相邻；
2. 取当前区间的中位数，利用其相邻性求出它在本区间内的
   重数区间 [l, r]（即相同的值连续出现的最左与最右位置）；
3. 用该重数更新当前最优；再对中位数左侧区间 [lo, l-1]
   和右侧区间 [r+1, hi] 递归处理；
4. 剪枝：若某子区间长度 < 当前最大重数，则该子区间不可能
   产生更优（或并列更优）的众数，直接跳过。
   采用 “区间长度 < 当前最大重数” 而非 “<= 最大重数 - 1”
   的严格判断，保证并列众数不会被误剪。

本模块不导入任何 GUI 库，仅提供纯数据输入/输出。
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import List, Sequence, Tuple


@dataclass
class ModeStep:
    """记录一次分治递归的日志（用于界面展示递归过程）。

    Attributes:
        left: 当前处理区间的左端点（闭区间，0 为起始下标）。
        right: 当前处理区间的右端点（闭区间）。
        mid_value: 当前区间中位数的值。
        low_pos: 中位数所在相等元素块的最左位置。
        high_pos: 中位数所在相等元素块的最右位置。
        count: 该中位数在当前区间内出现的次数（重数）。
        best_count: 处理完本区间后的全局最大重数。
        action: 本次处理的动作描述，如 “记录候选”“剪枝” 等。
    """

    left: int
    right: int
    mid_value: int
    low_pos: int
    high_pos: int
    count: int
    best_count: int
    action: str


@dataclass
class ModeResult:
    """众数求解结果。

    Attributes:
        sorted_data: 排序后的原始数据，便于界面按顺序高亮众数。
        modes: 所有并列众数（升序去重）。
        max_count: 最大重数。
        steps: 分治递归过程日志列表。
        counter_result: 使用 collections.Counter 得到的 (众数列表, 重数)，
            用于正确性对拍。
        counter_consistent: 分治结果与 Counter 结果是否一致。
        truncated_log: 是否因日志过多而被截断（仅保留前 200 条）。
    """

    sorted_data: List[int]
    modes: List[int]
    max_count: int
    steps: List[ModeStep] = field(default_factory=list)
    counter_result: Tuple[List[int], int] = ([], 0)
    counter_consistent: bool = True
    truncated_log: bool = False


def _validate_and_parse_ints(numbers: Sequence[int]) -> List[int]:
    """校验输入并转换为整数列表。

    Args:
        numbers: 待校验的整数多重集序列。

    Returns:
        与输入等长的整数列表副本。

    Raises:
        ValueError: 输入为空，或包含非整数元素。

    Time: O(n)；Space: O(n)。
    """
    data_raw = list(numbers)
    if len(data_raw) == 0:
        raise ValueError("输入不能为空，请至少输入一个整数。")
    data: List[int] = []
    for index, item in enumerate(data_raw):
        # bool 是 int 的子类，这里显式排除，避免 True/False 被当成整数
        if isinstance(item, bool) or not isinstance(item, int):
            raise ValueError(f"第 {index + 1} 个元素不是整数：{item!r}")
        data.append(int(item))
    return data


def _count_block(data: List[int], lo: int, hi: int, mid: int) -> Tuple[int, int]:
    """求下标 mid 处的值在区间 [lo, hi] 内的完整相等块边界。

    Args:
        data: 已排序的整数列表。
        lo: 区间左端点（闭）。
        hi: 区间右端点（闭）。
        mid: 区间中位下标，需满足 lo <= mid <= hi。

    Returns:
        (最左相等下标, 最右相等下标)。

    Time: 最坏 O(n)；Space: O(1)。
    """
    value = data[mid]
    left = mid
    while left - 1 >= lo and data[left - 1] == value:
        left -= 1
    right = mid
    while right + 1 <= hi and data[right + 1] == value:
        right += 1
    return left, right


def find_modes(numbers: Sequence[int], max_log: int = 200) -> ModeResult:
    """使用分治法求解整数多重集的所有众数及重数。

    Args:
        numbers: 整数多重集（任意可转换为 int 的整数序列，允许重复）。
        max_log: 递归日志最多保留的条数，默认 200 条，超出则截断。

    Returns:
        ModeResult，含排序序列、全部众数、最大重数、递归日志及对拍信息。

    Raises:
        ValueError: 输入为空或包含非整数元素。

    Time: O(n log n)，主要为排序开销；分治部分均摊接近 O(n)。
    Space: O(n)，排序副本、日志与 Counter 对拍数据。
    """
    data = _validate_and_parse_ints(numbers)
    data.sort()

    best_count = 0
    modes_set: set[int] = set()
    steps: List[ModeStep] = []
    truncated = False

    def push_step(step: ModeStep) -> None:
        """把一条日志加入结果；超过 max_log 则截断。"""
        nonlocal truncated
        if len(steps) < max_log:
            steps.append(step)
        else:
            truncated = True

    def solve(lo: int, hi: int) -> None:
        """递归处理闭区间 [lo, hi]。"""
        nonlocal best_count
        length = hi - lo + 1
        if length <= 0:
            return
        # 剪枝：区间长度不足以超过当前最大重数，无法产生更优或并列众数
        if length < best_count:
            push_step(
                ModeStep(
                    left=lo,
                    right=hi,
                    mid_value=data[(lo + hi) // 2],
                    low_pos=lo,
                    high_pos=hi,
                    count=0,
                    best_count=best_count,
                    action="剪枝（区间长度小于当前最大重数）",
                )
            )
            return

        mid = (lo + hi) // 2
        left_pos, right_pos = _count_block(data, lo, hi, mid)
        count = right_pos - left_pos + 1
        value = data[mid]

        if count > best_count:
            best_count = count
            modes_set.clear()
            modes_set.add(value)
            action = "发现更优众数，更新候选"
        elif count == best_count:
            modes_set.add(value)
            action = "并列众数，加入候选"
        else:
            action = "重数不足，不更新"

        push_step(
            ModeStep(
                left=lo,
                right=hi,
                mid_value=value,
                low_pos=left_pos,
                high_pos=right_pos,
                count=count,
                best_count=best_count,
                action=action,
            )
        )

        # 递归左右两侧；lo/hi 越界时 solve 会因 length <= 0 直接返回
        solve(lo, left_pos - 1)
        solve(right_pos + 1, hi)

    solve(0, len(data) - 1)

    # 与 collections.Counter 暴力解法对拍，验证正确性
    counter = Counter(data)
    max_counter = max(counter.values())
    counter_modes = sorted(value for value, cnt in counter.items() if cnt == max_counter)
    algorithm_modes = sorted(modes_set)
    consistent = (max_counter == best_count) and (counter_modes == algorithm_modes)

    return ModeResult(
        sorted_data=data,
        modes=algorithm_modes,
        max_count=best_count,
        steps=steps,
        counter_result=(counter_modes, max_counter),
        counter_consistent=consistent,
        truncated_log=truncated,
    )


def brute_force_modes(numbers: Sequence[int]) -> Tuple[List[int], int]:
    """使用 Counter 暴力统计众数，用于对拍与教学对比。

    Args:
        numbers: 整数多重集。

    Returns:
        (升序众数列表, 最大重数)。

    Raises:
        ValueError: 输入为空。

    Time: O(n)；Space: O(不同元素个数)。
    """
    data = list(numbers)
    if not data:
        raise ValueError("输入不能为空，请至少输入一个整数。")
    counter = Counter(data)
    max_count = max(counter.values())
    modes = sorted(value for value, cnt in counter.items() if cnt == max_count)
    return modes, max_count
