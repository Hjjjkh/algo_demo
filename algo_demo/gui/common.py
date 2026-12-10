"""界面层公共组件与工具。

包含：
- 字体与主题初始化（Windows 优先微软雅黑，其他平台自动回退）；
- 通用页签基类 BaseTab，统一 “左侧输入 / 中部按钮 / 右侧结果 / 下方日志” 布局；
- 输入解析与异常提示等工具函数。

本模块只依赖标准库 tkinter/ttk，不包含任何算法实现。
"""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk
from typing import Callable, List, Sequence, Tuple

# 中文优先字体候选（按平台选择）
_WINDOWS_FONTS = ["Microsoft YaHei", "微软雅黑", "SimHei", "SimSun"]
_LINUX_FONTS = [
    "Noto Sans CJK SC",
    "WenQuanYi Zen Hei",
    "WenQuanYi Micro Hei",
    "Source Han Sans SC",
    "AR PL UMing CN",
    "DejaVu Sans",
]
_MAC_FONTS = ["PingFang SC", "Hiragino Sans GB", "STHeiti", "Arial Unicode MS"]


def pick_font_family(root: tk.Misc) -> str:
    """选择一个当前系统可用的中文字体。

    Args:
        root: Tk 根窗口或任意 Tk 组件，用于查询可用字体。

    Returns:
        可用的字体族名称；若都不可用则返回 Tk 默认字体族。

    Time: O(F)，F 为系统字体数量。
    """
    available = set(tkfont.families(root))
    if sys.platform.startswith("win"):
        candidates = _WINDOWS_FONTS
    elif sys.platform == "darwin":
        candidates = _MAC_FONTS
    else:
        candidates = _LINUX_FONTS
    for name in candidates:
        if name in available:
            return name
    return tkfont.nametofont("TkDefaultFont").actual("family")


def configure_theme(root: tk.Tk) -> Tuple[str, int]:
    """初始化全局字体与 ttk 样式。

    Args:
        root: Tk 根窗口。

    Returns:
        (字体族名称, 基础字号)。

    Time: O(F)。
    """
    family = pick_font_family(root)
    base_size = 10
    style = ttk.Style(root)
    # clam 主题在各平台表现较一致，便于课堂演示
    if "clam" in style.theme_names():
        style.theme_use("clam")

    style.configure(".", font=(family, base_size))
    style.configure("TButton", font=(family, base_size), padding=(8, 4))
    style.configure("TLabel", font=(family, base_size))
    style.configure("TNotebook.Tab", font=(family, base_size + 1), padding=(14, 6))
    style.configure("TLabelframe.Label", font=(family, base_size, "bold"))
    style.configure("Treeview", font=(family, base_size), rowheight=22)
    style.configure("Treeview.Heading", font=(family, base_size, "bold"))
    style.configure("Result.TLabel", font=(family, base_size + 1))
    style.configure("KeyValue.TLabel", font=(family, base_size, "bold"))

    # 命名文本区域字体
    root.option_add("*Font", (family, base_size))
    return family, base_size


def parse_int_list(text: str, field_name: str = "数据") -> List[int]:
    """把空格/逗号分隔的文本解析为整数列表。

    Args:
        text: 用户输入文本，允许空格、逗号、换行混合分隔。
        field_name: 字段名，用于错误提示。

    Returns:
        解析后的整数列表。

    Raises:
        ValueError: 文本为空或含非整数。

    Time: O(len(text))。
    """
    tokens = text.replace(",", " ").replace("，", " ").split()
    if not tokens:
        raise ValueError(f"{field_name}不能为空，请至少输入一个整数。")
    values: List[int] = []
    for index, token in enumerate(tokens):
        try:
            # 仅接受十进制整数写法
            values.append(int(token))
        except ValueError as exc:
            raise ValueError(
                f"{field_name}第 {index + 1} 项不是合法整数：{token!r}"
            ) from exc
    return values


def parse_float_list(text: str, field_name: str = "概率") -> List[float]:
    """把空格/逗号分隔的文本解析为浮点数列表。

    Args:
        text: 用户输入文本。
        field_name: 字段名，用于错误提示。

    Returns:
        解析后的浮点数列表。

    Raises:
        ValueError: 文本为空或含非数字。

    Time: O(len(text))。
    """
    tokens = text.replace(",", " ").replace("，", " ").split()
    if not tokens:
        raise ValueError(f"{field_name}不能为空，请至少输入一个数。")
    values: List[float] = []
    for index, token in enumerate(tokens):
        try:
            values.append(float(token))
        except ValueError as exc:
            raise ValueError(
                f"{field_name}第 {index + 1} 项不是合法数字：{token!r}"
            ) from exc
    return values


class BaseTab(ttk.Frame):
    """通用页签基类，统一四区布局。

    子类需实现：
        - build_inputs(parent)：构建左侧输入区；
        - build_result(parent)：构建右侧结果区；
        - run()：点击“运行”的业务逻辑；
        - clear()：点击“清空”的复位逻辑；
        - load_example()：点击“载入示例”的填充逻辑。

    子类可重写 extra_buttons(parent) 追加自定义按钮。
    """

    title: str = "页签"

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=10)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        top = ttk.Frame(self)
        top.grid(row=0, column=0, sticky="nsew")
        top.columnconfigure(0, weight=1)
        top.columnconfigure(2, weight=2)
        top.rowconfigure(0, weight=1)

        self.input_frame = ttk.LabelFrame(top, text="输入区", padding=8)
        self.input_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        middle = ttk.Frame(top)
        middle.grid(row=0, column=1, sticky="ns", padx=(0, 8))
        self.button_frame = ttk.Frame(middle)
        self.button_frame.pack(fill="x")
        self._build_standard_buttons()

        self.result_frame = ttk.LabelFrame(top, text="结果区", padding=8)
        self.result_frame.grid(row=0, column=2, sticky="nsew")

        # 下方过程日志
        log_frame = ttk.LabelFrame(self, text="过程日志", padding=6)
        log_frame.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.log_text = tk.Text(
            log_frame, height=10, wrap="word", state="disabled", undo=False
        )
        self.log_text.grid(row=0, column=0, sticky="nsew")
        log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        log_scroll.grid(row=0, column=1, sticky="ns")
        self.log_text.configure(yscrollcommand=log_scroll.set)

        self.build_inputs(self.input_frame)
        self.build_result(self.result_frame)
        self.extra_buttons(self.button_frame)

    # ---- 标准按钮 ----
    def _build_standard_buttons(self) -> None:
        """创建运行、清空、载入示例三个标准按钮。"""
        self.run_button = ttk.Button(
            self.button_frame, text="运行", width=12, command=self._on_run
        )
        self.run_button.pack(fill="x", pady=3)
        ttk.Button(
            self.button_frame, text="清空", width=12, command=self._on_clear
        ).pack(fill="x", pady=3)
        ttk.Button(
            self.button_frame, text="载入示例", width=12, command=self._on_load_example
        ).pack(fill="x", pady=3)

    def extra_buttons(self, parent: ttk.Frame) -> None:
        """子类追加按钮的钩子，默认无操作。"""

    # ---- 事件包装：统一异常处理 ----
    def _on_run(self) -> None:
        """运行按钮包装，捕获异常并弹窗。"""
        try:
            self.run()
        except ValueError as exc:
            self.show_error("输入有误", str(exc))
            self.append_log(f"[输入错误] {exc}")
        except Exception as exc:  # noqa: BLE001 - 界面层兜底
            self.show_error("运行异常", f"{type(exc).__name__}: {exc}")
            self.append_log(f"[运行异常] {type(exc).__name__}: {exc}")

    def _on_clear(self) -> None:
        """清空按钮包装。"""
        self.clear()
        self.clear_log()

    def _on_load_example(self) -> None:
        """载入示例按钮包装。"""
        try:
            self.load_example()
            self.append_log("[提示] 已载入示例数据。")
        except Exception as exc:  # noqa: BLE001
            self.show_error("载入示例失败", str(exc))

    # ---- 子类必须实现 ----
    def build_inputs(self, parent: ttk.Frame) -> None:
        raise NotImplementedError

    def build_result(self, parent: ttk.Frame) -> None:
        raise NotImplementedError

    def run(self) -> None:
        raise NotImplementedError

    def clear(self) -> None:
        raise NotImplementedError

    def load_example(self) -> None:
        raise NotImplementedError

    # ---- 工具方法 ----
    def append_log(self, text: str) -> None:
        """向过程日志追加一行。"""
        self.log_text.configure(state="normal")
        self.log_text.insert("end", text + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def clear_log(self) -> None:
        """清空过程日志。"""
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def show_error(self, title: str, message: str) -> None:
        """弹出错误提示框。"""
        messagebox.showerror(title, message, parent=self)

    def show_info(self, title: str, message: str) -> None:
        """弹出信息提示框。"""
        messagebox.showinfo(title, message, parent=self)

    @staticmethod
    def make_text(parent: tk.Misc, height: int = 6) -> tk.Text:
        """创建只读状态切换方便的 Text 组件（配合 set_text 使用）。"""
        text = tk.Text(parent, height=height, wrap="word", undo=False)
        return text

    @staticmethod
    def set_text(widget: tk.Text, content: str) -> None:
        """设置 Text 内容（自动处理只读状态）。"""
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", content)
        widget.configure(state="disabled")

    @staticmethod
    def attach_scroll(parent: ttk.Frame, widget: tk.Text, row: int = 0, col: int = 0) -> None:
        """为 Text 组件挂载竖直滚动条。"""
        widget.grid(row=row, column=col, sticky="nsew")
        scroll = ttk.Scrollbar(parent, orient="vertical", command=widget.yview)
        scroll.grid(row=row, column=col + 1, sticky="ns")
        widget.configure(yscrollcommand=scroll.set)


def make_button_row(
    parent: ttk.Frame, buttons: Sequence[Tuple[str, Callable[[], None]]]
) -> List[ttk.Button]:
    """在 parent 中横向创建一组按钮。

    Args:
        parent: 容器。
        buttons: (文本, 回调) 列表。

    Returns:
        创建的按钮列表（便于子类保存引用）。

    Time: O(len(buttons))。
    """
    created: List[ttk.Button] = []
    for text, command in buttons:
        btn = ttk.Button(parent, text=text, command=command)
        created.append(btn)
    for idx, btn in enumerate(created):
        btn.grid(row=0, column=idx, padx=4, pady=2, sticky="ew")
    return created
