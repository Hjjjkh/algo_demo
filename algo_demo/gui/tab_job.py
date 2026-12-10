"""带时限的作业排序页签。

左侧输入作业数 n、时限 d、收益 p；
右侧展示最大总收益、0/1 起始调度序列、丢弃作业，
以及 Canvas 时间槽甘特图（选中与丢弃作业分色），
下方日志展示并查集 parent 数组变化（仅 n <= 30 时记录）。
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import List, Optional

from algorithms.job_schedule import JobScheduleResult, schedule_jobs

from .common import BaseTab, parse_float_list, parse_int_list

EXAMPLE_D = "2 1 2 1"
EXAMPLE_P = "100 10 15 27"

SELECTED_COLOR = "#66bb6a"
SELECTED_OUTLINE = "#2e7d32"
DROPPED_COLOR = "#ef9a9a"
DROPPED_OUTLINE = "#c62828"
EMPTY_COLOR = "#eceff1"
EMPTY_OUTLINE = "#b0bec5"


class JobTab(BaseTab):
    """作业排序演示页签。"""

    title = "作业排序"

    def __init__(self, master: tk.Misc) -> None:
        self.d_text: tk.Text
        self.p_text: tk.Text
        self.summary_label: ttk.Label
        self.seq_label: ttk.Label
        self.dropped_label: ttk.Label
        self.canvas: tk.Canvas
        self._last_result: Optional[JobScheduleResult] = None
        super().__init__(master)

    # ---- 输入区 ----
    def build_inputs(self, parent: ttk.Frame) -> None:
        """构建左侧输入区。"""
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(5, weight=1)

        ttk.Label(parent, text="作业时限 d（正整数，空格/逗号分隔）：").grid(
            row=0, column=0, sticky="w"
        )
        d_frame = ttk.Frame(parent)
        d_frame.grid(row=1, column=0, sticky="nsew", pady=(2, 8))
        d_frame.columnconfigure(0, weight=1)
        d_frame.rowconfigure(0, weight=1)
        self.d_text = self.make_text(d_frame, height=5)
        self.attach_scroll(d_frame, self.d_text)

        ttk.Label(parent, text="作业收益 p（正数，空格/逗号分隔）：").grid(
            row=2, column=0, sticky="w"
        )
        p_frame = ttk.Frame(parent)
        p_frame.grid(row=3, column=0, sticky="nsew", pady=(2, 8))
        p_frame.columnconfigure(0, weight=1)
        p_frame.rowconfigure(0, weight=1)
        self.p_text = self.make_text(p_frame, height=5)
        self.attach_scroll(p_frame, self.p_text)

        tip = ttk.Label(
            parent,
            text=(
                "说明：时限会截断为 min(d_i, n)；\n"
                "收益降序处理，收益相同按下标升序；\n"
                "并查集 parent 快照仅在 n <= 30 时记录。"
            ),
            wraplength=220,
            foreground="#555555",
        )
        tip.grid(row=4, column=0, sticky="nw")

    # ---- 结果区 ----
    def build_result(self, parent: ttk.Frame) -> None:
        """构建右侧结果区。"""
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(4, weight=1)

        ttk.Label(parent, text="最大总收益", style="KeyValue.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.summary_label = ttk.Label(
            parent, text="（尚未运行）", style="Result.TLabel", foreground="#b71c1c"
        )
        self.summary_label.grid(row=1, column=0, sticky="w", pady=(0, 4))

        self.seq_label = ttk.Label(parent, text="调度序列：（尚未运行）", wraplength=560)
        self.seq_label.grid(row=2, column=0, sticky="w")

        self.dropped_label = ttk.Label(parent, text="丢弃作业：（尚未运行）", wraplength=560)
        self.dropped_label.grid(row=3, column=0, sticky="w", pady=(2, 6))

        canvas_frame = ttk.LabelFrame(parent, text="时间槽甘特图", padding=4)
        canvas_frame.grid(row=4, column=0, sticky="nsew")
        canvas_frame.columnconfigure(0, weight=1)
        canvas_frame.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(
            canvas_frame, background="#fafafa", highlightthickness=1,
            highlightbackground="#cfd8dc",
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")

        legend = ttk.Frame(parent)
        legend.grid(row=5, column=0, sticky="w", pady=(6, 0))
        ttk.Label(legend, text="图例：").pack(side="left")
        for color, outline, text in (
            (SELECTED_COLOR, SELECTED_OUTLINE, "已安排"),
            (DROPPED_COLOR, DROPPED_OUTLINE, "被丢弃"),
            (EMPTY_COLOR, EMPTY_OUTLINE, "空闲槽"),
        ):
            box = tk.Canvas(legend, width=16, height=16, highlightthickness=0)
            box.create_rectangle(1, 1, 15, 15, fill=color, outline=outline)
            box.pack(side="left", padx=(4, 2))
            ttk.Label(legend, text=text).pack(side="left", padx=(0, 10))

    # ---- 运行 ----
    def run(self) -> None:
        """解析输入并执行贪心 + 并查集作业排序。"""
        d = parse_int_list(self.d_text.get("1.0", "end"), "作业时限 d")
        p = parse_float_list(self.p_text.get("1.0", "end"), "作业收益 p")
        if len(d) != len(p):
            raise ValueError(
                f"时限个数 {len(d)} 与收益个数 {len(p)} 必须一致。"
            )
        result = schedule_jobs(d, p)
        self._last_result = result
        self._render(result, d, p)

    def _render(
        self, result: JobScheduleResult, deadlines: List[int], profits: List[float]
    ) -> None:
        """渲染作业排序结果。"""
        self.summary_label.configure(text=f"{result.total_profit:.4f}")
        zero = "、".join(str(x) for x in result.job_sequence_zero_based) or "（无）"
        one = "、".join(str(x) for x in result.job_sequence_one_based) or "（无）"
        self.seq_label.configure(
            text=(
                f"调度序列（0 起始，按时间槽）：({zero})\n"
                f"调度序列（1 起始，按时间槽）：({one})"
            )
        )
        if result.dropped:
            dropped_text = "、".join(str(x) for x in result.dropped)
        else:
            dropped_text = "（无）"
        self.dropped_label.configure(text=f"丢弃作业（0 起始）：{dropped_text}")

        self._draw_gantt(result, deadlines, profits)

        # 过程日志 + parent 快照
        self.clear_log()
        self.append_log(f"[输入] n = {len(deadlines)}, 时间槽上限 = {result.max_slot}")
        self.append_log("[贪心过程]（按收益降序、下标升序）")
        for step in result.steps:
            if step.parent_snapshot is not None:
                snapshot = " ".join(str(x) for x in step.parent_snapshot)
                parent_text = f" parent=[{snapshot}]"
            else:
                parent_text = " parent=（n>30，不记录）"
            self.append_log(
                f"  作业{step.job_index} 时限={step.deadline} 收益={step.profit:g} "
                f"-> {step.action}{parent_text}"
            )
        self.append_log(
            f"[完成] 最大总收益 = {result.total_profit:.4f}，"
            f"调度 = {result.job_sequence_zero_based}。"
        )

    def _draw_gantt(
        self, result: JobScheduleResult, deadlines: List[int], profits: List[float]
    ) -> None:
        """绘制时间槽甘特图。"""
        self.canvas.delete("all")
        width = max(self.canvas.winfo_width(), 200)
        height = max(self.canvas.winfo_height(), 160)
        max_slot = max(result.max_slot, 1)

        margin_left = 70
        margin_right = 20
        margin_top = 24
        margin_bottom = 24
        usable_w = max(width - margin_left - margin_right, 40)
        usable_h = max(height - margin_top - margin_bottom, 40)
        slot_w = usable_w / max_slot

        # 槽位分配
        slot_to_job = {slot: job for slot, job in result.schedule}
        dropped_set = set(result.dropped)

        for slot in range(1, max_slot + 1):
            x1 = margin_left + (slot - 1) * slot_w
            x2 = x1 + slot_w
            y1 = margin_top
            y2 = margin_top + usable_h * 0.55
            if slot in slot_to_job:
                job = slot_to_job[slot]
                fill, outline = SELECTED_COLOR, SELECTED_OUTLINE
                label = f"作业{job}"
            else:
                fill, outline = EMPTY_COLOR, EMPTY_OUTLINE
                label = "空闲"
            self.canvas.create_rectangle(
                x1 + 2, y1, x2 - 2, y2, fill=fill, outline=outline, width=2
            )
            self.canvas.create_text(
                (x1 + x2) / 2, (y1 + y2) / 2, text=label, font=("TkDefaultFont", 9)
            )
            self.canvas.create_text(
                (x1 + x2) / 2, y2 + 12, text=f"槽{slot}", font=("TkDefaultFont", 8)
            )

        # 下方列出被丢弃作业
        base_y = margin_top + usable_h * 0.55 + 34
        if result.dropped:
            self.canvas.create_text(
                margin_left, base_y, anchor="w", text="被丢弃的作业：",
                font=("TkDefaultFont", 9, "bold"),
            )
            line = "  ".join(
                f"作业{job}(时限{deadlines[job]}, 收益{profits[job]:g})"
                for job in result.dropped
            )
            self.canvas.create_text(
                margin_left, base_y + 20, anchor="w", text=line,
                font=("TkDefaultFont", 8), fill=DROPPED_OUTLINE,
            )

    # ---- 清空 / 示例 ----
    def clear(self) -> None:
        """复位输入与结果。"""
        self.set_text(self.d_text, "")
        self.set_text(self.p_text, "")
        self.summary_label.configure(text="（尚未运行）")
        self.seq_label.configure(text="调度序列：（尚未运行）")
        self.dropped_label.configure(text="丢弃作业：（尚未运行）")
        self.canvas.delete("all")
        self._last_result = None

    def load_example(self) -> None:
        """载入指导书示例。"""
        self.set_text(self.d_text, EXAMPLE_D)
        self.set_text(self.p_text, EXAMPLE_P)
