"""最优二叉搜索树页签。

页内包含两个子选项卡：

- “基础算法”：左侧输入 n、关键字概率 p、虚结点概率 q；右侧展示指导书
  口径主结果、CLRS 口径、e/w/root 三张表、最优树与结构描述。
- “应用场景：弃用状态查询树”：按算法出现频率（示例数据）构建 OBST，
  与字母序普通 BST 对比平均比较次数与深度。
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional, Tuple

from algorithms.obst import OBSTNode, OBSTResult, optimal_bst

from .common import BaseTab, parse_float_list
from .scenarios.pqc_obst import (
    MAX_KEYS,
    MIN_KEYS,
    AlgorithmFrequency,
    ObstScenarioResult,
    build_obst_scenario,
    example_frequencies,
)

EXAMPLE_N = "6"
EXAMPLE_P = "0.04 0.09 0.08 0.02 0.12 0.14"
EXAMPLE_Q = "0.06 0.08 0.10 0.07 0.05 0.05 0.10"

# 树绘制颜色
KEY_FILL = "#e3f2fd"
KEY_OUTLINE = "#1565c0"
DUMMY_FILL = "#fff3e0"
DUMMY_OUTLINE = "#ef6c00"
EDGE_COLOR = "#78909c"


class _OBSTDemoPanel(BaseTab):
    """最优二叉搜索树基础算法演示面板。"""

    title = "基础算法"

    def __init__(self, master: tk.Misc) -> None:
        self.n_entry: ttk.Entry
        self.p_text: tk.Text
        self.q_text: tk.Text
        self.main_label: ttk.Label
        self.second_label: ttk.Label
        self.diff_label: ttk.Label
        self.e_tree: ttk.Treeview
        self.w_tree: ttk.Treeview
        self.root_tree: ttk.Treeview
        self.canvas: tk.Canvas
        self.relations_text: tk.Text
        self._last_result: Optional[OBSTResult] = None
        self._redraw_job: Optional[str] = None
        super().__init__(master)

    # ---- 输入区 ----
    def build_inputs(self, parent: ttk.Frame) -> None:
        """构建左侧输入区。"""
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(6, weight=1)

        ttk.Label(parent, text="关键字个数 n：").grid(row=0, column=0, sticky="w")
        self.n_entry = ttk.Entry(parent, width=10)
        self.n_entry.insert(0, "6")
        self.n_entry.grid(row=1, column=0, sticky="w", pady=(0, 8))

        ttk.Label(parent, text="关键字概率 p[1..n]（空格/逗号分隔）：").grid(
            row=2, column=0, sticky="w"
        )
        p_frame = ttk.Frame(parent)
        p_frame.grid(row=3, column=0, sticky="nsew", pady=(2, 8))
        p_frame.columnconfigure(0, weight=1)
        p_frame.rowconfigure(0, weight=1)
        self.p_text = self.make_text(p_frame, height=4)
        self.attach_scroll(p_frame, self.p_text)

        ttk.Label(parent, text="虚结点概率 q[0..n]（n+1 个）：").grid(
            row=4, column=0, sticky="w"
        )
        q_frame = ttk.Frame(parent)
        q_frame.grid(row=5, column=0, sticky="nsew", pady=(2, 8))
        q_frame.columnconfigure(0, weight=1)
        q_frame.rowconfigure(0, weight=1)
        self.q_text = self.make_text(q_frame, height=4)
        self.attach_scroll(q_frame, self.q_text)

        tip = ttk.Label(
            parent,
            text=(
                "说明：p 与 q 之和须为 1（容差 1e-6）；\n"
                "主结果按指导书口径（关键字深度+1、虚结点计深度）。"
            ),
            wraplength=220,
            foreground="#555555",
        )
        tip.grid(row=6, column=0, sticky="nw")

    # ---- 结果区 ----
    def build_result(self, parent: ttk.Frame) -> None:
        """构建右侧结果区。"""
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(5, weight=1)

        # 主结果：指导书口径
        ttk.Label(parent, text="平均比较次数（指导书口径）", style="KeyValue.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.main_label = ttk.Label(
            parent, text="（尚未运行）", style="Result.TLabel", foreground="#b71c1c"
        )
        self.main_label.grid(row=1, column=0, sticky="w", pady=(0, 4))

        # 次要结果：CLRS 口径
        self.second_label = ttk.Label(parent, text="CLRS 口径期望成本：（尚未运行）")
        self.second_label.grid(row=2, column=0, sticky="w")

        # 差异说明
        self.diff_label = ttk.Label(
            parent,
            text="说明：指导书口径 = CLRS 口径 − Σq（虚结点少计 1 次深度）。",
            foreground="#555555",
            wraplength=560,
        )
        self.diff_label.grid(row=3, column=0, sticky="w", pady=(2, 6))

        # 子选项卡：三张表 + 树 + 结构描述
        sub = ttk.Notebook(parent)
        sub.grid(row=4, column=0, sticky="nsew")
        parent.rowconfigure(4, weight=1)

        self.e_tree = self._make_table(sub, "最优期望成本表 e")
        self.w_tree = self._make_table(sub, "概率和表 w")
        self.root_tree = self._make_table(sub, "根下标表 root")
        sub.add(self.e_tree.master, text="e 表")
        sub.add(self.w_tree.master, text="w 表")
        sub.add(self.root_tree.master, text="root 表")

        canvas_frame = ttk.Frame(sub, padding=4)
        canvas_frame.columnconfigure(0, weight=1)
        canvas_frame.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(
            canvas_frame, background="#fafafa", highlightthickness=1,
            highlightbackground="#cfd8dc",
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        sub.add(canvas_frame, text="最优树")

        rel_frame = ttk.Frame(sub, padding=4)
        rel_frame.columnconfigure(0, weight=1)
        rel_frame.rowconfigure(0, weight=1)
        self.relations_text = self.make_text(rel_frame, height=8)
        self.attach_scroll(rel_frame, self.relations_text)
        sub.add(rel_frame, text="结构描述")

        # 图例
        legend = ttk.Frame(parent)
        legend.grid(row=5, column=0, sticky="w", pady=(6, 0))
        ttk.Label(legend, text="图例：").pack(side="left")
        box = tk.Canvas(legend, width=18, height=18, highlightthickness=0)
        box.create_oval(2, 2, 16, 16, fill=KEY_FILL, outline=KEY_OUTLINE)
        box.pack(side="left", padx=(2, 2))
        ttk.Label(legend, text="关键字 k").pack(side="left", padx=(0, 12))
        box2 = tk.Canvas(legend, width=18, height=18, highlightthickness=0)
        box2.create_rectangle(2, 2, 16, 16, fill=DUMMY_FILL, outline=DUMMY_OUTLINE)
        box2.pack(side="left", padx=(2, 2))
        ttk.Label(legend, text="虚结点 d").pack(side="left")

    def _make_table(self, notebook: ttk.Notebook, title: str) -> ttk.Treeview:
        """创建一张 (i, j, 值) 两维表。"""
        frame = ttk.Frame(notebook, padding=4)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        tree = ttk.Treeview(frame, columns=("i", "j", "value"), show="headings", height=10)
        tree.heading("i", text="i")
        tree.heading("j", text="j")
        tree.heading("value", text=title)
        tree.column("i", width=60, anchor="center")
        tree.column("j", width=60, anchor="center")
        tree.column("value", width=200, anchor="center")
        tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=scroll.set)
        return tree

    # ---- 运行 ----
    def run(self) -> None:
        """解析输入并执行 OBST 动态规划。"""
        raw_n = self.n_entry.get().strip()
        if not raw_n:
            raise ValueError("关键字个数 n 不能为空。")
        try:
            n = int(raw_n)
        except ValueError as exc:
            raise ValueError(f"关键字个数 n 必须是整数：{raw_n!r}") from exc
        if n <= 0:
            raise ValueError("关键字个数 n 必须大于 0。")
        if n > 30:
            raise ValueError("为保证演示效果，关键字个数 n 建议不超过 30。")

        p = parse_float_list(self.p_text.get("1.0", "end"), "关键字概率 p")
        q = parse_float_list(self.q_text.get("1.0", "end"), "虚结点概率 q")
        if len(p) != n:
            raise ValueError(f"关键字概率个数应为 {n}，实际为 {len(p)}。")
        if len(q) != n + 1:
            raise ValueError(f"虚结点概率个数应为 {n + 1}，实际为 {len(q)}。")

        result = optimal_bst(p, q)
        self._last_result = result
        self._render(result)

    def _render(self, result: OBSTResult) -> None:
        """渲染 OBST 结果。"""
        self.main_label.configure(text=f"{result.textbook_cost:.4f} 次比较（指导书口径）")
        self.second_label.configure(
            text=f"CLRS 口径期望成本：{result.cost:.4f}"
        )
        sum_q = sum(
            float(x) for x in self.q_text.get("1.0", "end").replace(",", " ").split()
        )
        self.diff_label.configure(
            text=(
                f"说明：指导书口径 = CLRS 口径 − Σq，本题 Σq = {sum_q:.4f}，"
                f"故 {result.cost:.4f} − {sum_q:.4f} = {result.textbook_cost:.4f}。"
            )
        )

        # 填表
        self._fill_table(self.e_tree, result.e, result.n, fmt="{:.4f}")
        self._fill_table(self.w_tree, result.w, result.n, fmt="{:.4f}")
        self._fill_table(self.root_tree, result.root, result.n, fmt="{}")

        # 结构描述
        relation_text = "\n".join(result.relations)
        self.set_text(self.relations_text, relation_text)

        # 画树
        self._draw_tree()

        # 日志
        self.clear_log()
        self.append_log(f"[输入] n = {result.n}")
        self.append_log("[结果] 指导书口径平均比较次数 = %.4f" % result.textbook_cost)
        self.append_log("[结果] CLRS 口径期望成本 = %.4f" % result.cost)
        self.append_log("  （两者相差 Σq，原因见结果区说明）")
        self.append_log("[结构]")
        for line in result.relations:
            self.append_log("  " + line)

    def _fill_table(
        self, tree: ttk.Treeview, table: List[List[float]], n: int, fmt: str
    ) -> None:
        """把二维表 i<=j 的有效区间填入 Treeview。"""
        tree.delete(*tree.get_children())
        for i in range(1, n + 1):
            for j in range(i, n + 1):
                value = table[i][j]
                display = fmt.format(value)
                tree.insert("", "end", values=(i, j, display))

    # ---- 画树 ----
    def _on_canvas_resize(self, _event: tk.Event) -> None:
        """画布尺寸变化时防抖重绘。"""
        if self._redraw_job is not None:
            try:
                self.after_cancel(self._redraw_job)
            except Exception:  # noqa: BLE001
                pass
        self._redraw_job = self.after(80, self._draw_tree)

    def _draw_tree(self) -> None:
        """在 Canvas 上绘制最优二叉树。"""
        self._redraw_job = None
        self.canvas.delete("all")
        result = self._last_result
        if result is None:
            return

        width = max(self.canvas.winfo_width(), 200)
        height = max(self.canvas.winfo_height(), 200)

        # 中序遍历为每个结点分配横坐标，用对象 id 作为唯一键，避免下标冲突
        pos_by_obj: Dict[int, Tuple[float, int, bool]] = {}
        order_counter = [0]

        def assign(node: Optional[OBSTNode], depth: int) -> None:
            """中序遍历：实结点按顺序占位，虚结点作为叶子占一个位置。"""
            if node is None:
                return
            if node.kind == "key":
                assign(node.left, depth + 1)
                pos_by_obj[id(node)] = (float(order_counter[0]), depth, True)
                order_counter[0] += 1
                assign(node.right, depth + 1)
            else:
                pos_by_obj[id(node)] = (float(order_counter[0]), depth, False)
                order_counter[0] += 1

        assign(result.tree, 0)

        max_x = max((p[0] for p in pos_by_obj.values()), default=1.0)
        max_depth = max((p[1] for p in pos_by_obj.values()), default=1)

        margin_x = 40
        margin_top = 30
        margin_bottom = 30
        usable_w = max(width - 2 * margin_x, 40)
        usable_h = max(height - margin_top - margin_bottom, 40)
        step_x = usable_w / max(max_x, 1)
        step_y = usable_h / max(max_depth, 1) if max_depth > 0 else usable_h

        def coord(node: OBSTNode) -> Tuple[float, float]:
            x_index, depth, _ = pos_by_obj[id(node)]
            return margin_x + x_index * step_x, margin_top + depth * step_y

        # 画边
        def draw_edges(node: Optional[OBSTNode]) -> None:
            if node is None:
                return
            x1, y1 = coord(node)
            for child in (node.left, node.right):
                if child is not None:
                    x2, y2 = coord(child)
                    self.canvas.create_line(x1, y1, x2, y2, fill=EDGE_COLOR, width=1)
                    draw_edges(child)

        draw_edges(result.tree)

        # 画结点
        radius_x = min(22, max(12, step_x * 0.35))
        radius_y = 14

        def draw_nodes(node: Optional[OBSTNode]) -> None:
            if node is None:
                return
            x, y = coord(node)
            if node.kind == "key":
                self.canvas.create_oval(
                    x - radius_x, y - radius_y, x + radius_x, y + radius_y,
                    fill=KEY_FILL, outline=KEY_OUTLINE, width=2,
                )
                self.canvas.create_text(x, y, text=f"k{node.index}", font=("TkDefaultFont", 9, "bold"))
            else:
                half = radius_y
                self.canvas.create_rectangle(
                    x - half, y - half, x + half, y + half,
                    fill=DUMMY_FILL, outline=DUMMY_OUTLINE, width=2,
                )
                self.canvas.create_text(x, y, text=f"d{node.index}", font=("TkDefaultFont", 8))
            draw_nodes(node.left)
            draw_nodes(node.right)

        draw_nodes(result.tree)

    # ---- 清空 / 示例 ----
    def clear(self) -> None:
        """复位输入与结果。"""
        self.set_text(self.p_text, "")
        self.set_text(self.q_text, "")
        self.n_entry.delete(0, "end")
        self.main_label.configure(text="（尚未运行）")
        self.second_label.configure(text="CLRS 口径期望成本：（尚未运行）")
        self.diff_label.configure(
            text="说明：指导书口径 = CLRS 口径 − Σq（虚结点少计 1 次深度）。"
        )
        for tree in (self.e_tree, self.w_tree, self.root_tree):
            tree.delete(*tree.get_children())
        self.canvas.delete("all")
        self.set_text(self.relations_text, "")
        self._last_result = None

    def load_example(self) -> None:
        """载入指导书示例。"""
        self.n_entry.delete(0, "end")
        self.n_entry.insert(0, EXAMPLE_N)
        self.set_text(self.p_text, EXAMPLE_P)
        self.set_text(self.q_text, EXAMPLE_Q)


class PqcObstPanel(BaseTab):
    """弃用状态查询树场景面板（示例数据）。

    输入 6~10 个算法名与示例频率，归一化后构建 OBST，
    与字母序普通 BST 对比平均比较次数与深度。
    """

    title = "弃用状态查询树"

    def __init__(self, master: tk.Misc) -> None:
        self.items_tree: ttk.Treeview
        self.name_entry: ttk.Entry
        self.freq_entry: ttk.Entry
        self.obst_label: ttk.Label
        self.balanced_label: ttk.Label
        self.alpha_label: ttk.Label
        self.improve_label: ttk.Label
        self.height_label: ttk.Label
        self.depth_tree: ttk.Treeview
        self._last_result: Optional[ObstScenarioResult] = None
        super().__init__(master)

    # ---- 输入区 ----
    def build_inputs(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(2, weight=1)

        ttk.Label(
            parent,
            text="示例数据：频率仅用于演示，不代表真实流量",
            foreground="#b71c1c",
        ).grid(row=0, column=0, sticky="w")

        ttk.Label(parent, text="算法名与示例出现频率（按字典序自动排序）：").grid(
            row=1, column=0, sticky="w", pady=(4, 2)
        )

        table_frame = ttk.Frame(parent)
        table_frame.grid(row=2, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)
        self.items_tree = ttk.Treeview(
            table_frame,
            columns=("name", "freq"),
            show="headings",
            height=10,
        )
        self.items_tree.heading("name", text="算法名")
        self.items_tree.heading("freq", text="示例频率")
        self.items_tree.column("name", width=200, anchor="w")
        self.items_tree.column("freq", width=100, anchor="center")
        self.items_tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.items_tree.yview
        )
        scroll.grid(row=0, column=1, sticky="ns")
        self.items_tree.configure(yscrollcommand=scroll.set)

        add_frame = ttk.LabelFrame(parent, text="新增一行", padding=6)
        add_frame.grid(row=3, column=0, sticky="ew", pady=(6, 2))
        add_frame.columnconfigure(1, weight=1)
        ttk.Label(add_frame, text="算法名").grid(row=0, column=0, sticky="w")
        self.name_entry = ttk.Entry(add_frame)
        self.name_entry.grid(row=1, column=0, sticky="ew", padx=(0, 6))
        ttk.Label(add_frame, text="示例频率").grid(row=0, column=1, sticky="w")
        self.freq_entry = ttk.Entry(add_frame, width=10)
        self.freq_entry.grid(row=1, column=1, sticky="ew", padx=(0, 6))
        ttk.Button(add_frame, text="添加", command=self._on_add_row).grid(
            row=1, column=2, sticky="e"
        )

        ttk.Label(
            parent,
            text=(
                f"数量需 {MIN_KEYS}~{MAX_KEYS} 条；频率为任意正数，\n"
                "内部归一化为概率；勾选表格行后可点“删除选中”。"
            ),
            foreground="#555555",
            wraplength=260,
        ).grid(row=4, column=0, sticky="w", pady=(4, 0))

    # ---- 结果区 ----
    def build_result(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(6, weight=1)

        ttk.Label(parent, text="三种树的平均比较次数", style="KeyValue.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.obst_label = ttk.Label(
            parent, text="（尚未运行）", style="Result.TLabel", foreground="#1b5e20"
        )
        self.obst_label.grid(row=1, column=0, sticky="w", pady=(0, 2))

        self.balanced_label = ttk.Label(parent, text="平衡 BST：（尚未运行）")
        self.balanced_label.grid(row=2, column=0, sticky="w")
        self.alpha_label = ttk.Label(parent, text="字母序退化链：（尚未运行）")
        self.alpha_label.grid(row=3, column=0, sticky="w")
        self.improve_label = ttk.Label(parent, text="相对退化链改善：（尚未运行）")
        self.improve_label.grid(row=4, column=0, sticky="w")
        self.height_label = ttk.Label(parent, text="树高（OBST / 平衡 / 退化链）：（尚未运行）")
        self.height_label.grid(row=5, column=0, sticky="w", pady=(0, 6))

        depth_frame = ttk.LabelFrame(parent, text="逐算法深度对比（示例数据）", padding=4)
        depth_frame.grid(row=6, column=0, sticky="nsew")
        depth_frame.columnconfigure(0, weight=1)
        depth_frame.rowconfigure(0, weight=1)
        self.depth_tree = ttk.Treeview(
            depth_frame,
            columns=("name", "prob", "obst", "balanced", "alpha"),
            show="headings",
            height=10,
        )
        for key, text, width, anchor in (
            ("name", "算法名", 160, "w"),
            ("prob", "归一化概率", 95, "center"),
            ("obst", "OBST 深度", 85, "center"),
            ("balanced", "平衡深度", 85, "center"),
            ("alpha", "退化链深度", 95, "center"),
        ):
            self.depth_tree.heading(key, text=text)
            self.depth_tree.column(key, width=width, anchor=anchor)
        self.depth_tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(
            depth_frame, orient="vertical", command=self.depth_tree.yview
        )
        scroll.grid(row=0, column=1, sticky="ns")
        self.depth_tree.configure(yscrollcommand=scroll.set)

    def extra_buttons(self, parent: ttk.Frame) -> None:
        ttk.Button(
            parent, text="删除选中", width=12, command=self._on_delete_selected
        ).pack(fill="x", pady=3)

    # ---- 表格操作 ----
    def _on_add_row(self) -> None:
        try:
            item = self._read_entry_item()
        except ValueError as exc:
            self.show_error("输入有误", str(exc))
            return
        self._insert_item(item)
        for entry in (self.name_entry, self.freq_entry):
            entry.delete(0, "end")

    def _read_entry_item(self) -> AlgorithmFrequency:
        name = self.name_entry.get().strip()
        if not name:
            raise ValueError("算法名不能为空。")
        raw_freq = self.freq_entry.get().strip()
        if not raw_freq:
            raise ValueError("示例频率不能为空。")
        try:
            freq = float(raw_freq)
        except ValueError as exc:
            raise ValueError(f"示例频率必须是数字：{raw_freq!r}") from exc
        if freq <= 0:
            raise ValueError("示例频率必须为正数。")
        return AlgorithmFrequency(name, freq)

    def _insert_item(self, item: AlgorithmFrequency) -> None:
        self.items_tree.insert("", "end", values=(item.name, f"{item.frequency:g}"))

    def _on_delete_selected(self) -> None:
        for iid in self.items_tree.selection():
            self.items_tree.delete(iid)

    # ---- 运行 ----
    def run(self) -> None:
        items: List[AlgorithmFrequency] = []
        for iid in self.items_tree.get_children():
            values = self.items_tree.item(iid, "values")
            if not values:
                continue
            name = str(values[0]).strip()
            try:
                freq = float(values[1])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"表格行数据非法：{values!r}") from exc
            items.append(AlgorithmFrequency(name, freq))
        if not items:
            raise ValueError("算法清单为空，请先添加算法或点“载入示例”。")
        result = build_obst_scenario(items)
        self._last_result = result
        self._render(result)

    def _render(self, result: ObstScenarioResult) -> None:
        self.obst_label.configure(
            text=f"OBST：{result.obst_cost:.4f}（树高 {result.obst_height}）"
        )
        self.balanced_label.configure(
            text=(
                f"平衡 BST：{result.balanced_cost:.4f}"
                f"（树高 {result.balanced_height}）"
            )
        )
        self.alpha_label.configure(
            text=(
                f"字母序退化链：{result.alphabetic_cost:.4f}"
                f"（树高 {result.alphabetic_height}）"
            )
        )
        self.improve_label.configure(
            text=(
                f"相对退化链改善：{result.improvement:.4f}"
                f"（{result.improvement_ratio * 100:.2f}%）"
            )
        )
        self.height_label.configure(
            text=(
                f"树高（OBST / 平衡 / 退化链）：{result.obst_height} / "
                f"{result.balanced_height} / {result.alphabetic_height}"
            )
        )

        self.depth_tree.delete(*self.depth_tree.get_children())
        for entry in result.entries:
            self.depth_tree.insert(
                "",
                "end",
                values=(
                    entry.name,
                    f"{entry.probability:.4f}",
                    entry.obst_depth,
                    entry.balanced_depth,
                    entry.alphabetic_depth,
                ),
            )

        self.clear_log()
        self.append_log("[示例数据] 频率为本页示例，不代表真实流量统计。")
        self.append_log(
            f"[归一化] 共 {len(result.entries)} 个算法，概率和 = 1；"
            "虚结点概率全取 0。"
        )
        self.append_log(
            f"[OBST] 平均比较次数 = {result.obst_cost:.4f}，树高 = {result.obst_height}。"
        )
        self.append_log(
            f"[平衡 BST] 平均比较次数 = {result.balanced_cost:.4f}，"
            f"树高 = {result.balanced_height}。"
        )
        self.append_log(
            f"[字母序退化链] 平均比较次数 = {result.alphabetic_cost:.4f}，"
            f"树高 = {result.alphabetic_height}。"
        )
        self.append_log(
            f"[改善] 相对退化链减少 {result.improvement:.4f} 次比较"
            f"（{result.improvement_ratio * 100:.2f}%）。"
        )

    # ---- 清空 / 示例 ----
    def clear(self) -> None:
        self.items_tree.delete(*self.items_tree.get_children())
        self.depth_tree.delete(*self.depth_tree.get_children())
        self.obst_label.configure(text="（尚未运行）")
        self.balanced_label.configure(text="平衡 BST：（尚未运行）")
        self.alpha_label.configure(text="字母序退化链：（尚未运行）")
        self.improve_label.configure(text="相对退化链改善：（尚未运行）")
        self.height_label.configure(text="树高（OBST / 平衡 / 退化链）：（尚未运行）")
        self._last_result = None

    def load_example(self) -> None:
        """载入内置 8 条示例算法与示例频率（示例数据）。"""
        self.items_tree.delete(*self.items_tree.get_children())
        for item in example_frequencies():
            self._insert_item(item)


class OBSTTab(ttk.Frame):
    """最优二叉搜索树页签：基础算法 + 弃用状态查询树场景。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=6)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        notebook = ttk.Notebook(self)
        notebook.grid(row=0, column=0, sticky="nsew")

        self.demo_panel = _OBSTDemoPanel(notebook)
        self.obst_scenario_panel = PqcObstPanel(notebook)
        notebook.add(self.demo_panel, text="基础算法")
        notebook.add(self.obst_scenario_panel, text="应用场景：弃用状态查询树")
