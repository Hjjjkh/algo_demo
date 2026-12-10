"""后量子密码迁移规划（作业排序场景）。

把“给待迁移系统排期”映射为“带时限的作业排序”：

- 每个系统 = 一个作业；
- 截止年份 = 作业时限（相对基准年换算为整数时间槽）；
- 风险分值 = 作业收益（风险越高越优先保留在迁移计划中）。

时间槽换算约定：``时限 = 截止年份 − 基准年``，基准年默认 2026，
因此最低可规划年份为 2027，槽号从 1 开始；规划年份 = 基准年 + 槽号。

政策背景与官方来源见项目 README 的“应用背景”一节。
本模块只依赖标准库与 ``algorithms.job_schedule``，不导入任何 GUI 库。
所有内置数据均为**示例数据**，仅用于课堂演示，不代表真实资产清单。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence

from algorithms.job_schedule import JobScheduleResult, schedule_jobs

# 时间槽换算基准年（仅用于内部换算）
BASE_YEAR = 2026


@dataclass(frozen=True)
class MigrationSystem:
    """一条待迁移系统记录。

    Attributes:
        name: 系统名称。
        deadline_year: 截止年份（整数，需大于基准年）。
        risk_score: 风险分值（正数，越大越优先）。
    """

    name: str
    deadline_year: int
    risk_score: float


@dataclass(frozen=True)
class MigrationEntry:
    """迁移计划中的一条结果。

    Attributes:
        name: 系统名称。
        deadline_year: 原始截止年份。
        risk_score: 风险分值。
        slot: 分配的时间槽（1 起始）；未排期时为 0。
        planned_year: 计划迁移年份（基准年 + 槽号）；未排期时为 None。
        scheduled: 是否已被排期。
    """

    name: str
    deadline_year: int
    risk_score: float
    slot: int
    planned_year: Optional[int]
    scheduled: bool


@dataclass
class MigrationPlan:
    """迁移排期结果。

    Attributes:
        base_year: 时间槽换算基准年。
        entries: 全部条目，已排期（按槽号升序）在前，被推迟在后。
        scheduled: 已排期条目（按槽号升序）。
        dropped: 被推迟条目（按输入顺序）。
        total_risk: 已排期系统的风险分值总和。
        raw: 底层作业排序原始结果，便于查看过程日志。
    """

    base_year: int
    entries: List[MigrationEntry]
    scheduled: List[MigrationEntry]
    dropped: List[MigrationEntry]
    total_risk: float
    raw: JobScheduleResult


def deadline_year_to_slot(year: int, base_year: int = BASE_YEAR) -> int:
    """把截止年份换算为作业排序使用的时间槽。

    Args:
        year: 截止年份，必须为整数且大于基准年。
        base_year: 换算基准年，默认 :data:`BASE_YEAR`。

    Returns:
        时间槽编号，从 1 开始。

    Raises:
        ValueError: 年份不是整数或未晚于基准年。

    Time: O(1)。
    """
    if isinstance(year, bool) or not isinstance(year, int):
        raise ValueError(f"截止年份必须是整数：{year!r}")
    slot = year - base_year
    if slot < 1:
        raise ValueError(
            f"截止年份 {year} 必须大于基准年 {base_year}（最早可规划 {base_year + 1}）。"
        )
    return slot


def plan_migration(
    systems: Sequence[MigrationSystem], base_year: int = BASE_YEAR
) -> MigrationPlan:
    """根据系统清单生成迁移排期计划。

    调用 ``algorithms.job_schedule.schedule_jobs`` 完成贪心 + 并查集排期，
    再把时间槽与系统信息还原为可读的计划。

    Args:
        systems: 待迁移系统列表，至少一条，且少于 1000 条。
        base_year: 时间槽换算基准年。

    Returns:
        :class:`MigrationPlan` 迁移排期结果。

    Raises:
        ValueError: 输入为空、数量越界或任一条记录字段非法。

    Time: O(n log n + n α(n))，与底层作业排序一致。
    """
    if isinstance(base_year, bool) or not isinstance(base_year, int):
        raise ValueError(f"基准年份必须是整数：{base_year!r}")
    if not systems:
        raise ValueError("系统清单不能为空，请至少添加一条待迁移系统。")
    if len(systems) >= 1000:
        raise ValueError("系统数量必须小于 1000。")

    deadlines: List[int] = []
    profits: List[float] = []
    normalized: List[MigrationSystem] = []
    for index, system in enumerate(systems):
        if not isinstance(system, MigrationSystem):
            raise ValueError(f"第 {index + 1} 条记录类型非法。")
        name = system.name.strip() if isinstance(system.name, str) else ""
        if not name:
            raise ValueError(f"第 {index + 1} 条记录的系统名称不能为空。")
        slot = deadline_year_to_slot(system.deadline_year, base_year)
        try:
            risk = float(system.risk_score)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"系统“{name}”的风险分值不是合法数字：{system.risk_score!r}"
            ) from exc
        if risk <= 0:
            raise ValueError(f"系统“{name}”的风险分值必须为正数：{risk:g}")
        deadlines.append(slot)
        profits.append(risk)
        normalized.append(MigrationSystem(name, system.deadline_year, risk))

    raw = schedule_jobs(deadlines, profits)

    slot_of = {job_index: slot for slot, job_index in raw.schedule}
    dropped_set = set(raw.dropped)

    scheduled: List[MigrationEntry] = []
    dropped: List[MigrationEntry] = []
    for index, system in enumerate(normalized):
        if index in dropped_set:
            dropped.append(
                MigrationEntry(
                    name=system.name,
                    deadline_year=system.deadline_year,
                    risk_score=system.risk_score,
                    slot=0,
                    planned_year=None,
                    scheduled=False,
                )
            )
        else:
            slot = slot_of[index]
            scheduled.append(
                MigrationEntry(
                    name=system.name,
                    deadline_year=system.deadline_year,
                    risk_score=system.risk_score,
                    slot=slot,
                    planned_year=base_year + slot,
                    scheduled=True,
                )
            )

    scheduled.sort(key=lambda entry: entry.slot)
    return MigrationPlan(
        base_year=base_year,
        entries=scheduled + dropped,
        scheduled=scheduled,
        dropped=dropped,
        total_risk=raw.total_profit,
        raw=raw,
    )


def example_systems() -> List[MigrationSystem]:
    """返回内置的 6 条示例系统（示例数据，非真实清单）。"""
    return [
        MigrationSystem("TLS 握手网关（RSA-2048）", 2029, 95.0),
        MigrationSystem("VPN 远程接入（ECDH）", 2028, 88.0),
        MigrationSystem("代码签名服务（RSA-3072）", 2031, 72.0),
        MigrationSystem("设备固件签名（ECDSA P-256）", 2033, 60.0),
        MigrationSystem("内部 CA 根证书（RSA-4096）", 2030, 81.0),
        MigrationSystem("邮件加密网关（RSA-2048）", 2032, 55.0),
    ]
