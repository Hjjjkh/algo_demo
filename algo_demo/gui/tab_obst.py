"""最优二叉搜索树页签。

左侧输入 n、关键字概率 p、虚结点概率 q；
右侧展示：
  - 主结果：平均比较次数（指导书口径，textbook_cost）
  - 次要结果：CLRS 口径期望成本（cost）
  - 一行说明：两者相差 Σq
  - e / w / root 三张表（ttk.Treeview）
  - 最优二叉树（Canvas，实结点画圆，虚结点画方块）
  - 结构文字描述
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional, Tuple

from algorithms.obst import OBSTNode, OBSTResult, optimal_bst

from .common import BaseTab, parse_float_list

EXAMPLE_N = "6"
EXAMPLE_P = "0.04 0.09 0.08 0.02 0.12 0.14"
EXAMPLE_Q = "0.06 0.08 0.10 0.07 0.05 0.05 0.10"

# 树绘制颜色
KEY_FILL = "#e3f2fd"
KEY_OUTLINE = "#1565c0"
DUMMY_FILL = "#fff3e0"
DUMMY_OUTLINE = "#ef6c00"
EDGE_COLOR = "#78909c"


class OBSTTab(BaseTab):
    """最优二叉搜索树演示页签。"""

    title = "最优二叉搜索树"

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
