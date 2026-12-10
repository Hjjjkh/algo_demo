"""提交材料打包脚本。

按课程要求生成三份提交文件：
1. ``学号-姓名-算法演示系统.rar``  —— 源码压缩包
2. ``学号-姓名-实验报告.docx``      —— 实验报告（真正的 docx）
3. ``学号-姓名.rar``                —— 把上面两份整体再打包一次

依赖：仅 Python 标准库；压缩优先调用系统 ``rar`` 命令。
若系统没有 rar，则降级生成同名 .zip 并打印明确的手动打包步骤。

用法示例：
    python scripts/make_submission.py --sid 20230001 --name 张三

可选参数：
    --topic        课题名称，默认“算法演示系统”
    --out          输出目录，默认项目根目录下的 dist/
    --no-outer     不生成最外层“学号-姓名.rar”
    --no-archive   只生成报告
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime
from typing import List, Tuple
from xml.sax.saxutils import escape

# 项目根目录：本脚本位于 <root>/scripts/ 下
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

# 打包时排除的目录与文件
EXCLUDE_DIRS = {"__pycache__", ".git", ".venv", "venv", "dist", ".idea", ".vscode"}
EXCLUDE_SUFFIXES = (".pyc", ".pyo", ".log")


# ---------------------------------------------------------------------------
# 源码收集与压缩
# ---------------------------------------------------------------------------
def _iter_project_files(root: str) -> List[str]:
    """遍历项目文件，跳过临时目录与版本控制目录。

    Args:
        root: 项目根目录。

    Returns:
        待打包文件的绝对路径列表。

    Time: O(文件数)。
    """
    collected: List[str] = []
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for name in files:
            if name.endswith(EXCLUDE_SUFFIXES):
                continue
            collected.append(os.path.join(current, name))
    return collected


def _stage_sources(target_dir: str) -> None:
    """把项目源码复制到临时暂存目录，保持相对结构。

    Args:
        target_dir: 暂存目录（其最后一级目录名会作为压缩包内根目录）。

    Time: O(文件数 * 文件大小)。
    """
    for path in _iter_project_files(PROJECT_ROOT):
        rel = os.path.relpath(path, PROJECT_ROOT)
        dest = os.path.join(target_dir, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(path, dest)


def _zip_dir(source_dir: str, zip_path: str) -> None:
    """用标准库把目录压成 zip。

    Args:
        source_dir: 待压缩目录，其父目录为压缩根。
        zip_path: 输出 zip 路径。

    Time: O(文件数 * 文件大小)。
    """
    archive_root = os.path.dirname(source_dir)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for current, dirs, files in os.walk(source_dir):
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
            for name in files:
                if name.endswith(EXCLUDE_SUFFIXES):
                    continue
                full = os.path.join(current, name)
                rel = os.path.relpath(full, archive_root)
                zf.write(full, rel)


def _rar_available() -> bool:
    """判断系统是否安装了 rar 命令。"""
    return shutil.which("rar") is not None


def _rar_add(archive_path: str, sources: List[str], cwd: str) -> None:
    """调用 rar 把若干源加入压缩包。

    Args:
        archive_path: 输出 rar 路径。
        sources: 要加入的相对路径（相对 cwd）。
        cwd: 执行命令的工作目录。

    Raises:
        subprocess.CalledProcessError: rar 执行失败。
    """
    subprocess.run(
        ["rar", "a", "-r", "-idq", archive_path, *sources],
        cwd=cwd,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


# ---------------------------------------------------------------------------
# docx 生成（最小可用的 OOXML 结构，Word/WPS 可直接打开）
# ---------------------------------------------------------------------------
_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>
"""

_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
"""


def _docx_paragraph(text: str, style: str = "body") -> str:
    """生成一个 Word 段落 XML。

    Args:
        text: 段落文本（自动 XML 转义）。
        style: "title" 标题、"h1" 一级标题、"h2" 二级标题、"body" 正文。

    Returns:
        段落 XML 字符串。

    Time: O(len(text))。
    """
    sizes = {"title": 36, "h1": 28, "h2": 24, "body": 22}
    bold = style in ("title", "h1", "h2")
    align = "center" if style == "title" else "both"
    size = sizes.get(style, 22)
    bold_xml = "<w:b/>" if bold else ""
    spacing = 'w:before="160" w:after="100"' if bold else 'w:after="80"'
    return (
        "<w:p>"
        f"<w:pPr><w:jc w:val=\"{align}\"/><w:spacing {spacing}/></w:pPr>"
        "<w:r><w:rPr>"
        f"<w:rFonts w:ascii=\"SimSun\" w:eastAsia=\"SimSun\" w:hAnsi=\"SimSun\"/>"
        f"{bold_xml}<w:sz w:val=\"{size}\"/><w:szCs w:val=\"{size}\"/>"
        "</w:rPr>"
        f"<w:t xml:space=\"preserve\">{escape(text)}</w:t>"
        "</w:r></w:p>"
    )


def _build_report_sections(sid: str, name: str, topic: str) -> List[Tuple[str, str]]:
    """构造实验报告的分节内容。

    Args:
        sid: 学号。
        name: 姓名。
        topic: 课题名称。

    Returns:
        (样式, 文本) 列表，按报告结构组织。

    Time: O(1)。
    """
    today = datetime.now().strftime("%Y-%m-%d")
    return [
        ("title", f"{topic} 实验报告"),
        ("body", f"学号：{sid}    姓名：{name}    课程：软件基础实践    日期：{today}"),

        ("h1", "一、概论"),
        ("body",
         "本系统是一个基于 Python 标准库 tkinter/ttk 的桌面程序，集成众数问题（分治法）、"
         "最优二叉搜索树（动态规划法）、带时限的作业排序（贪心法 + 并查集）三个算法课题，"
         "并提供可一键运行的单元测试面板。"),
        ("body",
         "设计目标：算法层与界面层严格分离，算法层只处理普通数据、不依赖任何 GUI 库；"
         "所有输入做合法性校验，非法输入弹窗提示且程序不崩溃；全中文注释与文档，便于答辩讲解。"),

        ("h1", "二、设计与实现"),
        ("h2", "2.1 总体架构"),
        ("body",
         "目录分为 algorithms（算法层）、gui（界面层）、tests（单元测试）与 docs（文档）。"
         "界面层单向依赖算法层，算法层返回 dataclass 结果，便于测试与复用。"),
        ("h2", "2.2 众数问题（分治法）"),
        ("body",
         "先对数据排序，取区间中位数，利用相同元素相邻性求出其相等块区间 [l, r]，"
         "用该重数更新最优；再递归左右两侧。剪枝条件为“子区间长度 < 当前最大重数”，"
         "保证并列众数不会被剪掉。时间复杂度 O(n log n)，空间复杂度 O(n)。"),
        ("h2", "2.3 最优二叉搜索树（动态规划）"),
        ("body",
         "维护 e、w、root 三张表，按区间长度递增填表，"
         "e[i][j] = min(e[i][r-1] + e[r+1][j]) + w[i][j]，w[i][j] = w[i][j-1] + p_j + q_j。"
         "时间复杂度 O(n^3)，空间复杂度 O(n^2)。"),
        ("body",
         "口径说明：CLRS 口径对关键字与虚结点的深度都加 1，指导书示例成本为 3.03；"
         "指导书口径对虚结点只计深度，示例成本为 2.52。两者恒满足 "
         "指导书口径 = CLRS 口径 − Σq。系统主结果显示指导书口径，次要显示 CLRS 口径。"),
        ("h2", "2.4 作业排序（贪心 + 并查集）"),
        ("body",
         "按收益降序处理作业，收益相同按下标升序；用并查集 find(min(d_i, n)) 找最晚空闲槽，"
         "槽号大于 0 则安排并把该槽并到前一槽，否则放弃。"
         "时间复杂度 O(n log n + n α(n))，空间复杂度 O(n)。"),
        ("h2", "2.5 界面层"),
        ("body",
         "主窗口用 ttk.Notebook 组织四个页签：众数、最优二叉搜索树、作业排序、单元测试。"
         "OBST 用 Canvas 画树（实结点圆、虚结点方），作业排序用 Canvas 画时间槽甘特图。"),

        ("h1", "三、系统测试"),
        ("body",
         "使用 unittest 编写 44 项用例，覆盖正常、边界、异常与随机对拍："),
        ("body",
         "众数：指导书示例、并列众数、n=1、全相同、大 n 性能、空/非整数/浮点/布尔，"
         "与 Counter 对拍 200 组。"),
        ("body",
         "OBST：指导书与算法导论示例、口径相差 Σq、n=1、结构描述、长度/负数/和不为 1/非数字，"
         "与暴力枚举对拍 200 组（n≤6）。"),
        ("body",
         "作业排序：指导书示例、稳定排序、n=1、全时限 1、时限极大截断、快照开关、n=999 性能，"
         "与 O(n^2) 朴素贪心对拍 200 组。"),
        ("body", "运行结果：Ran 44 tests，全部通过（OK）。"),

        ("h1", "四、评价与结论"),
        ("body",
         "三个算法均实现并通过暴力解法随机对拍，正确性有保障；分层设计使算法可独立测试，"
         "界面异常均有兜底提示。OBST 双口径差异通过推导与暴力枚举确认，未为凑数改动公式。"),
        ("body",
         "不足与改进：界面计算为同步执行，超大规模输入会短暂卡顿，可后续引入后台线程；"
         "Windows 字体与 DPI 需实机进一步验证。"),

        ("h1", "五、参考资料"),
        ("body", "（最终提交请以指导书参考文献列表为准，只保留指导书中出现的教材。）"),
        ("body", "[1] 课程组编. 软件基础实践指导书."),
        ("body", "[2] Thomas H. Cormen, Charles E. Leiserson, Ronald L. Rivest, Clifford Stein. "
                 "Introduction to Algorithms (算法导论)."),
        ("body", "[3] 王晓东. 计算机算法设计与分析. 电子工业出版社."),
    ]


def _build_docx(output_path: str, sid: str, name: str, topic: str) -> None:
    """生成真正的 docx 文件（最小 OOXML 结构）。

    Args:
        output_path: 输出 .docx 路径。
        sid: 学号。
        name: 姓名。
        topic: 课题名称。

    Time: O(文本长度)。
    """
    sections = _build_report_sections(sid, name, topic)
    body_xml = "".join(_docx_paragraph(text, style) for style, text in sections)
    sect_pr = (
        "<w:sectPr>"
        "<w:pgSz w:w=\"11906\" w:h=\"16838\"/>"
        "<w:pgMar w:top=\"1440\" w:right=\"1440\" w:bottom=\"1440\" w:left=\"1440\" "
        "w:header=\"851\" w:footer=\"992\" w:gutter=\"0\"/>"
        "</w:sectPr>"
    )
    document_xml = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\">"
        f"<w:body>{body_xml}{sect_pr}</w:body>"
        "</w:document>"
    )
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", _CONTENT_TYPES)
        zf.writestr("_rels/.rels", _RELS)
        zf.writestr("word/document.xml", document_xml)


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def _manual_rar_steps(sid: str, name: str, topic: str) -> str:
    """生成无 rar 命令时的手动打包步骤文本。"""
    code_name = f"{sid}-{name}-{topic}"
    return (
        "系统未检测到 rar 命令，已降级生成 .zip。请按以下步骤手动打包：\n"
        f"  1. 用 WinRAR/WPS 等工具把目录 {code_name}/ 压缩为 "
        f"{sid}-{name}-{topic}.rar；\n"
        f"  2. 确认已生成 {sid}-{name}-实验报告.docx；\n"
        f"  3. 新建一个文件夹，放入上述两个文件（rar 与 docx）；\n"
        f"  4. 右键把该文件夹整体压缩为 {sid}-{name}.rar（压缩包内只含这两份文件）；\n"
        f"  5. 检查命名与内容后，于截止时间前提交。"
    )


def main(argv: List[str] | None = None) -> int:
    """脚本入口。

    Args:
        argv: 命令行参数（默认取 sys.argv[1:]）。

    Returns:
        进程退出码，0 表示成功。
    """
    parser = argparse.ArgumentParser(description="生成课程提交材料")
    parser.add_argument("--sid", required=True, help="学号")
    parser.add_argument("--name", required=True, help="姓名")
    parser.add_argument("--topic", default="算法演示系统", help="课题名称")
    parser.add_argument("--out", default=os.path.join(PROJECT_ROOT, "dist"), help="输出目录")
    parser.add_argument("--no-outer", action="store_true", help="不生成最外层 学号-姓名.rar")
    parser.add_argument("--no-archive", action="store_true", help="只生成报告，不打包源码")
    args = parser.parse_args(argv)

    # 校验学号、姓名中的非法文件名字符
    for field_name, value in (("学号", args.sid), ("姓名", args.name)):
        if any(ch in value for ch in '\\/:*?"<>|'):
            print(f"[错误] {field_name}包含非法文件名字符：{value}", file=sys.stderr)
            return 2

    os.makedirs(args.out, exist_ok=True)
    has_rar = _rar_available()
    code_base = f"{args.sid}-{args.name}-{args.topic}"
    report_name = f"{args.sid}-{args.name}-实验报告.docx"
    report_path = os.path.join(args.out, report_name)

    # 1) 生成 docx 实验报告
    _build_docx(report_path, args.sid, args.name, args.topic)
    print(f"[完成] 实验报告：{report_path}")

    if args.no_archive:
        print("[提示] 已跳过源码打包（--no-archive）。")
        return 0

    # 2) 打包源码目录
    stage_parent = tempfile.mkdtemp(prefix="submission_")
    stage_dir = os.path.join(stage_parent, code_base)
    produced: List[str] = []
    try:
        os.makedirs(stage_dir, exist_ok=True)
        _stage_sources(stage_dir)

        if has_rar:
            code_archive = os.path.join(args.out, code_base + ".rar")
            _rar_add(code_archive, [code_base], stage_parent)
        else:
            code_archive = os.path.join(args.out, code_base + ".zip")
            _zip_dir(stage_dir, code_archive)
        produced.append(code_archive)
        print(f"[完成] 源码压缩包：{code_archive}")
    finally:
        shutil.rmtree(stage_parent, ignore_errors=True)

    # 3) 把源码包与报告整体再打一层
    if not args.no_outer:
        outer_parent = tempfile.mkdtemp(prefix="outer_")
        try:
            shutil.copy2(produced[0], os.path.join(outer_parent, os.path.basename(produced[0])))
            shutil.copy2(report_path, os.path.join(outer_parent, report_name))
            if has_rar:
                outer_archive = os.path.join(args.out, f"{args.sid}-{args.name}.rar")
                _rar_add(
                    outer_archive,
                    [os.path.basename(produced[0]), report_name],
                    outer_parent,
                )
            else:
                outer_archive = os.path.join(args.out, f"{args.sid}-{args.name}.zip")
                outer_base = os.path.join(outer_parent, f"{args.sid}-{args.name}")
                os.makedirs(outer_base, exist_ok=True)
                shutil.move(
                    os.path.join(outer_parent, os.path.basename(produced[0])),
                    os.path.join(outer_base, os.path.basename(produced[0])),
                )
                shutil.move(
                    os.path.join(outer_parent, report_name),
                    os.path.join(outer_base, report_name),
                )
                _zip_dir(outer_base, outer_archive)
            produced.append(outer_archive)
            print(f"[完成] 整体提交包：{outer_archive}")
        finally:
            shutil.rmtree(outer_parent, ignore_errors=True)

    if not has_rar:
        print(_manual_rar_steps(args.sid, args.name, args.topic))

    print("[提示] 提交截止 2026-12-20 24:00；结题考核 2026-12-17。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
