"""算法演示系统入口。

运行方式：
    python main.py

仅依赖 Python 标准库，界面使用 tkinter + ttk。
"""

from __future__ import annotations

import sys

from gui.app import AlgoDemoApp


def main() -> None:
    """创建并启动主窗口。"""
    try:
        app = AlgoDemoApp()
    except Exception as exc:  # noqa: BLE001 - 启动期兜底
        print(f"启动失败：{type(exc).__name__}: {exc}", file=sys.stderr)
        print("请确认 Python 已安装 tkinter（Linux 可安装 python3-tk）。", file=sys.stderr)
        raise
    app.mainloop()


if __name__ == "__main__":
    main()
