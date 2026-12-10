"""后量子密码迁移规划（众数场景）。

把“统计握手日志里最常用的旧算法”映射为众数问题：

- 输入一列握手使用的密钥交换算法名称；
- 按字典序为不同名称分配整数编码（1..k），名称与编码一一对应；
- 调用 ``algorithms.mode.find_modes`` 求整数编码的众数与重数；
- 再把编码还原为算法名称，输出并列众数、重数与占比（重数 / 总条数）。

政策背景与官方来源见项目 README 的“应用背景”一节。
本模块只依赖标准库与 ``algorithms.mode``，不导入任何 GUI 库。
所有内置数据均为**示例数据**，算法名称与出现次数不代表真实握手流量。
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Sequence

from algorithms.mode import ModeResult, find_modes


@dataclass(frozen=True)
class ModeEntry:
    """一种算法在统计结果中的条目。

    Attributes:
        name: 算法名称。
        code: 映射后的整数编码（按字典序从 1 开始分配）。
        count: 出现次数。
        ratio: 占比 = 出现次数 / 总条数。
        is_mode: 是否为众数（并列众数均为 True）。
    """

    name: str
    code: int
    count: int
    ratio: float
    is_mode: bool


@dataclass
class ModeScenarioResult:
    """众数场景统计结果。

    Attributes:
        modes: 全部并列众数条目（按名称字典序）。
        max_count: 最大重数。
        total: 输入名称总条数。
        ratio: 众数占比 = max_count / total。
        distinct: 全部不同算法的统计条目（按次数降序、名称升序）。
        raw: 底层 ``find_modes`` 原始结果。
    """

    modes: List[ModeEntry]
    max_count: int
    total: int
    ratio: float
    distinct: List[ModeEntry]
    raw: ModeResult


def _tokenize_names(names: Sequence[str]) -> List[str]:
    """校验并清洗算法名称列表。

    Args:
        names: 原始名称序列，允许带首尾空白。

    Returns:
        清洗后的非空名称列表（保留原始顺序与重复）。

    Raises:
        ValueError: 输入为空或含空白名称。

    Time: O(n)。
    """
    if not names:
        raise ValueError("算法名称列表不能为空，请至少提供一条示例记录。")
    cleaned: List[str] = []
    for index, name in enumerate(names):
        if not isinstance(name, str):
            raise ValueError(f"第 {index + 1} 条记录不是字符串：{name!r}")
        token = name.strip()
        if not token:
            raise ValueError(f"第 {index + 1} 条记录的算法名称不能为空。")
        cleaned.append(token)
    return cleaned


def analyze_handshake_algorithms(names: Sequence[str]) -> ModeScenarioResult:
    """统计握手算法名称的众数并还原名称。

    Args:
        names: 一列握手密钥交换算法名称（示例数据）。

    Returns:
        :class:`ModeScenarioResult` 统计结果。

    Raises:
        ValueError: 输入为空、含非字符串或空白名称。

    Time: O(n log n)（排序与分治众数），与 ``find_modes`` 一致。
    """
    cleaned = _tokenize_names(names)

    code_of: Dict[str, int] = {}
    name_of: Dict[int, str] = {}
    for name in sorted(set(cleaned)):
        code = len(code_of) + 1
        code_of[name] = code
        name_of[code] = name

    codes = [code_of[name] for name in cleaned]
    raw = find_modes(codes)

    counts = Counter(codes)
    total = len(codes)
    max_count = raw.max_count

    mode_codes = list(raw.modes)
    modes = [
        ModeEntry(
            name=name_of[code],
            code=code,
            count=counts[code],
            ratio=counts[code] / total,
            is_mode=True,
        )
        for code in mode_codes
    ]
    modes.sort(key=lambda entry: entry.name)

    distinct: List[ModeEntry] = []
    for code, count in counts.items():
        distinct.append(
            ModeEntry(
                name=name_of[code],
                code=code,
                count=count,
                ratio=count / total,
                is_mode=count == max_count,
            )
        )
    distinct.sort(key=lambda entry: (-entry.count, entry.name))

    return ModeScenarioResult(
        modes=modes,
        max_count=max_count,
        total=total,
        ratio=max_count / total,
        distinct=distinct,
        raw=raw,
    )


def split_names(text: str) -> List[str]:
    """把多行/空格/逗号分隔的文本拆分为名称列表。

    Args:
        text: 用户粘贴的文本。

    Returns:
        名称列表；文本为空时返回空列表。

    Time: O(len(text))。
    """
    return text.replace(",", " ").replace("，", " ").split()


def example_handshakes() -> List[str]:
    """返回内置 20 条示例握手算法名称（示例数据，非真实流量）。"""
    return (
        ["X25519"] * 8
        + ["ECDHE-RSA"] * 6
        + ["ECDHE-ECDSA"] * 3
        + ["DHE-RSA"] * 2
        + ["RSA"] * 1
    )
