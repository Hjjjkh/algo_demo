"""最优二叉搜索树（Optimal Binary Search Tree, 动态规划）。

给定 n 个关键字 k1..kn 的搜索概率 p[1..n]，以及 n+1 个虚结点
d0..dn 的概率 q[0..n]，构造使期望搜索成本最小的二叉搜索树。

期望成本定义（《算法导论》CLRS 口径，也是本系统采用的口径）：
    e = Σ p_i * (depth(k_i) + 1) + Σ q_j * (depth(d_j) + 1)
即每个关键字与每个虚结点的深度都加 1，等价于 “成功/失败搜索时
所比较的结点数”。

动态规划递推：
    w[i][j] = w[i][j-1] + p_j + q_j
    e[i][j] = min_{i<=r<=j} ( e[i][r-1] + e[r+1][j] + w[i][j] )
    root[i][j] = 取得最小值的根下标 r

边界：e[i][i-1] = w[i][i-1] = q[i-1]（只有虚结点 d_{i-1}）。

说明：该递推得到的 e[1][n] 采用 “关键字与虚结点深度均 +1” 的口径。
若采用 “关键字深度+1、虚结点仅计深度（相当于失败搜索的比较次数）”
的另一常见口径，同一棵最优树会得到更小的数值。课程指导书给出的
示例期望成本 2.52 正是后一种口径，本模块会同时给出两种口径的数值
（见 OBSTResult.textbook_cost），并在 README 中如实说明差异。
两种口径恰好相差 Σq：textbook_cost = cost - Σq。

本模块不导入任何 GUI 库。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

# 概率之和的容差
PROB_SUM_TOLERANCE = 1e-6
# 浮点比较用的极小量
_EPS = 1e-12


@dataclass
class OBSTNode:
    """最优二叉搜索树的结点。

    Attributes:
        kind: "key" 表示实结点（关键字），"dummy" 表示虚结点。
        index: 实结点为关键字下标 1..n；虚结点为虚下标 0..n。
        left: 左孩子，可能为 None。
        right: 右孩子，可能为 None。
    """

    kind: str
    index: int
    left: Optional["OBSTNode"] = None
    right: Optional["OBSTNode"] = None


@dataclass
class OBSTResult:
    """最优二叉搜索树求解结果。

    Attributes:
        n: 关键字个数。
        cost: 最小期望搜索成本（关键字与虚结点深度均 +1 口径）。
        e: 期望成本表，e[i][j] 为区间 [i, j] 的最优期望成本。
        w: 概率和表，w[i][j] 为区间 [i, j] 的概率总和。
        root: 根下标表，root[i][j] 为区间 [i, j] 最优子树的根。
        tree: 由 root 表还原出的最优树根结点。
        relations: 文字描述的最优树结构（根、左/右孩子关系）。
        key_depths: 实结点下标 -> 深度（根深度为 0）。
        dummy_depths: 虚结点下标 -> 深度（根深度为 0 时其孩子为 1）。
        textbook_cost: 采用 “关键字深度+1、虚结点计深度” 口径
            （即指导书口径）计算出的平均比较次数，用于与 2.52 对照。
            该口径与 cost 相差 Σq：textbook_cost = cost - Σq。
    """

    n: int
    cost: float
    e: List[List[float]]
    w: List[List[float]]
    root: List[List[int]]
    tree: OBSTNode
    relations: List[str] = field(default_factory=list)
    key_depths: Dict[int, int] = field(default_factory=dict)
    dummy_depths: Dict[int, int] = field(default_factory=dict)
    textbook_cost: float = 0.0


def _validate_probabilities(
    p: Sequence[float], q: Sequence[float]
) -> Tuple[List[float], List[float]]:
    """校验并转换关键字概率与虚结点概率。

    Args:
        p: 关键字概率序列，长度 n。
        q: 虚结点概率序列，长度 n+1。

    Returns:
        转换后的 (p 列表, q 列表)。

    Raises:
        ValueError: 长度不匹配、含负数、含非法类型或概率和不为 1。

    Time: O(n)；Space: O(n)。
    """
    p_list = list(p)
    q_list = list(q)
    n = len(p_list)
    if n == 0:
        raise ValueError("关键字个数必须大于 0，请输入至少一个关键字概率。")
    if len(q_list) != n + 1:
        raise ValueError(
            f"虚结点概率个数应为 {n + 1}（关键字数 + 1），实际为 {len(q_list)}。"
        )

    for name, seq in (("关键字概率 p", p_list), ("虚结点概率 q", q_list)):
        for idx, value in enumerate(seq):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} 中第 {idx + 1} 个值不是数字：{value!r}")
            if value < 0:
                raise ValueError(f"{name} 中第 {idx + 1} 个值为负数：{value}")
            # 概率不应大于 1，需在下方总和校验中也会体现，此处给出更直观提示
            if value > 1 + PROB_SUM_TOLERANCE:
                raise ValueError(f"{name} 中第 {idx + 1} 个值大于 1：{value}")

    total = sum(p_list) + sum(q_list)
    if abs(total - 1.0) > PROB_SUM_TOLERANCE:
        raise ValueError(
            f"所有概率之和必须为 1（容差 {PROB_SUM_TOLERANCE}），实际为 {total:.12f}。"
        )
    return [float(x) for x in p_list], [float(x) for x in q_list]


def _build_tree(root: List[List[int]], i: int, j: int) -> OBSTNode:
    """根据 root 表递归还原最优二叉搜索树。

    Args:
        root: 根下标表。
        i: 区间左端点（1 起始）。
        j: 区间右端点。

    Returns:
        该区间的子树根结点；i > j 时返回虚结点 d_{i-1}。

    Time: O(n)；Space: O(n)。
    """
    if i > j:
        return OBSTNode(kind="dummy", index=i - 1)
    r = root[i][j]
    node = OBSTNode(kind="key", index=r)
    node.left = _build_tree(root, i, r - 1)
    node.right = _build_tree(root, r + 1, j)
    return node


def _collect_depths(
    node: OBSTNode,
    depth: int,
    key_depths: Dict[int, int],
    dummy_depths: Dict[int, int],
) -> None:
    """遍历树，记录实结点与虚结点的深度（根深度为 0）。

    Time: O(n)；Space: O(n)（递归栈）。
    """
    if node.kind == "key":
        key_depths[node.index] = depth
    else:
        dummy_depths[node.index] = depth
        return
    if node.left is not None:
        _collect_depths(node.left, depth + 1, key_depths, dummy_depths)
    if node.right is not None:
        _collect_depths(node.right, depth + 1, key_depths, dummy_depths)


def _describe_relations(root: List[List[int]], n: int) -> List[str]:
    """生成最优树结构的文字描述。

    规则：
      - 根结点：``k_r 是根``；
      - 关键字孩子：``k_a 是 k_b 的左/右孩子``；
      - 虚结点孩子：``d_i 是 k_b 的左/右孩子``。

    Args:
        root: 根下标表。
        n: 关键字个数。

    Returns:
        按根优先、先左后右顺序排列的描述列表。

    Time: O(n)；Space: O(n)。
    """
    relations: List[str] = []
    if n == 0:
        return relations

    def name_of(child_kind: str, child_index: int) -> str:
        if child_kind == "key":
            return f"k{child_index}"
        return f"d{child_index}"

    def visit(i: int, j: int) -> None:
        if i > j:
            return
        r = root[i][j]
        relations.append(f"k{r} 是根" if not relations else f"k{r} 为子树的根")
        # 左孩子：区间 [i, r-1]
        if i <= r - 1:
            lr = root[i][r - 1]
            relations.append(f"k{lr} 是 k{r} 的左孩子")
        else:
            relations.append(f"d{i - 1} 是 k{r} 的左孩子")
        # 右孩子：区间 [r+1, j]
        if r + 1 <= j:
            rr = root[r + 1][j]
            relations.append(f"k{rr} 是 k{r} 的右孩子")
        else:
            relations.append(f"d{j} 是 k{r} 的右孩子")
        visit(i, r - 1)
        visit(r + 1, j)

    visit(1, n)
    # 去掉递归中重复出现的 “X 为子树的根” 描述，仅保留孩子关系与首个根
    deduped: List[str] = []
    for text in relations:
        if text.endswith("为子树的根"):
            # 该结点已在前一步作为 “左/右孩子” 说明过，跳过
            continue
        deduped.append(text)
    return deduped


def optimal_bst(p: Sequence[float], q: Sequence[float]) -> OBSTResult:
    """求解最优二叉搜索树。

    Args:
        p: 关键字概率序列，长度 n（下标 0 对应 k1）。
        q: 虚结点概率序列，长度 n+1（下标 0 对应 d0）。

    Returns:
        OBSTResult，含最小期望成本、e/w/root 三张表、最优树与结构描述。

    Raises:
        ValueError: 概率长度不匹配、含负数或概率和不为 1。

    Time: O(n^3)，三张表按区间长度递增填充。
    Space: O(n^2)，存储 e、w、root 三张表。
    """
    p_list, q_list = _validate_probabilities(p, q)
    n = len(p_list)
    size = n + 2
    inf = float("inf")

    # 使用 1 起始下标，e/w/root 均额外预留边界
    e: List[List[float]] = [[0.0] * size for _ in range(size)]
    w: List[List[float]] = [[0.0] * size for _ in range(size)]
    root: List[List[int]] = [[0] * size for _ in range(size)]

    # 边界：区间为空时只有虚结点 d_{i-1}
    for i in range(1, n + 2):
        e[i][i - 1] = q_list[i - 1]
        w[i][i - 1] = q_list[i - 1]

    # 按区间长度递增填表
    for length in range(1, n + 1):
        for i in range(1, n - length + 2):
            j = i + length - 1
            e[i][j] = inf
            w[i][j] = w[i][j - 1] + p_list[j - 1] + q_list[j]
            best_root = i
            best_cost = inf
            for r in range(i, j + 1):
                cost = e[i][r - 1] + e[r + 1][j] + w[i][j]
                if cost < best_cost - _EPS:
                    best_cost = cost
                    best_root = r
            e[i][j] = best_cost
            root[i][j] = best_root

    tree = _build_tree(root, 1, n)
    key_depths: Dict[int, int] = {}
    dummy_depths: Dict[int, int] = {}
    _collect_depths(tree, 0, key_depths, dummy_depths)

    # 指导书口径：关键字深度+1、虚结点仅计深度（对应 2.52）
    textbook = sum(p_list[k - 1] * (d + 1) for k, d in key_depths.items())
    textbook += sum(q_list[d] * depth for d, depth in dummy_depths.items())

    relations = _describe_relations(root, n)

    return OBSTResult(
        n=n,
        cost=e[1][n],
        e=e,
        w=w,
        root=root,
        tree=tree,
        relations=relations,
        key_depths=key_depths,
        dummy_depths=dummy_depths,
        textbook_cost=textbook,
    )


def _all_bst_structures(i: int, j: int) -> List[Tuple]:
    """枚举区间 [i, j] 上所有可能的二叉搜索树结构（递归生成）。

    返回用嵌套元组表示的结构：
      - 虚结点：``("d", dummy_index)``；
      - 实结点：``("k", key_index, left, right)``。

    Time: O( Catalan(n) * n )；Space: 指数级，仅用于 n <= 8 的对拍。
    """
    if i > j:
        return [("d", i - 1)]
    structures: List[Tuple] = []
    for r in range(i, j + 1):
        lefts = _all_bst_structures(i, r - 1)
        rights = _all_bst_structures(r + 1, j)
        for left in lefts:
            for right in rights:
                structures.append(("k", r, left, right))
    return structures


def _structure_cost(structure: Tuple, p: List[float], q: List[float], depth: int = 0) -> float:
    """计算给定树结构在 “深度均 +1” 口径下的期望成本。

    Time: O(n)；Space: O(n)（递归栈）。
    """
    if structure[0] == "d":
        return q[structure[1]] * (depth + 1)
    _, key, left, right = structure
    return (
        p[key - 1] * (depth + 1)
        + _structure_cost(left, p, q, depth + 1)
        + _structure_cost(right, p, q, depth + 1)
    )


def brute_force_obst(p: Sequence[float], q: Sequence[float], max_n: int = 8) -> float:
    """暴力枚举所有可能的二叉搜索树，求最小期望成本（用于对拍）。

    Args:
        p: 关键字概率序列。
        q: 虚结点概率序列。
        max_n: 允许的最大关键字个数，超过则拒绝，避免组合爆炸。

    Returns:
        所有树结构中的最小期望成本（与 optimal_bst 口径一致）。

    Raises:
        ValueError: 输入非法，或 n 超过 max_n。

    Time: O(Catalan(n) * n)，n <= 8 时可行（Catalan(8)=1430）。
    Space: 指数级，仅用于小规模验证。
    """
    p_list, q_list = _validate_probabilities(p, q)
    n = len(p_list)
    if n > max_n:
        raise ValueError(f"暴力枚举仅支持 n <= {max_n}，当前 n = {n}。")
    structures = _all_bst_structures(1, n)
    return min(_structure_cost(s, p_list, q_list) for s in structures)
