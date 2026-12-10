"""单元测试面板页签。

点击“运行全部测试”后，用 unittest 自动发现并运行 tests/ 下全部用例，
把 TextTestRunner 的输出重定向到界面文本框，并统计通过 / 失败 / 错误数量。

tests 目录通过当前文件 ``__file__`` 定位，保证从任意工作目录启动都能
正确找到测试用例，不依赖 PYTHONPATH。
"""

from __future__ import annotations

import io
import os
import sys
import tkinter as tk
import unittest
from tkinter import ttk

from .common import BaseTab

# 通过 __file__ 定位项目根目录与 tests 目录。
# 冻结环境（PyInstaller）下 __file__ 位于临时解包目录，改用 sys._MEIPASS；
# 非冻结时返回值与原先 PROJECT_DIR 完全一致，python main.py 行为不变。
_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))


def _project_dir() -> str:
    """返回项目根目录（兼容源码运行与 PyInstaller 冻结运行）。

    Returns:
        源码运行时为 gui 的上一级目录；冻结运行时为 sys._MEIPASS。

    Time: O(1)。
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS  # type: ignore[attr-defined]
    return os.path.dirname(_CURRENT_DIR)


PROJECT_DIR = _project_dir()
TESTS_DIR = os.path.join(PROJECT_DIR, "tests")
TEST_PATTERN = "test_*.py"


class TestTab(BaseTab):
    """单元测试演示页签。"""

    title = "单元测试"

    def __init__(self, master: tk.Misc) -> None:
        self.summary_label: ttk.Label
        self.detail_text: tk.Text
        super().__init__(master)

    # ---- 输入区（改为说明信息） ----
    def build_inputs(self, parent: ttk.Frame) -> None:
        """左侧展示测试说明。"""
        parent.columnconfigure(0, weight=1)
        ttk.Label(parent, text="测试目录：", style="KeyValue.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(parent, text=TESTS_DIR, wraplength=240).grid(
            row=1, column=0, sticky="w", pady=(0, 8)
        )
        ttk.Label(parent, text="匹配规则：").grid(row=2, column=0, sticky="w")
        ttk.Label(parent, text=TEST_PATTERN).grid(row=3, column=0, sticky="w", pady=(0, 8))
        ttk.Label(parent, text="说明：", style="KeyValue.TLabel").grid(
            row=4, column=0, sticky="w"
        )
        ttk.Label(
            parent,
            text=(
                "测试使用标准库 unittest 组织，包含正常用例、边界用例、\n"
                "异常用例与随机对拍。点击右侧“运行全部测试”即可查看结果。"
            ),
            wraplength=240,
            justify="left",
            foreground="#555555",
        ).grid(row=5, column=0, sticky="nw")

    # ---- 结果区 ----
    def build_result(self, parent: ttk.Frame) -> None:
        """右侧展示测试统计与详细输出。"""
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=1)

        self.summary_label = ttk.Label(
            parent, text="（尚未运行）", style="Result.TLabel", foreground="#b71c1c"
        )
        self.summary_label.grid(row=0, column=0, sticky="w", pady=(0, 6))

        detail_frame = ttk.LabelFrame(parent, text="测试输出", padding=4)
        detail_frame.grid(row=1, column=0, sticky="nsew")
        detail_frame.columnconfigure(0, weight=1)
        detail_frame.rowconfigure(0, weight=1)
        self.detail_text = self.make_text(detail_frame, height=14)
        self.attach_scroll(detail_frame, self.detail_text)

    # ---- 追加按钮 ----
    def extra_buttons(self, parent: ttk.Frame) -> None:
        """在居中按钮栏追加“运行全部测试”按钮。"""
        ttk.Separator(parent, orient="horizontal").pack(fill="x", pady=6)
        self.test_button = ttk.Button(
            parent, text="运行全部测试", width=12, command=self._on_run_tests
        )
        self.test_button.pack(fill="x", pady=3)

    def run(self) -> None:
        """标准“运行”按钮同样触发全部测试。"""
        self.run_all_tests()

    def _on_run_tests(self) -> None:
        """点击运行全部测试。"""
        try:
            self.run_all_tests()
        except Exception as exc:  # noqa: BLE001 - 界面层兜底
            self.show_error("测试运行失败", f"{type(exc).__name__}: {exc}")
            self.append_log(f"[测试异常] {type(exc).__name__}: {exc}")

    def run_all_tests(self) -> None:
        """发现并运行 tests/ 下全部用例，把结果输出到界面。

        Time: 与用例规模相关；本项目全部用例通常 < 1 秒。
        """
        if PROJECT_DIR not in sys.path:
            sys.path.insert(0, PROJECT_DIR)

        self.test_button.configure(state="disabled", text="运行中...")
        self.update_idletasks()
        try:
            loader = unittest.TestLoader()
            suite = loader.discover(
                start_dir=TESTS_DIR,
                pattern=TEST_PATTERN,
                top_level_dir=PROJECT_DIR,
            )
            stream = io.StringIO()
            runner = unittest.TextTestRunner(stream=stream, verbosity=2)
            result = runner.run(suite)
        finally:
            self.test_button.configure(state="normal", text="运行全部测试")

        output = stream.getvalue()
        self.set_text(self.detail_text, output)

        total = result.testsRun
        failures = len(result.failures)
        errors = len(result.errors)
        skipped = len(result.skipped)
        passed = total - failures - errors - skipped

        self.summary_label.configure(
            text=(
                f"共 {total} 项：通过 {passed}，失败 {failures}，"
                f"错误 {errors}，跳过 {skipped}"
            )
        )

        self.clear_log()
        self.append_log("[测试] 已运行全部单元测试。")
        self.append_log(
            f"[统计] 总数={total} 通过={passed} 失败={failures} "
            f"错误={errors} 跳过={skipped}"
        )
        if result.wasSuccessful():
            self.append_log("[结论] 全部测试通过。")
        else:
            self.append_log("[结论] 存在失败或错误，请查看右侧测试输出。")

    # ---- 清空 / 示例 ----
    def clear(self) -> None:
        """清空测试输出与统计。"""
        self.set_text(self.detail_text, "")
        self.summary_label.configure(text="（尚未运行）")

    def load_example(self) -> None:
        """测试面板无示例数据，直接给出说明。"""
        self.append_log("[提示] 测试面板无需载入示例，直接点击“运行全部测试”。")
