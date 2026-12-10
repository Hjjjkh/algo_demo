"""众数问题页签。

页内包含两个子选项卡：

- “基础算法”：输入整数多重集，展示众数、排序序列（高亮众数）、
  Counter 对拍结果与分治递归日志。
- “应用场景：握手算法众数”：粘贴一列握手密钥交换算法名称（示例数据），
  映射为整数编码后调用分治众数，再还原名称输出众数、重数与占比。
"""

from __future__ import annotations

import random
import tkinter as tk
from tkinter import ttk
from typing import List, Optional

from algorithms.mode import ModeResult, find_modes

from .common import BaseTab, parse_int_list
from .scenarios.pqc_mode import (
    ModeScenarioResult,
    analyze_handshake_algorithms,
    example_handshakes,
    split_names,
)

EXAMPLE_TEXT = "1 2 2 2 3 5"


class _ModeDemoPanel(BaseTab):
    """众数基础算法演示面板。"""

    title = "基础算法"

    def __init__(self, master: tk.Misc) -> None:
        self.numbers_text: tk.Text
        self.n_entry: ttk.Entry
        self.min_entry: ttk.Entry
        self.max_entry: ttk.Entry
        self.summary_label: ttk.Label
        self.counter_label: ttk.Label
        self.sorted_text: tk.Text
        self.log_truncated_label: ttk.Label
        super().__init__(master)

    # ---- 输入区 ----
    def build_inputs(self, parent: ttk.Frame) -> None:
        """构建左侧输入区。"""
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=1)

        ttk.Label(parent, text="整数多重集（空格或逗号分隔）：").grid(
            row=0, column=0, sticky="w"
        )
        self.numbers_text = self.make_text(parent, height=8)
        self.numbers_text.grid(row=1, column=0, sticky="nsew", pady=(2, 8))

        random_frame = ttk.LabelFrame(parent, text="随机生成", padding=6)
        random_frame.grid(row=2, column=0, sticky="ew")

        ttk.Label(random_frame, text="个数 n:").grid(row=0, column=0, sticky="w")
        self.n_entry = ttk.Entry(random_frame, width=6)
        self.n_entry.insert(0, "20")
        self.n_entry.grid(row=0, column=1, padx=(2, 8))

        ttk.Label(random_frame, text="最小值:").grid(row=0, column=2, sticky="w")
        self.min_entry = ttk.Entry(random_frame, width=5)
        self.min_entry.insert(0, "1")
        self.min_entry.grid(row=0, column=3, padx=(2, 8))

        ttk.Label(random_frame, text="最大值:").grid(row=0, column=4, sticky="w")
        self.max_entry = ttk.Entry(random_frame, width=5)
        self.max_entry.insert(0, "10")
        self.max_entry.grid(row=0, column=5, padx=(2, 8))

        ttk.Button(random_frame, text="随机生成 n 个数", command=self._on_random).grid(
            row=1, column=0, columnspan=6, sticky="ew", pady=(6, 0)
        )

    # ---- 结果区 ----
    def build_result(self, parent: ttk.Frame) -> None:
        """构建右侧结果区。"""
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(3, weight=1)

        ttk.Label(parent, text="众数与重数", style="KeyValue.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.summary_label = ttk.Label(parent, text="（尚未运行）", style="Result.TLabel")
        self.summary_label.grid(row=1, column=0, sticky="w", pady=(2, 8))

        ttk.Label(parent, text="Counter 对拍验证").grid(row=2, column=0, sticky="w")
        self.counter_label = ttk.Label(parent, text="（尚未运行）", wraplength=360)
        self.counter_label.grid(row=3, column=0, sticky="nw")

        ttk.Label(parent, text="排序后序列（众数高亮）").grid(
            row=4, column=0, sticky="w", pady=(8, 2)
        )
        sorted_frame = ttk.Frame(parent)
        sorted_frame.grid(row=5, column=0, sticky="nsew")
        sorted_frame.columnconfigure(0, weight=1)
        sorted_frame.rowconfigure(0, weight=1)
        self.sorted_text = self.make_text(sorted_frame, height=5)
        self.attach_scroll(sorted_frame, self.sorted_text)
        self.sorted_text.tag_configure("mode", background="#ffd54f", foreground="#b71c1c")

        self.log_truncated_label = ttk.Label(parent, text="")
        self.log_truncated_label.grid(row=6, column=0, sticky="w", pady=(4, 0))

    # ---- 追加按钮 ----
    def extra_buttons(self, parent: ttk.Frame) -> None:
        """追加“仅统计运行”无额外按钮，保持统一布局。"""

    # ---- 随机生成 ----
    def _on_random(self) -> None:
        """按用户设置生成随机整数序列填入输入框。"""
        try:
            n = int(self.n_entry.get().strip())
            low = int(self.min_entry.get().strip())
            high = int(self.max_entry.get().strip())
        except ValueError:
            self.show_error("参数有误", "n、最小值、最大值都必须是整数。")
            return
        if n <= 0:
            self.show_error("参数有误", "个数 n 必须为正整数。")
            return
        if n > 100000:
            self.show_error("参数有误", "为保证界面流畅，n 不应超过 100000。")
            return
        if low > high:
            self.show_error("参数有误", "最小值不能大于最大值。")
            return
        numbers = [random.randint(low, high) for _ in range(n)]
        self.set_text(self.numbers_text, " ".join(str(x) for x in numbers))
        self.append_log(f"[提示] 已随机生成 {n} 个整数，范围 [{low}, {high}]。")

    # ---- 运行 ----
    def run(self) -> None:
        """解析输入并执行众数分治算法。"""
        raw = self.numbers_text.get("1.0", "end").strip()
        numbers = parse_int_list(raw, "整数多重集")
        result: ModeResult = find_modes(numbers)
        self._render(result)

    def _render(self, result: ModeResult) -> None:
        """把算法结果渲染到界面。"""
        modes_text = "、".join(str(x) for x in result.modes)
        self.summary_label.configure(
            text=f"众数：{modes_text}    重数：{result.max_count}"
        )

        counter_modes, counter_count = result.counter_result
        counter_text = "、".join(str(x) for x in counter_modes)
        if result.counter_consistent:
            self.counter_label.configure(
                text=f"Counter 结果：众数 {counter_text}，重数 {counter_count}\n"
                "判定：与分治结果一致"
            )
        else:
            self.counter_label.configure(
                text=f"Counter 结果：众数 {counter_text}，重数 {counter_count}\n"
                "判定：与分治结果不一致（请检查算法）"
            )

        # 渲染排序序列并高亮众数
        self.sorted_text.configure(state="normal")
        self.sorted_text.delete("1.0", "end")
        mode_set = set(result.modes)
        for value in result.sorted_data:
            start = self.sorted_text.index("end-1c")
            self.sorted_text.insert("end", f"{value} ")
            if value in mode_set:
                self.sorted_text.tag_add("mode", start, "end-1c")
        self.sorted_text.configure(state="disabled")

        self.log_truncated_label.configure(
            text="（日志仅显示前 200 条）" if result.truncated_log else ""
        )

        # 过程日志
        self.clear_log()
        self.append_log(f"[输入] n = {len(result.sorted_data)}")
        self.append_log("[分治过程] 区间、中位数、重数、动作：")
        for step in result.steps:
            self.append_log(
                f"  [{step.left}, {step.right}] 中位值={step.mid_value} "
                f"块=[{step.low_pos}, {step.high_pos}] 重数={step.count} "
                f"当前最优={step.best_count} -> {step.action}"
            )
        if result.truncated_log:
            self.append_log("  ...（后续日志已省略，仅保留前 200 条）")
        self.append_log(
            f"[完成] 众数 {result.modes}，最大重数 {result.max_count}。"
        )

    # ---- 清空 / 示例 ----
    def clear(self) -> None:
        """复位输入与结果。"""
        self.set_text(self.numbers_text, "")
        self.summary_label.configure(text="（尚未运行）")
        self.counter_label.configure(text="（尚未运行）")
        self.set_text(self.sorted_text, "")
        self.log_truncated_label.configure(text="")

    def load_example(self) -> None:
        """载入指导书示例。"""
        self.set_text(self.numbers_text, EXAMPLE_TEXT)


class PqcModePanel(BaseTab):
    """握手算法众数场景面板（示例数据）。

    粘贴一列握手密钥交换算法名称，映射为整数编码后调用分治众数，
    再还原为名称，展示众数、重数与占比（并列众数全部列出）。
    """

    title = "握手算法众数"

    def __init__(self, master: tk.Misc) -> None:
        self.names_text: tk.Text
        self.summary_label: ttk.Label
        self.tie_label: ttk.Label
        self.detail_tree: ttk.Treeview
        self._last_result: Optional[ModeScenarioResult] = None
        super().__init__(master)

    # ---- 输入区 ----
    def build_inputs(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(2, weight=1)

        ttk.Label(
            parent,
            text="示例数据：算法名称与次数仅用于演示，不代表真实握手流量",
            foreground="#b71c1c",
            wraplength=260,
        ).grid(row=0, column=0, sticky="w")

        ttk.Label(
            parent,
            text="握手密钥交换算法名称（每行一个，空格/逗号分隔，可粘贴）：",
            wraplength=260,
        ).grid(row=1, column=0, sticky="w", pady=(4, 2))

        text_frame = ttk.Frame(parent)
        text_frame.grid(row=2, column=0, sticky="nsew")
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)
        self.names_text = self.make_text(text_frame, height=14)
        self.attach_scroll(text_frame, self.names_text)

        ttk.Label(
            parent,
            text=(
                "说明：分治众数先把名称映射为整数编码，\n"
                "统计后再还原名称；并列众数全部列出。"
            ),
            foreground="#555555",
            wraplength=260,
        ).grid(row=3, column=0, sticky="w", pady=(4, 0))

    # ---- 结果区 ----
    def build_result(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(3, weight=1)

        ttk.Label(parent, text="众数 / 重数 / 占比", style="KeyValue.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.summary_label = ttk.Label(
            parent, text="（尚未运行）", style="Result.TLabel", foreground="#1b5e20"
        )
        self.summary_label.grid(row=1, column=0, sticky="w", pady=(0, 2))

        self.tie_label = ttk.Label(parent, text="", wraplength=520)
        self.tie_label.grid(row=2, column=0, sticky="w", pady=(0, 6))

        detail_frame = ttk.LabelFrame(parent, text="各算法统计（示例数据）", padding=4)
        detail_frame.grid(row=3, column=0, sticky="nsew")
        detail_frame.columnconfigure(0, weight=1)
        detail_frame.rowconfigure(0, weight=1)
        self.detail_tree = ttk.Treeview(
            detail_frame,
            columns=("name", "code", "count", "ratio", "is_mode"),
            show="headings",
            height=12,
        )
        for key, text, width, anchor in (
            ("name", "算法名", 150, "w"),
            ("code", "整数编码", 90, "center"),
            ("count", "次数", 70, "center"),
            ("ratio", "占比", 90, "center"),
            ("is_mode", "众数", 60, "center"),
        ):
            self.detail_tree.heading(key, text=text)
            self.detail_tree.column(key, width=width, anchor=anchor)
        self.detail_tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(
            detail_frame, orient="vertical", command=self.detail_tree.yview
        )
        scroll.grid(row=0, column=1, sticky="ns")
        self.detail_tree.configure(yscrollcommand=scroll.set)

    # ---- 运行 ----
    def run(self) -> None:
        raw = self.names_text.get("1.0", "end")
        names: List[str] = split_names(raw)
        if not names:
            raise ValueError("算法名称列表为空，请粘贴名称或点“载入示例”。")
        result = analyze_handshake_algorithms(names)
        self._last_result = result
        self._render(result)

    def _render(self, result: ModeScenarioResult) -> None:
        modes_text = "、".join(entry.name for entry in result.modes)
        self.summary_label.configure(
            text=(
                f"众数：{modes_text}    重数：{result.max_count}    "
                f"占比：{result.ratio * 100:.2f}%"
            )
        )
        if len(result.modes) > 1:
            self.tie_label.configure(
                text=(
                    f"并列众数：共 {len(result.modes)} 个，"
                    f"占比均为 {result.ratio * 100:.2f}%。"
                )
            )
        else:
            self.tie_label.configure(text=f"名称总数：{result.total} 条。")

        self.detail_tree.delete(*self.detail_tree.get_children())
        for entry in result.distinct:
            self.detail_tree.insert(
                "",
                "end",
                values=(
                    entry.name,
                    entry.code,
                    entry.count,
                    f"{entry.ratio * 100:.2f}%",
                    "是" if entry.is_mode else "",
                ),
            )

        self.clear_log()
        self.append_log("[示例数据] 算法名称与次数均为示例，不代表真实握手流量。")
        self.append_log(
            f"[映射] 共 {len(result.distinct)} 种算法，按字典序编码为 1.."
            f"{len(result.distinct)}；总条数 {result.total}。"
        )
        self.append_log(
            f"[众数] {modes_text}，重数 {result.max_count}，"
            f"占比 {result.ratio * 100:.2f}%。"
        )
        consistent = result.raw.counter_consistent
        self.append_log(
            "[对拍] 分治结果与 Counter "
            + ("一致。" if consistent else "不一致（请检查算法）。")
        )

    # ---- 清空 / 示例 ----
    def clear(self) -> None:
        self.set_text(self.names_text, "")
        self.summary_label.configure(text="（尚未运行）")
        self.tie_label.configure(text="")
        self.detail_tree.delete(*self.detail_tree.get_children())
        self._last_result = None

    def load_example(self) -> None:
        """载入内置 20 条示例握手算法名称（示例数据）。"""
        self.set_text(self.names_text, "\n".join(example_handshakes()))


class ModeTab(ttk.Frame):
    """众数页签：基础算法 + 握手算法众数场景。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=6)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        notebook = ttk.Notebook(self)
        notebook.grid(row=0, column=0, sticky="nsew")

        self.demo_panel = _ModeDemoPanel(notebook)
        self.mode_scenario_panel = PqcModePanel(notebook)
        notebook.add(self.demo_panel, text="基础算法")
        notebook.add(self.mode_scenario_panel, text="应用场景：握手算法众数")
