# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包规格。

同一份 spec 支持两种构建方式，由环境变量 ALGO_ONEFILE 控制：
    ALGO_ONEFILE=0（默认）  onedir  ：dist/算法演示系统/算法演示系统.exe
    ALGO_ONEFILE=1          onefile ：dist/算法演示系统.exe

关键点：
1. 入口为项目根目录的 main.py，应用名“算法演示系统”，windowed 无控制台。
2. 把 tests/ 通过 datas 打入包内，供界面“单元测试”页签在冻结环境下运行。
3. 使用 SPECPATH 计算项目根目录，保证在任意工作目录执行都能找到源码。
"""

import os
from pathlib import Path

# SPECPATH 由 PyInstaller 注入，值为本 spec 所在目录（build/）
PROJECT_ROOT = Path(SPECPATH).parent  # type: ignore[name-defined]

ONEFILE = os.environ.get("ALGO_ONEFILE", "0") == "1"
APP_NAME = "算法演示系统"

# 需要打入包内的数据：整个 tests 目录（测试用例），
# 以及 docs/screenshots（便于演示时查看截图，可选）。
datas = [
    (str(PROJECT_ROOT / "tests"), "tests"),
    (str(PROJECT_ROOT / "docs" / "screenshots"), os.path.join("docs", "screenshots")),
]

a = Analysis(
    [str(PROJECT_ROOT / "main.py")],
    pathex=[str(PROJECT_ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "numpy", "pandas", "PIL"],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

if ONEFILE:
    # onefile：所有内容打包进单个 exe
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name=APP_NAME,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
    )
else:
    # onedir：exe 与依赖文件放在同一目录
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name=APP_NAME,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        upx_exclude=[],
        name=APP_NAME,
    )
