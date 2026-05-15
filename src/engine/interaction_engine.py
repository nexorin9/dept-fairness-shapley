"""因子交互效应分析引擎 - 量化因子间的交互贡献"""
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import logging
import math

logger = logging.getLogger(__name__)


@dataclass
class InteractionIndex:
    """交互指数"""
    factor1: str
    factor2: str
    interaction_value: float
    significance: str  # "high", "medium", "low"
    raw_interaction: float

    def to_dict(self) -> Dict:
        return {
            "factor1": self.factor1,
            "factor2": self.factor2,
            "interaction_value": self.interaction_value,
            "significance": self.significance,
            "raw_interaction": self.raw_interaction,
        }


@dataclass
class KOrderInteraction:
    """k阶交互效应"""
    factors: Tuple[str, ...]
    order: int
    interaction_value: float

    def to_dict(self) -> Dict:
        return {
            "factors": list(self.factors),
            "order": self.order,
            "interaction_value": self.interaction_value,
        }


class InteractionEngine:
    """
    因子交互效应分析引擎
    使用 Shapley 交互指数量化因子间的交互效应
    """

    def __init__(self, factor_names: List[str], factor_values: List[float]):
        """
        初始化交互引擎
        :param factor_names: 因子名称列表
        :param factor_values: 因子标准化值列表 [0,1]
        """
        self.factor_names = factor_names
        self.factor_values = factor_values
        self.n = len(factor_names)
        self._cache: Dict[Tuple, float] = {}

    def _value(self, coalition: Tuple[int, ...]) -> float:
        """联盟值函数 v(S)"""
        if len(coalition) == 0:
            return 0.0
        discount = len(coalition) / self.n
        return sum(
            self.factor_values[i] * discount
            for i in coalition
        )

    def _shapley_value_single(self, i: int) -> float:
        """计算单个因子的 Shapley 值"""
        n = self.n
        total = 0.0

        for mask in range(1 << n):
            if not (mask & (1 << i)):
                S = tuple(j for j in range(n) if mask & (1 << j))
                size_S = len(S)

                weight = (
                    math.factorial(size_S)
                    * math.factorial(n - size_S - 1)
                    / math.factorial(n)
                )

                S_with_i = tuple(sorted(list(S) + [i]))
                marginal = self._value(S_with_i) - self._value(S)
                total += weight * marginal

        return total

    def compute_pairwise(self) -> List[InteractionIndex]:
        """
        计算两两因子交互指数
        :return: 交互指数列表
        """
        results = []
        n = self.n

        for i in range(n):
            for j in range(i + 1, n):
                # 计算联合贡献
                # v({i,j}) - v({i}) - v({j})
                v_ij = self._value((i, j))
                v_i = self._value((i,))
                v_j = self._value((j,))

                # 期望的独立贡献
                shapley_i = self._shapley_value_single(i)
                shapley_j = self._shapley_value_single(j)
                expected = shapley_i + shapley_j

                # 交互效应 = 实际联合贡献 - 期望独立贡献
                interaction = v_ij - expected

                # 归一化
                abs_max = max(abs(interaction), 1e-10)
                normalized = interaction / abs_max

                # 判断显著性
                if abs(normalized) > 0.1:
                    significance = "high"
                elif abs(normalized) > 0.05:
                    significance = "medium"
                else:
                    significance = "low"

                results.append(InteractionIndex(
                    factor1=self.factor_names[i],
                    factor2=self.factor_names[j],
                    interaction_value=normalized,
                    significance=significance,
                    raw_interaction=interaction,
                ))

        logger.info(f"两两交互指数计算完成：{len(results)} 对因子")
        return results

    def compute_all(self) -> List[KOrderInteraction]:
        """
        计算所有 k 阶交互效应
        :return: k阶交互效应列表
        """
        results = []
        n = self.n

        for k in range(2, n + 1):
            # 枚举所有大小为 k 的联盟
            from itertools import combinations

            for combo in combinations(range(n), k):
                coalition = tuple(sorted(combo))

                # 计算 Shapley 交互指数（k阶）
                # 使用简化的 Banzhaf 交互指数变体
                interaction = self._compute_k_order_interaction(coalition)

                if abs(interaction) > 1e-10:
                    results.append(KOrderInteraction(
                        factors=tuple(self.factor_names[i] for i in coalition),
                        order=k,
                        interaction_value=interaction,
                    ))

        logger.info(f"k阶交互效应计算完成：{len(results)} 个交互项")
        return results

    def _compute_k_order_interaction(self, coalition: Tuple[int, ...]) -> float:
        """计算 k 阶交互效应"""
        if len(coalition) < 2:
            return 0.0

        k = len(coalition)

        # 使用 Shapley 交互指数定义
        # phi_k(S) = sum_{T subset S} (-1)^{|S|-|T|} v(T) / C(|S|, |T|)
        total = 0.0
        from itertools import combinations, chain

        for subset_size in range(1, k + 1):
            sign = (-1) ** (k - subset_size)
            coeff = math.comb(k - 1, subset_size - 1)

            # 枚举所有大小为 subset_size 的子集
            for subset in combinations(coalition, subset_size):
                subset_val = self._value(tuple(sorted(subset)))
                total += sign * coeff * subset_val

        return total / k

    def get_significant_pairs(
        self,
        threshold: float = 0.05
    ) -> List[InteractionIndex]:
        """
        找出显著交互的因子对
        :param threshold: 显著性阈值
        :return: 显著交互的因子对列表
        """
        pairwise = self.compute_pairwise()
        return [
            idx for idx in pairwise
            if abs(idx.interaction_value) >= threshold
        ]

    def get_most_interactive_factors(
        self,
        top_n: int = 3
    ) -> List[Tuple[str, float]]:
        """
        找出交互性最强的因子（参与最多显著交互）
        :param top_n: 返回前n个
        :return: (因子名, 交互强度总和) 列表
        """
        pairwise = self.compute_pairwise()
        scores: Dict[str, float] = {name: 0.0 for name in self.factor_names}

        for idx in pairwise:
            if idx.significance in ("high", "medium"):
                scores[idx.factor1] += abs(idx.raw_interaction)
                scores[idx.factor2] += abs(idx.raw_interaction)

        sorted_scores = sorted(
            scores.items(),
            key=lambda x: x[1],
            reverse=True
        )
        return sorted_scores[:top_n]


def format_interaction_matrix(
    interactions: List[InteractionIndex],
    factor_names: List[str]
) -> str:
    """
    格式化交互矩阵为可读字符串
    :param interactions: 交互指数列表
    :param factor_names: 因子名称列表
    :return: 矩阵格式字符串
    """
    n = len(factor_names)
    matrix = [[0.0] * n for _ in range(n)]

    # 填充矩阵
    name_to_idx = {name: i for i, name in enumerate(factor_names)}
    for idx in interactions:
        i = name_to_idx.get(idx.factor1)
        j = name_to_idx.get(idx.factor2)
        if i is not None and j is not None:
            matrix[i][j] = idx.interaction_value
            matrix[j][i] = idx.interaction_value

    # 格式化输出
    lines = []
    header = "    " + "  ".join(f"{name[:4]:>4}" for name in factor_names)
    lines.append(header)
    lines.append("   +" + "-" * (len(factor_names) * 5 + 1))

    for i, row in enumerate(matrix):
        row_str = "  ".join(f"{val:>4.2f}" for val in row)
        lines.append(f"{factor_names[i][:4]:>4} | {row_str}")

    return "\n".join(lines)


def compute_interaction_report(
    factor_names: List[str],
    factor_values: List[float],
    top_pairs: int = 5
) -> Dict:
    """
    生成交互效应分析报告
    :param factor_names: 因子名称列表
    :param factor_values: 因子标准化值列表
    :param top_pairs: 返回显著交互对数量
    :return: 分析报告字典
    """
    engine = InteractionEngine(factor_names, factor_values)

    pairwise = engine.compute_pairwise()
    significant = engine.get_significant_pairs()

    # 按交互强度排序
    significant_sorted = sorted(
        significant,
        key=lambda x: abs(x.raw_interaction),
        reverse=True
    )[:top_pairs]

    most_interactive = engine.get_most_interactive_factors(top_pairs)

    return {
        "factor_names": factor_names,
        "pairwise_interactions": [idx.to_dict() for idx in pairwise],
        "significant_pairs": [idx.to_dict() for idx in significant_sorted],
        "most_interactive_factors": [
            {"factor": name, "score": score}
            for name, score in most_interactive
        ],
        "matrix": format_interaction_matrix(pairwise, factor_names),
    }