"""主窗口与选项卡容器。

主窗口使用 ttk.Notebook 组织四个页签：众数、最优二叉搜索树、
作业排序、单元测试。每个页签由独立模块实现，界面层通过事件
统一做异常兜底。
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .common import configure_theme
from .tab_job import JobTab
from .tab_mode import ModeTab
from .tab_obst import OBSTTab
from .tab_test import TestTab


class AlgoDemoApp(tk.Tk):
    """算法演示系统主窗口。"""

    def __init__(self) -> None:
        super().__init__()
        self.title("算法演示系统 —— 众数 / 最优二叉搜索树 / 作业排序")
        self.geometry("1200x760")
        self.minsize(960, 620)

        self.font_family, self.font_size = configure_theme(self)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_header()

        notebook = ttk.Notebook(self)
        notebook.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        self.mode_tab = ModeTab(notebook)
        self.obst_tab = OBSTTab(notebook)
        self.job_tab = JobTab(notebook)
        self.test_tab = TestTab(notebook)

        notebook.add(self.mode_tab, text="众数")
        notebook.add(self.obst_tab, text="最优二叉搜索树")
        notebook.add(self.job_tab, text="作业排序")
        notebook.add(self.test_tab, text="单元测试")

    def _build_header(self) -> None:
        """构建顶部标题栏。"""
        header = ttk.Frame(self, padding=(12, 8))
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)

        title = ttk.Label(
            header,
            text="软件基础实践 · 算法演示系统",
            font=(self.font_family, self.font_size + 5, "bold"),
        )
        title.grid(row=0, column=0, sticky="w")

        subtitle = ttk.Label(
            header,
            text="众数（分治） · 最优二叉搜索树（动态规划） · 作业排序（贪心 + 并查集）",
            foreground="#555555",
        )
        subtitle.grid(row=1, column=0, sticky="w")
