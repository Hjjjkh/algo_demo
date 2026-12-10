# Windows exe 构建说明

> 本文档给出在本机 Windows 上把 `algo_demo` 打包为 exe 的完整步骤。
> 云端环境无法产出 Windows exe，exe 必须在你本机 Windows 上构建。
> PyInstaller 仅作为构建期工具，程序运行时仍只依赖 Python 标准库。

---

## 1. 前置条件

| 项目 | 要求 |
|---|---|
| 操作系统 | Windows 10 / 11（64 位） |
| Python | 3.10 及以上，安装时勾选 “Add Python to PATH” |
| 终端 | 系统自带 CMD（命令提示符） |
| 网络 | 首次安装 PyInstaller 需要联网 |

自检 Python：

```bat
python --version
```

应输出 `Python 3.10.x` 或更高版本。

---

## 2. 一键构建

在项目根目录（`algo_demo`）打开 CMD，执行：

```bat
rem 构建目录版（dist/算法演示系统/算法演示系统.exe）
scripts\build_exe.bat onedir

rem 构建单文件版（dist/算法演示系统.exe）
scripts\build_exe.bat onefile
```

脚本会依次完成六步：

1. 创建虚拟环境 `.venv-build`；
2. 安装/升级 PyInstaller；
3. 运行全部单元测试（失败则中止构建）；
4. 调用 `build/algo_demo.spec` 构建；
5. 把 `dist/` 产物复制到 `release/`；
6. 用 `certutil` 生成 `release/SHA256.txt`。

构建成功后产物位于 `release/`：

```
release/
├── 算法演示系统/            # onedir 模式
│   └── 算法演示系统.exe
└── SHA256.txt
```

onefile 模式则为 `release/算法演示系统.exe`。

---

## 3. 手动构建（不使用 bat 脚本）

若想逐步执行，可在项目根目录：

```bat
rem 创建并激活虚拟环境
python -m venv .venv-build
.venv-build\Scripts\activate

rem 安装 PyInstaller
pip install --upgrade pyinstaller

rem 运行测试，确认 44 项通过
python -m unittest discover -s tests -v

rem 构建目录版
set ALGO_ONEFILE=0
pyinstaller --clean --noconfirm build\algo_demo.spec

rem 构建单文件版
set ALGO_ONEFILE=1
pyinstaller --clean --noconfirm build\algo_demo.spec
```

产物在 `dist/` 目录下。

---

## 4. tkinter 打包检查

PyInstaller 自带 tkinter 钩子，通常会自动收集 Tcl/Tk 运行库。构建后请务必检查：

1. 双击 `算法演示系统.exe` 能正常弹出窗口；
2. 四个页签可见；
3. 切到“单元测试”页签，点击“运行全部测试”，应显示 `共 44 项：通过 44`。

若启动报 `ImportError: No module named tkinter` 或窗口空白：

- 确认所用 Python 自身带 tkinter（标准 Python 安装包默认包含）。
- 在 onedir 模式下检查 `release/算法演示系统/_internal/` 是否包含 `tcl`、`tk` 目录。
- 缺失时可改用 onedir 模式（依赖文件更完整），或在 spec 的 `datas` 中显式加入 Tcl/Tk 目录。

---

## 5. 冻结环境下 tests 目录定位（已处理）

原 `gui/tab_test.py` 用 `__file__` 定位 `tests/`。PyInstaller 运行后 `__file__` 位于临时解包目录，直接使用会找不到测试。

已做最小改动，仅修改 `gui/tab_test.py` 的路径计算，不涉及算法层与公开函数：

- 源码运行：`sys.frozen` 为假，返回原 `PROJECT_DIR`，`python main.py` 行为不变。
- 冻结运行：返回 `sys._MEIPASS`。
- `build/algo_demo.spec` 中通过 `datas` 把整个 `tests/` 打入包内。

因此 exe 内“单元测试”页签仍可运行完整用例。

---

## 6. 常见报错与排查

### 6.1 缺少 tkinter

现象：启动报 `No module named tkinter`，或窗口一片空白。

排查：

```bat
python -c "import tkinter; print(tkinter.TkVersion)"
```

若无输出或报错，说明当前 Python 未带 tkinter，请改用官方 python.org 安装包重装并勾选 tcl/tk 组件。

### 6.2 杀毒软件误报

现象：exe 被 Windows Defender 或其他杀软拦截、删除或提示风险。

原因：PyInstaller 生成的 bootloader 常被启发式规则误判。

处理建议：

1. 使用 onedir 模式，通常比 onefile 误报率低；
2. 将 `release/` 目录加入杀毒软件信任区；
3. 用 `certutil` 生成的 `SHA256.txt` 作为文件完整性说明；
4. 不关闭系统防护，仅对本程序目录加入白名单。

### 6.3 中文路径或中文用户名

现象：构建中途报路径不存在、编码错误，或运行时报找不到文件。

处理建议：

1. 把项目放到纯英文路径，例如 `D:\work\algo_demo`；
2. 避免路径中包含空格与特殊字符；
3. `build_exe.bat` 已设置 `chcp 65001` 使用 UTF-8，避免中文输出乱码；
4. 若虚拟环境创建在中文路径下失败，可临时设置：

```bat
set TEMP=D:\temp
set TMP=D:\temp
```

再重新执行脚本。

### 6.4 PyInstaller 找不到 spec 或 main.py

现象：报 `Spec file not found` 或入口缺失。

排查：确认在项目根目录执行脚本；`build_exe.bat` 会自动切换到项目根目录，手动构建时请先 `cd algo_demo`。

### 6.5 构建成功但测试页 0 项

现象：exe 内“单元测试”点击后显示 0 项。

排查：

1. 确认 `build/algo_demo.spec` 的 `datas` 包含 `tests`；
2. 确认已应用 `gui/tab_test.py` 的 `_project_dir()` 改动；
3. 重新 `--clean` 构建，避免旧缓存。

---

## 7. 校验产物完整性

构建完成后，`release/SHA256.txt` 记录了 exe 的 SHA256。可手动复核：

```bat
certutil -hashfile release\算法演示系统.exe SHA256
```

输出应与 `SHA256.txt` 中记录一致。exe 不通过展示页分发，仅作为课程答辩的本地备份；`SHA256.txt` 用于本机校验，无需填入网站。
