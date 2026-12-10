"""带时限的作业排序页签。

页内包含两个子选项卡：

- “基础算法”：左侧输入作业数 n、时限 d、收益 p；右侧展示最大总收益、
  0/1 起始调度序列、丢弃作业与时间槽甘特图，下方日志展示并查集 parent
  变化（仅 n <= 30 时记录）。
- “应用场景：后量子密码迁移规划”：把待迁移系统（截止年份、风险分值）
  映射为作业排序，输出迁移排期。所有数据均为示例数据。
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import List, Optional

from algorithms.job_schedule import JobScheduleResult, schedule_jobs

from .common import BaseTab, parse_float_list, parse_int_list
from .scenarios.pqc_migration import (
    BASE_YEAR,
    MigrationPlan,
    MigrationSystem,
    example_systems,
    plan_migration,
)

EXAMPLE_D = "2 1 2 1"
EXAMPLE_P = "100 10 15 27"

SELECTED_COLOR = "#66bb6a"
SELECTED_OUTLINE = "#2e7d32"
DROPPED_COLOR = "#ef9a9a"
DROPPED_OUTLINE = "#c62828"
EMPTY_COLOR = "#eceff1"
EMPTY_OUTLINE = "#b0bec5"


class _JobDemoPanel(BaseTab):
    """作业排序基础算法演示面板。"""

    title = "基础算法"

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


class PqcMigrationPanel(BaseTab):
    """后量子密码迁移规划场景面板（示例数据）。

    表格录入系统名、截止年份、风险分值，调用作业排序输出迁移排期。
    """

    title = "后量子密码迁移规划"

    def __init__(self, master: tk.Misc) -> None:
        self.systems_tree: ttk.Treeview
        self.name_entry: ttk.Entry
        self.year_entry: ttk.Entry
        self.risk_entry: ttk.Entry
        self.total_label: ttk.Label
        self.count_label: ttk.Label
        self.plan_tree: ttk.Treeview
        self._last_plan: Optional[MigrationPlan] = None
        super().__init__(master)

    # ---- 输入区 ----
    def build_inputs(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(2, weight=1)

        ttk.Label(
            parent,
            text="示例数据：仅用于课堂演示，非真实资产清单",
            foreground="#b71c1c",
        ).grid(row=0, column=0, sticky="w")

        ttk.Label(parent, text="待迁移系统（系统名 / 截止年份 / 风险分值）：").grid(
            row=1, column=0, sticky="w", pady=(4, 2)
        )

        table_frame = ttk.Frame(parent)
        table_frame.grid(row=2, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)
        self.systems_tree = ttk.Treeview(
            table_frame,
            columns=("name", "year", "risk"),
            show="headings",
            height=7,
        )
        self.systems_tree.heading("name", text="系统名")
        self.systems_tree.heading("year", text="截止年份")
        self.systems_tree.heading("risk", text="风险分值")
        self.systems_tree.column("name", width=200, anchor="w")
        self.systems_tree.column("year", width=80, anchor="center")
        self.systems_tree.column("risk", width=80, anchor="center")
        self.systems_tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.systems_tree.yview
        )
        scroll.grid(row=0, column=1, sticky="ns")
        self.systems_tree.configure(yscrollcommand=scroll.set)

        add_frame = ttk.LabelFrame(parent, text="新增一行", padding=6)
        add_frame.grid(row=3, column=0, sticky="ew", pady=(6, 2))
        for col in (1, 3, 5):
            add_frame.columnconfigure(col, weight=1)
        ttk.Label(add_frame, text="系统名").grid(row=0, column=0, sticky="w")
        self.name_entry = ttk.Entry(add_frame)
        self.name_entry.grid(row=1, column=0, columnspan=2, sticky="ew", padx=(0, 6))
        ttk.Label(add_frame, text="截止年份").grid(row=0, column=2, sticky="w")
        self.year_entry = ttk.Entry(add_frame, width=10)
        self.year_entry.grid(row=1, column=2, columnspan=2, sticky="ew", padx=(0, 6))
        ttk.Label(add_frame, text="风险分值").grid(row=0, column=4, sticky="w")
        self.risk_entry = ttk.Entry(add_frame, width=10)
        self.risk_entry.grid(row=1, column=4, columnspan=2, sticky="ew", padx=(0, 6))
        ttk.Button(add_frame, text="添加", command=self._on_add_row).grid(
            row=1, column=6, sticky="e"
        )

        ttk.Label(
            parent,
            text=(
                f"换算：基准年 {BASE_YEAR}，时限 = 截止年份 − {BASE_YEAR}，\n"
                "规划年份 = 基准年 + 槽号；勾选表格行后可点“删除选中”。"
            ),
            foreground="#555555",
            wraplength=260,
        ).grid(row=4, column=0, sticky="w", pady=(4, 0))

    # ---- 结果区 ----
    def build_result(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(3, weight=1)

        ttk.Label(parent, text="已排期系统总风险分值", style="KeyValue.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.total_label = ttk.Label(
            parent, text="（尚未运行）", style="Result.TLabel", foreground="#b71c1c"
        )
        self.total_label.grid(row=1, column=0, sticky="w", pady=(0, 2))

        self.count_label = ttk.Label(parent, text="已排期 / 推迟：（尚未运行）")
        self.count_label.grid(row=2, column=0, sticky="w", pady=(0, 4))

        plan_frame = ttk.LabelFrame(parent, text="迁移排期（示例数据）", padding=4)
        plan_frame.grid(row=3, column=0, sticky="nsew")
        plan_frame.columnconfigure(0, weight=1)
        plan_frame.rowconfigure(0, weight=1)
        self.plan_tree = ttk.Treeview(
            plan_frame,
            columns=("seq", "name", "deadline", "plan", "risk", "status"),
            show="headings",
            height=10,
        )
        for key, text, width, anchor in (
            ("seq", "顺序", 50, "center"),
            ("name", "系统名", 210, "w"),
            ("deadline", "截止年份", 80, "center"),
            ("plan", "计划迁移年", 90, "center"),
            ("risk", "风险分值", 80, "center"),
            ("status", "状态", 70, "center"),
        ):
            self.plan_tree.heading(key, text=text)
            self.plan_tree.column(key, width=width, anchor=anchor)
        self.plan_tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(
            plan_frame, orient="vertical", command=self.plan_tree.yview
        )
        scroll.grid(row=0, column=1, sticky="ns")
        self.plan_tree.configure(yscrollcommand=scroll.set)

    def extra_buttons(self, parent: ttk.Frame) -> None:
        ttk.Button(
            parent, text="删除选中", width=12, command=self._on_delete_selected
        ).pack(fill="x", pady=3)

    # ---- 表格操作 ----
    def _on_add_row(self) -> None:
        try:
            system = self._read_entry_system()
        except ValueError as exc:
            self.show_error("输入有误", str(exc))
            return
        self._insert_system(system)
        for entry in (self.name_entry, self.year_entry, self.risk_entry):
            entry.delete(0, "end")

    def _read_entry_system(self) -> MigrationSystem:
        name = self.name_entry.get().strip()
        if not name:
            raise ValueError("系统名不能为空。")
        raw_year = self.year_entry.get().strip()
        if not raw_year:
            raise ValueError("截止年份不能为空。")
        try:
            year = int(raw_year)
        except ValueError as exc:
            raise ValueError(f"截止年份必须是整数：{raw_year!r}") from exc
        raw_risk = self.risk_entry.get().strip()
        if not raw_risk:
            raise ValueError("风险分值不能为空。")
        try:
            risk = float(raw_risk)
        except ValueError as exc:
            raise ValueError(f"风险分值必须是数字：{raw_risk!r}") from exc
        if risk <= 0:
            raise ValueError("风险分值必须为正数。")
        return MigrationSystem(name, year, risk)

    def _insert_system(self, system: MigrationSystem) -> None:
        self.systems_tree.insert(
            "", "end", values=(system.name, system.deadline_year, f"{system.risk_score:g}")
        )

    def _on_delete_selected(self) -> None:
        for iid in self.systems_tree.selection():
            self.systems_tree.delete(iid)

    # ---- 运行 ----
    def run(self) -> None:
        systems: List[MigrationSystem] = []
        for iid in self.systems_tree.get_children():
            values = self.systems_tree.item(iid, "values")
            if not values:
                continue
            name = str(values[0]).strip()
            try:
                year = int(values[1])
                risk = float(values[2])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"表格行数据非法：{values!r}") from exc
            systems.append(MigrationSystem(name, year, risk))
        if not systems:
            raise ValueError("系统清单为空，请先添加系统或点“载入示例”。")
        plan = plan_migration(systems)
        self._last_plan = plan
        self._render(plan)

    def _render(self, plan: MigrationPlan) -> None:
        self.total_label.configure(text=f"{plan.total_risk:.0f}")
        self.count_label.configure(
            text=f"已排期 {len(plan.scheduled)} 个 / 推迟 {len(plan.dropped)} 个"
        )
        self.plan_tree.delete(*self.plan_tree.get_children())
        for index, entry in enumerate(plan.scheduled, start=1):
            self.plan_tree.insert(
                "",
                "end",
                values=(
                    index,
                    entry.name,
                    entry.deadline_year,
                    entry.planned_year,
                    f"{entry.risk_score:g}",
                    "已排期",
                ),
            )
        for entry in plan.dropped:
            self.plan_tree.insert(
                "",
                "end",
                values=(
                    "—",
                    entry.name,
                    entry.deadline_year,
                    "—",
                    f"{entry.risk_score:g}",
                    "推迟",
                ),
            )

        self.clear_log()
        self.append_log("[示例数据] 本页系统均为示例，非真实资产清单。")
        self.append_log(
            f"[年份→时限] 基准年 {plan.base_year}，时限 = 截止年份 − {plan.base_year}，"
            f"规划年 = 基准年 + 槽号。"
        )
        for entry in plan.scheduled:
            self.append_log(
                f"  槽 {entry.slot} → {entry.planned_year} 年迁移："
                f"{entry.name}（截止 {entry.deadline_year}，风险 {entry.risk_score:g}）"
            )
        for entry in plan.dropped:
            self.append_log(
                f"  推迟：{entry.name}（截止 {entry.deadline_year}，"
                f"风险 {entry.risk_score:g}），当前窗口内无空闲槽。"
            )
        self.append_log(
            f"[总风险] 已排期系统风险分值合计 = {plan.total_risk:.0f}。"
        )

    # ---- 清空 / 示例 ----
    def clear(self) -> None:
        self.systems_tree.delete(*self.systems_tree.get_children())
        self.plan_tree.delete(*self.plan_tree.get_children())
        self.total_label.configure(text="（尚未运行）")
        self.count_label.configure(text="已排期 / 推迟：（尚未运行）")
        self._last_plan = None

    def load_example(self) -> None:
        """载入内置 6 条示例系统（示例数据）。"""
        self.systems_tree.delete(*self.systems_tree.get_children())
        for system in example_systems():
            self._insert_system(system)


class JobTab(ttk.Frame):
    """作业排序页签：基础算法 + 后量子密码迁移规划场景。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=6)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        notebook = ttk.Notebook(self)
        notebook.grid(row=0, column=0, sticky="nsew")

        self.demo_panel = _JobDemoPanel(notebook)
        self.pqc_panel = PqcMigrationPanel(notebook)
        notebook.add(self.demo_panel, text="基础算法")
        notebook.add(self.pqc_panel, text="应用场景：后量子密码迁移规划")
