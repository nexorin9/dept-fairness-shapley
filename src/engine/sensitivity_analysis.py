"""Shapley 敏感性分析模块 - 分析 Shapley 值对因子权重变化的敏感性"""
import numpy as np
from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class SensitivityIndex:
    """敏感性指数"""
    factor_name: str
    sensitivity_score: float  # 敏感性得分（越高越敏感）
    rank: int  # 敏感性排名


@dataclass
class SensitivityMatrix:
    """敏感性矩阵"""
    factor_names: List[str]
    matrix: np.ndarray  # n x n 矩阵，element[i,j] 表示因子 i 对因子 j 变化的敏感性


class SensitivityAnalyzer:
    """
    Shapley 值敏感性分析器
    分析每个因子的 Shapley 值对其他因子权重/值变化的敏感性
    """

    def __init__(
        self,
        factor_names: List[str],
        base_values: List[float],
        base_shapley: Dict[str, float],
        perturbation_ratio: float = 0.1
    ):
        """
        初始化敏感性分析器
        :param factor_names: 因子名称列表
        :param base_values: 因子基准值列表
        :param base_shapley: 基准 Shapley 值字典
        :param perturbation_ratio: 扰动比例（默认10%）
        """
        self.factor_names = factor_names
        self.base_values = base_values
        self.base_shapley = base_shapley
        self.n = len(factor_names)
        self.perturbation_ratio = perturbation_ratio
        self._sensitivity_matrix: Optional[np.ndarray] = None
        self._sensitivity_indices: Optional[List[SensitivityIndex]] = None

    def _compute_perturbed_shapley(
        self,
        factor_idx: int,
        value_change: float
    ) -> Dict[str, float]:
        """
        计算扰动后的 Shapley 值
        这里通过修改联盟值函数中的某个因子值来模拟敏感性分析
        """
        from src.engine.shapley_engine import (
            PerformanceGame,
            ShapleyValueCalculator,
            ShapleyValueSamplingCalculator,
        )

        # 创建扰动后的因子值
        perturbed_values = self.base_values.copy()
        perturbed_values[factor_idx] += value_change

        # 确保值在 [0, 1] 范围内
        perturbed_values = [max(0.0, min(1.0, v)) for v in perturbed_values]

        # 创建博弈模型并计算
        game = PerformanceGame(self.factor_names, perturbed_values)

        if self.n <= 10:
            calculator = ShapleyValueCalculator(game)
        else:
            calculator = ShapleyValueSamplingCalculator(game, n_samples=5000)

        return calculator.calculate()

    def compute_sensitivity_matrix(self) -> SensitivityMatrix:
        """
        计算敏感性矩阵
        matrix[i,j] = 因子 j 的值变化对因子 i 的 Shapley 值的影响程度
        """
        if self._sensitivity_matrix is not None:
            return SensitivityMatrix(self.factor_names, self._sensitivity_matrix)

        # 初始化敏感性矩阵
        sensitivity_matrix = np.zeros((self.n, self.n))

        # 对每个因子 j 进行扰动
        for j in range(self.n):
            # 计算扰动量
            base_val = self.base_values[j]
            perturbation = base_val * self.perturbation_ratio

            # 上下扰动都计算
            perturbed_shapley_up = self._compute_perturbed_shapley(j, perturbation)
            perturbed_shapley_down = self._compute_perturbed_shapley(j, -perturbation)

            # 计算每个因子 i 的 Shapley 值变化
            for i in range(self.n):
                factor_i = self.factor_names[i]
                base_shapley_i = self.base_shapley.get(factor_i, 0.0)

                # 使用对称变化率作为敏感性度量
                shapley_up = perturbed_shapley_up.get(factor_i, 0.0)
                shapley_down = perturbed_shapley_down.get(factor_i, 0.0)

                # 平均变化率
                if abs(perturbation * 2) > 1e-9:
                    sensitivity = (shapley_up - shapley_down) / (perturbation * 2)
                else:
                    sensitivity = 0.0

                sensitivity_matrix[i, j] = abs(sensitivity)

        self._sensitivity_matrix = sensitivity_matrix

        logger.info(f"敏感性矩阵计算完成：\n{sensitivity_matrix}")
        return SensitivityMatrix(self.factor_names, sensitivity_matrix)

    def get_sensitivity_indices(self) -> List[SensitivityIndex]:
        """
        获取每个因子的敏感性指数
        :return: 按敏感性排序的因子列表
        """
        if self._sensitivity_indices is not None:
            return self._sensitivity_indices

        matrix = self.compute_sensitivity_matrix()

        # 计算每个因子的综合敏感性指数
        # 方法：对敏感性矩阵每列求和（该因子受影响程度）或者每行求和（该因子影响他人的程度）
        # 这里采用列和：因子 j 的敏感性 = sum(matrix[i,j] for i in range(n))
        # 表示当因子 j 变化时，对所有其他因子 Shapley 值的影响程度

        col_sums = np.sum(self._sensitivity_matrix, axis=0)

        indices = []
        for j, factor_name in enumerate(self.factor_names):
            indices.append(SensitivityIndex(
                factor_name=factor_name,
                sensitivity_score=float(col_sums[j]),
                rank=0  # 待填充
            ))

        # 按敏感性得分降序排序
        indices.sort(key=lambda x: x.sensitivity_score, reverse=True)

        # 填充排名
        for rank, idx in enumerate(indices):
            idx.rank = rank + 1

        self._sensitivity_indices = indices
        return indices

    def get_robust_factors(self, threshold: float = 0.5) -> List[str]:
        """
        识别稳健因子（敏感性低的因子）
        :param threshold: 敏感性阈值，低于此值的因子被认为是稳健的
        :return: 稳健因子名称列表
        """
        indices = self.get_sensitivity_indices()
        return [
            idx.factor_name
            for idx in indices
            if idx.sensitivity_score <= threshold
        ]

    def get_sensitive_factors(self, threshold: float = 1.0) -> List[str]:
        """
        识别敏感因子（敏感性高的因子）
        :param threshold: 敏感性阈值，高于此值的因子被认为是敏感的
        :return: 敏感因子名称列表
        """
        indices = self.get_sensitivity_indices()
        return [
            idx.factor_name
            for idx in indices
            if idx.sensitivity_score >= threshold
        ]

    def get_top_sensitive_factors(self, n: int = 3) -> List[str]:
        """
        获取最敏感的 n 个因子
        :param n: 返回数量
        :return: 最敏感因子名称列表
        """
        indices = self.get_sensitivity_indices()
        return [idx.factor_name for idx in indices[:n]]

    def get_most_robust_factors(self, n: int = 3) -> List[str]:
        """
        获取最稳健的 n 个因子
        :param n: 返回数量
        :return: 最稳健因子名称列表
        """
        indices = self.get_sensitivity_indices()
        return [idx.factor_name for idx in indices[-n:]]


def format_sensitivity_report(
    analyzer: SensitivityAnalyzer,
    include_matrix: bool = False
) -> str:
    """
    生成敏感性分析报告
    :param analyzer: 敏感性分析器
    :param include_matrix: 是否包含敏感性矩阵
    :return: 格式化的报告文本
    """
    indices = analyzer.get_sensitivity_indices()
    matrix = analyzer.compute_sensitivity_matrix()

    lines = []
    lines.append("=" * 60)
    lines.append("Shapley 值敏感性分析报告")
    lines.append("=" * 60)
    lines.append("")

    # 敏感性排名
    lines.append("因子敏感性排名（从高到低）：")
    lines.append("-" * 40)
    for idx in indices:
        sensitivity_label = "高敏感" if idx.sensitivity_score >= 1.0 else "中敏感" if idx.sensitivity_score >= 0.5 else "稳健"
        lines.append(
            f"  {idx.rank}. {idx.factor_name}: "
            f"敏感性指数={idx.sensitivity_score:.4f} [{sensitivity_label}]"
        )
    lines.append("")

    # 稳健因子
    robust = analyzer.get_robust_factors()
    lines.append(f"稳健因子（敏感性指数 ≤ 0.5）：{', '.join(robust) if robust else '无'}")
    lines.append("")

    # 敏感因子
    sensitive = analyzer.get_sensitive_factors()
    lines.append(f"敏感因子（敏感性指数 ≥ 1.0）：{', '.join(sensitive) if sensitive else '无'}")
    lines.append("")

    # 敏感性矩阵
    if include_matrix:
        lines.append("敏感性矩阵：")
        lines.append("-" * 40)
        header = "        " + "  ".join(f"{name[:4]:>6}" for name in matrix.factor_names)
        lines.append(header)

        for i, row in enumerate(matrix.matrix):
            row_str = f"{matrix.factor_names[i][:4]:>6}" + "  ".join(f"{v:>6.3f}" for v in row)
            lines.append(row_str)
        lines.append("")

    # 解读
    lines.append("解读：")
    lines.append("- 敏感性指数越高，该因子的 Shapley 值对其他因子变化的响应越剧烈")
    lines.append("- 稳健因子适合作为绩效评价的稳定基准")
    lines.append("- 敏感因子需要重点关注，可能导致评价结果波动")

    return "\n".join(lines)


def analyze_shapley_sensitivity(
    factor_names: List[str],
    factor_values: List[float],
    shapley_values: Dict[str, float],
    perturbation_ratio: float = 0.1
) -> SensitivityAnalyzer:
    """
    便捷函数：对 Shapley 值进行敏感性分析
    :param factor_names: 因子名称列表
    :param factor_values: 因子值列表
    :param shapley_values: 计算得到的 Shapley 值
    :param perturbation_ratio: 扰动比例
    :return: 敏感性分析器
    """
    analyzer = SensitivityAnalyzer(
        factor_names=factor_names,
        base_values=factor_values,
        base_shapley=shapley_values,
        perturbation_ratio=perturbation_ratio
    )
    return analyzer