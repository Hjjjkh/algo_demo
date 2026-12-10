"""带时限的作业排序（贪心法 + 并查集）。

问题：给定 n 个作业，每个作业有一个截止时限 d_i（单位时间槽）和
收益 p_i。每个时间槽最多安排一个作业，求在时限内可完成作业的
最大总收益及一种调度方案。

贪心策略：按收益从高到低依次尝试安排每个作业，把作业放到
不大于其时限的最晚空闲时间槽。若没有空闲槽则放弃该作业。

并查集优化：用 parent[x] 表示 “不大于 x 的最晚空闲槽”。
初始 parent[x] = x。安排作业占用槽 s 后，把 s 并到 s-1：
    parent[s] = find(s - 1)
这样查找最晚空闲槽的复杂度近似 O(α(n))。

关键处理（本题明确要求）：
1. 时限截断为 ``min(d_i, n)``，并查集大小为 ``min(max(d_i), n)``。
   因为最多只有 n 个作业，超过 n 的时限没有实际意义。
2. 收益降序排序，收益相同时按下标升序（稳定、可复现）。
3. 输出同时给出 0 起始与 1 起始两种作业序列。
4. 并查集 parent 快照仅在 n <= 30 时记录，避免大输入产生过多数据。

本模块不导入任何 GUI 库。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

# 作业数上限（不含），题目要求 0 < n < 1000
MAX_JOBS_EXCLUSIVE = 1000
# 记录 parent 快照的最大作业数
SNAPSHOT_LIMIT = 30


@dataclass
class JobStep:
    """处理单个作业时的过程记录。

    Attributes:
        job_index: 作业下标（0 起始）。
        deadline: 作业时限。
        profit: 作业收益。
        slot: 被安排的时间槽（1 起始）；0 表示未安排。
        action: 动作描述，如 “安排到时间槽 x”“无空闲槽，放弃”。
        parent_snapshot: 该步处理后的并查集 parent 数组副本；
            n > 30 时为 None（不记录）。
    """

    job_index: int
    deadline: int
    profit: float
    slot: int
    action: str
    parent_snapshot: Optional[List[int]] = None


@dataclass
class JobScheduleResult:
    """作业排序结果。

    Attributes:
        total_profit: 最大总收益。
        schedule: 已安排作业列表，元素为 (时间槽, 作业下标)，按时间槽升序。
        dropped: 被放弃的作业下标列表（按输入下标升序）。
        steps: 贪心处理过程日志。
        job_sequence_zero_based: 按时间槽顺序排列的作业下标（0 起始）。
        job_sequence_one_based: 按时间槽顺序排列的作业编号（1 起始）。
        max_slot: 并查集可用的最大时间槽数 min(max(d), n)。
        snapshots_recorded: 是否记录了 parent 快照。
    """

    total_profit: float
    schedule: List[Tuple[int, int]]
    dropped: List[int]
    steps: List[JobStep] = field(default_factory=list)
    job_sequence_zero_based: List[int] = field(default_factory=list)
    job_sequence_one_based: List[int] = field(default_factory=list)
    max_slot: int = 0
    snapshots_recorded: bool = False


def _validate_inputs(
    deadlines: Sequence[int], profits: Sequence[float]
) -> Tuple[List[int], List[float]]:
    """校验作业时限与收益。

    Args:
        deadlines: 各作业时限序列，要求为正整数。
        profits: 各作业收益序列，要求为正数。

    Returns:
        转换后的 (时限列表, 收益列表)。

    Raises:
        ValueError: 数量不一致、n 超范围、时限非正整数、收益非正数。

    Time: O(n)；Space: O(n)。
    """
    d_list = list(deadlines)
    p_list = list(profits)
    n = len(d_list)
    if n != len(p_list):
        raise ValueError(
            f"作业数与收益数必须一致：时限 {n} 个，收益 {len(p_list)} 个。"
        )
    if n == 0:
        raise ValueError("作业数必须大于 0。")
    if n >= MAX_JOBS_EXCLUSIVE:
        raise ValueError(f"作业数必须小于 {MAX_JOBS_EXCLUSIVE}，当前为 {n}。")

    deadlines_int: List[int] = []
    for idx, value in enumerate(d_list):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"第 {idx + 1} 个作业的时限不是整数：{value!r}")
        if value <= 0:
            raise ValueError(f"第 {idx + 1} 个作业的时限必须为正整数：{value}")
        deadlines_int.append(int(value))

    profits_float: List[float] = []
    for idx, value in enumerate(p_list):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"第 {idx + 1} 个作业的收益不是数字：{value!r}")
        if value <= 0:
            raise ValueError(f"第 {idx + 1} 个作业的收益必须为正数：{value}")
        profits_float.append(float(value))

    return deadlines_int, profits_float


def _make_parent(size: int) -> List[int]:
    """初始化并查集，parent[i] = i，0 号为哨兵。"""
    return list(range(size + 1))


def _find(parent: List[int], x: int) -> int:
    """查找并查集根结点，带路径压缩（迭代实现，避免递归过深）。

    Args:
        parent: 并查集数组。
        x: 待查找的时间槽。

    Returns:
        不大于 x 的最晚空闲槽；0 表示没有空闲槽。

    Time: 近似 O(α(n))。
    """
    root = x
    while parent[root] != root:
        root = parent[root]
    # 路径压缩
    while parent[x] != root:
        parent[x], x = root, parent[x]
    return root


def _stable_sort_indices(profits: List[float]) -> List[int]:
    """按收益降序、下标升序对作业下标排序。

    使用 ( -profit, index ) 作为键，保证收益相同时下标小的在前，
    结果稳定可复现。

    Time: O(n log n)。
    """
    return sorted(range(len(profits)), key=lambda i: (-profits[i], i))


def schedule_jobs(
    deadlines: Sequence[int], profits: Sequence[float]
) -> JobScheduleResult:
    """带时限作业排序（贪心 + 并查集）。

    Args:
        deadlines: 各作业时限，正整数序列。
        profits: 各作业收益，正数序列，长度与 deadlines 一致。

    Returns:
        JobScheduleResult，含最大总收益、调度序列、丢弃作业与过程日志。

    Raises:
        ValueError: 输入非法（见 _validate_inputs）。

    Time: O(n log n + n α(n))，主要开销为排序。
    Space: O(n + D)，D = min(max(d), n) <= n。
    """
    d_list, p_list = _validate_inputs(deadlines, profits)
    n = len(d_list)

    # 时间槽上限：min(max(时限), n)
    max_slot = min(max(d_list), n)
    parent = _make_parent(max_slot)
    record_snapshot = n <= SNAPSHOT_LIMIT

    order = _stable_sort_indices(p_list)

    schedule: List[Tuple[int, int]] = []
    dropped: List[int] = []
    steps: List[JobStep] = []
    total_profit = 0.0

    for job_index in order:
        deadline = min(d_list[job_index], max_slot)
        slot = _find(parent, deadline)
        if slot > 0:
            schedule.append((slot, job_index))
            total_profit += p_list[job_index]
            # 占用该槽后，把该槽并到前一槽
            parent[slot] = _find(parent, slot - 1)
            action = f"安排到时间槽 {slot}"
            step_slot = slot
        else:
            dropped.append(job_index)
            action = "无可用空闲槽，放弃"
            step_slot = 0

        snapshot = list(parent) if record_snapshot else None
        steps.append(
            JobStep(
                job_index=job_index,
                deadline=d_list[job_index],
                profit=p_list[job_index],
                slot=step_slot,
                action=action,
                parent_snapshot=snapshot,
            )
        )

    # 按时间槽升序输出
    schedule.sort(key=lambda item: item[0])
    dropped.sort()
    zero_based = [job for _, job in schedule]
    one_based = [job + 1 for job in zero_based]

    return JobScheduleResult(
        total_profit=total_profit,
        schedule=schedule,
        dropped=dropped,
        steps=steps,
        job_sequence_zero_based=zero_based,
        job_sequence_one_based=one_based,
        max_slot=max_slot,
        snapshots_recorded=record_snapshot,
    )


def naive_schedule(
    deadlines: Sequence[int], profits: Sequence[float]
) -> Tuple[float, List[Tuple[int, int]]]:
    """O(n^2) 朴素贪心：从时限向下逐个扫描找最晚空闲槽（用于对拍）。

    与并查集版本使用相同的收益降序、下标升序排序，因此得到相同的
    调度方案；区别仅在于查找空闲槽的方式。

    Args:
        deadlines: 各作业时限，正整数序列。
        profits: 各作业收益，正数序列。

    Returns:
        (最大总收益, 按时间槽升序的 (时间槽, 作业下标) 列表)。

    Raises:
        ValueError: 输入非法。

    Time: O(n log n + n * D)，D <= n，最坏 O(n^2)。
    Space: O(n)。
    """
    d_list, p_list = _validate_inputs(deadlines, profits)
    n = len(d_list)
    max_slot = min(max(d_list), n)
    occupied = [False] * (max_slot + 1)

    order = _stable_sort_indices(p_list)
    schedule: List[Tuple[int, int]] = []
    total_profit = 0.0

    for job_index in order:
        deadline = min(d_list[job_index], max_slot)
        slot = 0
        # 从时限向下线性扫描，找最晚空闲槽
        for candidate in range(deadline, 0, -1):
            if not occupied[candidate]:
                slot = candidate
                break
        if slot > 0:
            occupied[slot] = True
            schedule.append((slot, job_index))
            total_profit += p_list[job_index]

    schedule.sort(key=lambda item: item[0])
    return total_profit, schedule


def compare_with_naive(
    deadlines: Sequence[int], profits: Sequence[float]
) -> Tuple[JobScheduleResult, float, List[Tuple[int, int]], bool]:
    """对拍：比较并查集版本与 O(n^2) 朴素版本的收益与调度方案。

    Args:
        deadlines: 各作业时限。
        profits: 各作业收益。

    Returns:
        (并查集结果, 朴素总收益, 朴素调度, 是否一致)。

    Time: O(n^2)；Space: O(n)。
    """
    result = schedule_jobs(deadlines, profits)
    naive_profit, naive_sched = naive_schedule(deadlines, profits)
    consistent = (
        abs(result.total_profit - naive_profit) <= 1e-9
        and result.schedule == naive_sched
    )
    return result, naive_profit, naive_sched, consistent
