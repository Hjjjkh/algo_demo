# 算法演示系统 — 项目交接报告（AI 交接专用）

> 本文件面向"下一个接手本项目的 AI"，目标是让你在最短时间建立完整心智模型。
> 所有数字、路径、结论均来自实际代码与实测输出，未经推测。
> 最后更新：2026-12-10（本对话归档前的最终状态）

---

## 0. 一句话概览

`algo_demo` 是一个**纯 Python 标准库**（tkinter + unittest）实现的桌面算法演示应用，课程为"软件基础实践"。内含三个算法课题、四页签图形界面、44 项单元测试；附带 Windows exe 构建方案（仅构建脚本，不含 exe 产物）与一个已上线审核中的纯静态官网展示页。

---

## 1. 仓库与协作信息

| 项 | 值 |
|---|---|
| 本地仓库根 | `/workspace`（Git 根是 `/workspace`，**不是** `algo_demo`） |
| 项目目录 | `/workspace/algo_demo` |
| 远程仓库 | `https://github.com/Hjjjkh/algo_demo.git` |
| 远程默认分支 | `main` |
| 本地当前分支 | `master`（`git push origin master:main` 推送） |
| 最新提交 | `7613f5e`（本地 HEAD 与 `origin/main` 哈希完全一致） |
| 跟踪文件数 | 38（根 `.gitignore` + 37 个 `algo_demo/` 内文件） |
| 工作区状态 | 干净（无未提交/未跟踪） |

### 1.1 重要的 .gitignore 坑（务必注意）

根 `.gitignore` 有 `**/build/` 规则，会忽略整个 `build/` 目录。因此 `algo_demo/build/algo_demo.spec` 是靠 `git add -f` 强制纳入跟踪的。

- **风险**：若该 spec 被移动、删除后重新 `git add`，会被忽略规则吞掉；重命名或新加 build 产物同理。
- **当前状态**：spec 已被跟踪，clone 后仍在（`git ls-files algo_demo/build/algo_demo.spec` 可验证）。
- **未做的建议项**：可在 `algo_demo/.gitignore` 加 `!build/algo_demo.spec` 否定规则，或把 spec 移到不被忽略的目录（如 `algo_demo/packaging/`）并同步改 bat 引用。**此事尚未执行，待接手者决定。**

### 1.2 曾发生的一次性事件（不影响当前状态）

首次推送时，远程 `main` 只有探测凭据产生的两个空提交（`probe`、`cleanup`，最终树为空）。已用 `git push --force-with-lease` 对齐到本项目提交 `7613f5e`，覆盖了那两条探针历史，未触碰用户任何内容。远程地址现已还原为不含 token 的干净 URL。

---

## 2. 目录结构与规模

```
algo_demo/                      2785 行 Python（不含文档/资源）
├── main.py                     (28)   入口
├── algorithms/                 算法层（禁止 import tkinter）
│   ├── __init__.py             (5)   包说明
│   ├── mode.py                 (253) 众数：分治
│   ├── obst.py                 (362) 最优二叉搜索树：动态规划
│   └── job_schedule.py         (313) 带时限作业排序：贪心+并查集
├── gui/                        界面层（单向依赖 algorithms）
│   ├── app.py                  (67)  主窗口，ttk.Notebook 四页签
│   ├── common.py               (326) BaseTab 基类 + 通用控件/样式
│   ├── tab_mode.py             (196) 众数页签
│   ├── tab_obst.py             (378) 最优二叉树页签
│   ├── tab_job.py              (252) 作业排序页签
│   └── tab_test.py             (178) 单元测试页签（含冻结路径兼容）
├── tests/                      44 项 unittest
│   ├── test_mode.py            (131) 14 项
│   ├── test_obst.py            (131) 13 项
│   └── test_job_schedule.py    (160) 17 项
├── build/
│   └── algo_demo.spec          (95)  PyInstaller 规格（onedir/onefile 共用）
├── scripts/
│   ├── build_exe.bat           (111) Windows 一键构建（CRLF 换行）
│   └── make_submission.py           提交材料三层 rar 打包
├── docs/
│   ├── exe_build.md                  exe 构建与排错
│   ├── website_deploy.md             网站部署（GitHub/Cloudflare Pages）
│   ├── defense_materials.md          答辩材料
│   ├── submission_guide.md           提交说明
│   ├── progress_log.md / risk_log.md 过程与风险记录
│   └── screenshots/01~04.png         4 张实际运行截图（1280x820）
├── website/                    纯静态展示页（已发布审核中）
│   ├── index.html              (348 行，含内联 SVG 图标)
│   └── assets/{css,js,img}
└── README.md                   权威数据来源（数字以此为准）
```

---

## 3. 算法层 API（供 UI/测试调用，签名稳定，禁止随意改）

### 3.1 众数 `algorithms/mode.py`
- `find_modes(numbers: Sequence[int], max_log: int = 200) -> ModeResult`
- `brute_force_modes(numbers) -> Tuple[List[int], int]`（用于对拍）
- `ModeResult` 字段：`sorted_data`、`modes`、`max_count`、`steps`、`counter_result`、`counter_consistent`、`truncated_log`

### 3.2 最优二叉搜索树 `algorithms/obst.py`
- `optimal_bst(p: Sequence[float], q: Sequence[float]) -> OBSTResult`
- `brute_force_obst(p, q, max_n=8) -> float`（用于对拍）
- `OBSTResult` 字段：`n`、`cost`（CLRS 口径）、`e`、`w`、`root`、`tree`、`relations`、`key_depths`、`dummy_depths`、`textbook_cost`（指导书口径）
- **恒等式**：`textbook_cost = cost - Σq`

### 3.3 带时限作业排序 `algorithms/job_schedule.py`
- `schedule_jobs(deadlines, profits) -> JobScheduleResult`
- `naive_schedule(...)`（O(n²) 朴素贪心，用于对拍）
- `compare_with_naive(...)`
- `JobScheduleResult` 字段：`total_profit`、`schedule`（(时间槽, 作业下标)）、`dropped`、`steps`、`job_sequence_zero_based`、`job_sequence_one_based`、`max_slot`、`snapshots_recorded`

---

## 4. 权威数据（来自 README，页面/报告引用必须与此一致）

### 4.1 三个算法的示例与结果
- **众数**：输入 `1 2 2 2 3 5` → 众数 `2`，重数 `3`
- **OBST（指导书示例）**：
  - 指导书口径平均比较次数 `textbook_cost = 2.52`（主结果）
  - CLRS 口径期望成本 `cost = 3.03`（次要结果）
  - 暴力枚举（CLRS 口径）= `3.03`（与 cost 完全一致）
  - 校验：`3.03 − 0.51 = 2.52`，其中 `Σq = 0.51`
- **OBST（CLRS 示例）**：`cost = 2.75`，`textbook_cost = 2.35`，`Σq = 0.40`，校验 `2.75 − 0.40 = 2.35`
- **作业排序**：输入 `deadlines = 2 1 2 1`，`profits = 100 10 15 27` → 最大总收益 `127`，按时间槽调度序列（0 起始）为 `(3,0)` / `(4,1)`，即 0 起始作业下标、1 起始作业编号

### 4.2 OBST 双口径说明（关键，容易搞错）
- 系统 DP 递推采用 **CLRS 口径**：`cost` 与暴力枚举完全一致
- `textbook_cost` 由同一棵最优树的深度换算得到：关键字深度 +1、虚结点只计深度
- 二者差 `Σq`。系统**没有**为凑 2.52 改公式，差异如实记录在 README 第 5 节

### 4.3 测试
- 合计 **44 项**：mode 14 + obst 13 + job_schedule 17
- 命令行：`cd algo_demo && python -m unittest discover -s tests` → `Ran 44 tests ... OK`
- 界面「单元测试」页一键运行显示：`共 44 项：通过 44，失败 0，错误 0，跳过 0`

---

## 5. 界面层要点

- `main.py` 仅启动 `AlgoDemoApp`（`tk.Tk` 子类）
- `gui/app.py`：`ttk.Notebook` 依次添加四页签：众数 / 最优二叉搜索树 / 作业排序 / 单元测试
- `gui/common.py`：`BaseTab(ttk.Frame)` 基类 + 统一样式、控件工厂
- 各 `tab_*.py` 只做展示与调用 algorithms 层，**不实现算法**

### 5.1 tab_test.py 冻结兼容（本项目唯一动过的关键逻辑）
- 新增 `_project_dir()`：`sys.frozen and sys._MEIPASS` 时返回解包目录，否则返回 `gui` 的上一级
- 不冻结时 `PROJECT_DIR` 与原值**逐字节一致**，`python main.py` 行为不变
- tests 通过 spec 的 `datas=[(tests, "tests")]` 打入包内，冻结时 `TESTS_DIR=<MEIPASS>/tests` 可定位
- 验证：源码运行 44 项通过；`xvfb-run` 启动 GUI 点「运行全部测试」显示 44 通过

---

## 6. exe 构建方案（交付物 A，仅文件、云环境未产出 exe）

### 6.1 文件
- `build/algo_demo.spec`：单 spec 双模式，`ALGO_ONEFILE` 环境变量切换
  - `ALGO_ONEFILE=0`（默认）→ onedir：`dist/算法演示系统/算法演示系统.exe`
  - `ALGO_ONEFILE=1` → onefile：`dist/算法演示系统.exe`
  - 入口 `main.py`，`name="算法演示系统"`，`console=False`，`datas` 打入 `tests/` 与 `docs/screenshots`
  - 用 `Path(SPECPATH).parent` 求项目根，任意工作目录均可构建
- `scripts/build_exe.bat`（**CRLF 换行**）：venv → pip 装 pyinstaller → 跑 44 项测试(失败中止) → 构建 → 复制 `release/` → `certutil` 生成 `SHA256.txt`
  - 含 `chcp 65001`；支持 `onedir`/`onefile` 参数
  - **已修复 onedir 的 SHA256 缺陷**：第 91 行用 `for /R "%PROJECT_ROOT%\release" %%F in (*.exe)` 递归扫描，能覆盖 onedir 子目录里的 exe（原先只扫顶层会得到空校验文件）

### 6.2 使用（仅 Windows 本机）
```
scripts\build_exe.bat onedir
scripts\build_exe.bat onefile
```
产物在 `release/`（onedir 为子目录 `算法演示系统/`，onefile 为单 exe），附 `SHA256.txt`。

### 6.3 文档
- `docs/exe_build.md`：前置条件、一键构建、手动构建、tkinter 打包检查、冻结路径说明、常见报错

---

## 7. 官网展示页（交付物 B，主交付物）

### 7.1 位置与构成
- `website/index.html`：6 区块——首屏 / 三算法卡片 / 界面截图 / 技术亮点 / 下载与运行 / 页脚；含截图放大弹层
- `website/assets/css/style.css`：浅色专业风格，CSS 变量统一配色
- `website/assets/js/main.js`：截图 lightbox（点击放大、Esc 关闭、遮罩点击关闭、焦点回退）
- `website/assets/img/01~04.png`：从 `docs/screenshots` 复制的 4 张实际截图

### 7.2 设计与质量结论（实测）
- 风格：深海军蓝主色 `--color-primary:#1e3a5f` + 青绿强调 `--color-accent:#0d9488` + 中性灰；保留浅色（**曾考虑暗色方案但用户明确要浅色**）
- 13 个内联 SVG 图标，全部 `aria-hidden="true"`，**无 emoji、无外链、无 @font-face**，离线可用
- 响应式：360/375/390/768/1024/1280/1440 全部**无横向溢出**；移动端统计条 2×2、卡片单列
- 无障碍：skip-link、统一 `:focus-visible` 焦点环、弹层 Esc + 焦点回退、`prefers-reduced-motion` 降级
- 对比度（WCAG，实测）：正文 text/bg 13.69、text/white 14.59、muted/white 5.47、accent-dark/white 5.21、`text-faint(#647586)`/white 4.74 均 ≥4.5 通过
- 结构校验：HTML 标签配平无错、CSS 括号 117/117 平衡、`node --check` 通过、6 个资源引用全部存在

### 7.3 占位符（**尚未替换，上线前必须处理**）
`website/index.html` 中：
- 第 51 行 `href="#"` `data-placeholder="exe"` → exe 下载地址
- 第 60 行 `href="#"` `data-placeholder="source"` → 源码包地址
- 第 324 行 `data-placeholder="sha256"` → 真实 SHA256 值
- 第 335 行 `data-placeholder="author"` → 作者名（当前页脚显示"（待填写）"）

> 合规注意：该页作为"作品展示页"发布合格；若日后把真实 exe/安装包放入站点目录供下载，会被 publish-website 合规预检判定为"软件下载分发站点"而拒发。

### 7.4 部署说明
- `docs/website_deploy.md`：本地预览、GitHub Pages（Actions + gh-pages）、Cloudflare Pages（Git 集成 + Wrangler）

---

## 8. 线上发布记录（showcase）

- 已通过 `publish-website` 技能以 `kind=static` 发布成功，**审核中（pending_review）**
- 预览地址：`https://942o1i2n.sc.monkeycode-ai.online/`
- slug：`942o1i2n`
- **ticket（更新凭证）**：`26f683cd7cc342761169ffe699d175cc`
- 应用名：算法演示系统；作者：anonymous；描述：基于 Python 与 tkinter 的桌面应用，集成三算法课题，附 44 项测试
- 更新线上版本方式：再次以 `ticket=26f683cd7cc342761169ffe699d175cc` 提交；审核状态可查询 `/v1/status`

> 注意：publish-website 有严格触发纪律——**只有用户最新消息明确要求发布**才可再次发布；中间改动应走 deploy-website 本地预览。

---

## 9. 运行与验证命令（随手可复现）

```bash
# 单元测试（权威）
cd /workspace/algo_demo && python -m unittest discover -s tests

# 全量语法编译
cd /workspace/algo_demo && python -m compileall -q algorithms gui main.py

# 无显示器启动 GUI 跑测试页（需 xvfb + python3-tk）
cd /workspace/algo_demo && PYTHONPATH=. xvfb-run -a python3 -c "
from gui.app import AlgoDemoApp
a=AlgoDemoApp(); a.update(); a.test_tab.run_all_tests(); a.update()
print(a.test_tab.summary_label.cget('text')); a.destroy()"

# 本地预览官网
cd /workspace/algo_demo/website && python -m http.server 8000

# 网站结构自检（标签配平/括号/JS）
#   HTML: html.parser 自写校验；CSS: 数 { }；JS: node --check assets/js/main.js
```

---

## 10. 环境事实（摆在前面的坑）

- **Linux 开发环境本身无 tkinter 原生**；已装 `python3-tk` + `xvfb` 可在无显示器下跑 GUI 验证
- **无 PIL**：图片尺寸/裁剪用 ImageMagick（`convert`/`identify`），不要 `from PIL import Image`
- **有 chromium**：可 `--headless --dump-dom`/`--screenshot` 做渲染、溢出、交互检测；无 puppeteer
- **有 rar / imagemagick**：`scripts/make_submission.py` 依赖 rar 做三层提交包
- **无 ssh 客户端/密钥**；git 凭据助手服务在本环境曾返回 500，推送需外部 token（用户曾提供 fine-grained PAT，用完即弃，未落盘）

---

## 11. 已知待办 / 未完成项（交接重点）

1. **占位符替换**：`website/index.html` 的 exe/source 链接、sha256、author 四处需填真值（见 §7.3）
2. **spec 忽略规则加固**：可选地在 `algo_demo/.gitignore` 加 `!build/algo_demo.spec`（见 §1.1），当前靠强制跟踪，功能正常但有误操作风险
3. **"关于报告"区块**：官网按约定**暂未**写该区块，等课设报告定稿后补（用户明确要求后续再补）
4. **exe 产物**：云环境不产出 Windows exe，需用户在 Windows 本机跑 `build_exe.bat` 生成 `release/` 与 `SHA256.txt`，再把真实 SHA256 填回网页
5. **线上审核**：showcase 应用处于 pending_review，需管理员审核后才正式上线

---

## 12. 团队协作纪律（本项目已确立，请延续）

- **不改算法层函数签名与算法逻辑**；不引入第三方运行时依赖（保持纯标准库）
- 改 `gui/tab_test.py` 若涉及路径，务必保证非冻结时 `PROJECT_DIR` 不变，且 44 项仍通过
- 页面/文档中**所有数字必须来自 README 或测试输出**，禁止编造下载量/评分等
- 官网文案全简体中文；无 CDN/外部字体；语义化 HTML + 无障碍 alt
- 提交前跑 44 项测试 + `compileall`；只提交应交付文件，避免 `__pycache__`/`dist`/`release` 混入
- 在 `.gitignore` 有 `**/build/` 的前提下，涉及 `build/` 的交付文件要确认已跟踪

---

## 13. 下一步最快上手路径（给接手 AI）

1. `cd /workspace && git status` 确认干净；`git log --oneline -3` 看提交；`git rev-parse HEAD origin/main` 确认一致
2. 读 `README.md`（数据权威）+ 本报告
3. 跑 `python -m unittest discover -s tests`（应 44 OK）
4. 需要改官网：改 `website/index.html` + `assets/`，本地 `python -m http.server` 预览，用 chromium headless 验溢出/交互
5. 需要重新发布：用户**明确**说"用 publish-website 发布最新版本"后，带 ticket `26f683cd7cc342761169ffe699d175cc` 提交
6. 需要出 exe：指导用户在 Windows 跑 `scripts\build_exe.bat onedir`，把 `release/SHA256.txt` 的哈希填回网页占位符
7. 改动提交：`git add` → 确认无缓存 → commit（参考现有 commit message 风格 `feat(algo_demo): ...`）→ 推送 `git push origin master:main`
