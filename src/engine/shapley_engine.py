"""Shapley 值引擎 - 合作博弈论量化因子贡献"""
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import logging
import math
import random

logger = logging.getLogger(__name__)


@dataclass
class ShapleyResult:
    """Shapley 值计算结果"""
    dept_name: str
    shapley_vector: Dict[str, float]  # 因子名称 -> Shapley 值
    total_score: float
    fairness_gap: float  # 当前评分与公平评分差距
    contributions: Dict[str, Tuple[float, float]]  # 因子 -> (绝对贡献, 百分比)

    def get_shapley_vector_list(self) -> List[float]:
        """返回 Shapley 值列表（按因子名称排序）"""
        return [self.shapley_vector[k] for k in sorted(self.shapley_vector.keys())]


class PerformanceGame:
    """
    科室绩效合作博弈模型
    将 n 个因子视为博弈中的"玩家"，共同决定科室绩效评分
    """

    def __init__(self, factor_names: List[str], factor_values: List[float]):
        """
        初始化博弈模型
        :param factor_names: 因子名称列表
        :param factor_values: 因子标准化值列表 [0,1]
        """
        self.factor_names = factor_names
        self.factor_values = factor_values
        self.n = len(factor_names)
        self._value_cache: Dict[Tuple[int, ...], float] = {}

    def value(self, coalition: Tuple[int, ...]) -> float:
        """
        联盟值函数 v(S)
        计算给定因子联盟的绩效贡献
        :param coalition: 联盟中因子索引的元组
        :return: 联盟的绩效贡献值
        """
        # 使用缓存避免重复计算
        if coalition in self._value_cache:
            return self._value_cache[coalition]

        if len(coalition) == 0:
            result = 0.0
        else:
            # 使用加权求和作为联盟值函数
            # v(S) = sum(w_i * v_i) where w_i 是基于联盟规模的折扣因子
            discount = len(coalition) / self.n  # 联盟规模折扣
            result = sum(
                self.factor_values[i] * discount
                for i in coalition
            )

        self._value_cache[coalition] = result
        return result

    def clear_cache(self):
        """清空缓存"""
        self._value_cache.clear()


class ShapleyValueCalculator:
    """
    精确 Shapley 值计算器（枚举法）
    适合因子数 ≤ 10 的情况
    时间复杂度：O(2^n * n)
    """

    def __init__(self, game: PerformanceGame):
        self.game = game

    def calculate(self) -> Dict[str, float]:
        """
        计算精确 Shapley 值
        :return: 因子名称 -> Shapley 值 字典
        """
        n = self.game.n
        shapley_values = {name: 0.0 for name in self.game.factor_names}

        # 枚举所有可能的联盟
        for i in range(n):
            # 计算因子 i 的 Shapley 值
            for coalition_size in range(n):
                # 所有大小为 coalition_size 的联盟
                pass  # 简化表示，实际用枚举

            # 使用更直接的公式计算
            for S in self._enumerate_subsets_without_i(i):
                # |S|!
                size_S = len(S)
                factorial_size_S = math.factorial(size_S)

                # (n - |S| - 1)!
                size_S_complement = n - size_S - 1
                factorial_size_S_complement = math.factorial(size_S_complement)

                # |S|! * (n - |S| - 1)! / n!
                weight = factorial_size_S * factorial_size_S_complement / math.factorial(n)

                # v(S ∪ {i}) - v(S)
                S_with_i = tuple(sorted(list(S) + [i]))
                marginal_contribution = self.game.value(S_with_i) - self.game.value(S)

                shapley_values[self.game.factor_names[i]] += weight * marginal_contribution

        logger.info(f"Shapley 值计算完成：{shapley_values}")
        return shapley_values

    def _enumerate_subsets_without_i(self, i: int) -> List[Tuple[int, ...]]:
        """枚举所有不包含因子 i 的子集"""
        subsets = []
        n = self.game.n

        for mask in range(1 << n):
            if not (mask & (1 << i)):
                subset = tuple(j for j in range(n) if mask & (1 << j))
                subsets.append(subset)

        return subsets


class ShapleyValueSamplingCalculator:
    """
    Monte Carlo 采样近似 Shapley 值计算器
    适合因子数 > 10 的情况
    """

    def __init__(self, game: PerformanceGame, n_samples: int = 10000):
        """
        初始化采样计算器
        :param game: 博弈模型
        :param n_samples: 采样次数
        """
        self.game = game
        self.n_samples = n_samples

    def calculate(self) -> Dict[str, float]:
        """
        通过 Monte Carlo 采样计算近似 Shapley 值
        :return: 因子名称 -> Shapley 值 字典
        """
        n = self.game.n
        shapley_sums = {name: 0.0 for name in self.game.factor_names}

        for _ in range(self.n_samples):
            # 随机排列因子顺序
            permutation = list(range(n))
            random.shuffle(permutation)

            # 计算每个因子在随机排列下的边际贡献
            coalition = []
            prev_value = 0.0

            for i in permutation:
                # 边际贡献 = v(S ∪ {i}) - v(S)
                new_coalition = tuple(sorted(coalition + [i]))
                new_value = self.game.value(new_coalition)
                marginal = new_value - prev_value

                shapley_sums[self.game.factor_names[i]] += marginal
                prev_value = new_value
                coalition.append(i)

        # 平均
        n_samples = self.n_samples
        shapley_values = {
            name: total / n_samples
            for name, total in shapley_sums.items()
        }

        logger.info(f"Monte Carlo Shapley 值计算完成（{self.n_samples}次采样）：{shapley_values}")
        return shapley_values


def calculate_shapley_values(
    factor_names: List[str],
    factor_values: List[float],
    use_sampling: bool = False,
    n_samples: int = 10000
) -> Dict[str, float]:
    """
    计算 Shapley 值的主函数
    :param factor_names: 因子名称列表
    :param factor_values: 因子标准化值列表
    :param use_sampling: 是否使用采样近似
    :param n_samples: 采样次数
    :return: 因子名称 -> Shapley 值 字典
    """
    game = PerformanceGame(factor_names, factor_values)

    if use_sampling or len(factor_names) > 10:
        calculator = ShapleyValueSamplingCalculator(game, n_samples)
    else:
        calculator = ShapleyValueCalculator(game)

    return calculator.calculate()


def get_contribution_report(
    shapley_values: Dict[str, float],
    total_score: float
) -> Dict[str, Tuple[float, float]]:
    """
    生成每个因子贡献度报告
    :param shapley_values: Shapley 值字典
    :param total_score: 总评分
    :return: 因子 -> (绝对贡献, 百分比)
    """
    contributions = {}
    total_shapley = sum(shapley_values.values())

    for factor, shapley in shapley_values.items():
        # 绝对贡献就是 Shapley 值本身
        absolute = shapley
        # 百分比贡献
        percentage = (shapley / total_shapley * 100) if total_shapley != 0 else 0
        contributions[factor] = (absolute, percentage)

    return contributions


def get_fairness_gap(current_score: float, fair_score: float) -> float:
    """
    计算公平差距
    :param current_score: 当前评分
    :param fair_score: 公平评分（通常是标准化后的综合评分）
    :return: 差距值（正数表示被低估，负数表示被高估）
    """
    return current_score - fair_score


def get_shapley_vector(shapley_values: Dict[str, float]) -> np.ndarray:
    """
    返回 Shapley 值向量（按因子名称排序）
    """
    return np.array([shapley_values[k] for k in sorted(shapley_values.keys())])


@dataclass
class ShapleyAnalysisResult:
    """Shapley 分析完整结果"""
    dept_name: str
    factor_names: List[str]
    shapley_values: Dict[str, float]
    contributions: Dict[str, Tuple[float, float]]
    total_score: float
    fairness_gap: float
    use_sampling: bool

    def to_dict(self) -> Dict:
        """转换为字典格式"""
        return {
            "dept_name": self.dept_name,
            "factor_names": self.factor_names,
            "shapley_values": self.shapley_values,
            "contributions": {
                k: {"absolute": v[0], "percentage": v[1]}
                for k, v in self.contributions.items()
            },
            "total_score": self.total_score,
            "fairness_gap": self.fairness_gap,
            "use_sampling": self.use_sampling,
        }


def analyze_dept_shapley(
    dept_name: str,
    factor_names: List[str],
    factor_values: List[float],
    use_sampling: bool = False,
    n_samples: int = 10000
) -> ShapleyAnalysisResult:
    """
    分析指定科室的 Shapley 值
    :param dept_name: 科室名称
    :param factor_names: 因子名称列表
    :param factor_values: 因子标准化值列表
    :param use_sampling: 是否使用采样近似
    :param n_samples: 采样次数
    :return: Shapley 分析完整结果
    """
    # 计算 Shapley 值
    shapley_values = calculate_shapley_values(
        factor_names, factor_values, use_sampling, n_samples
    )

    # 计算总评分（综合因子值的加权和）
    total_score = sum(factor_values) / len(factor_values) if factor_values else 0

    # 生成贡献报告
    contributions = get_contribution_report(shapley_values, total_score)

    # 计算公平差距（当前评分 vs 平均评分）
    fair_score = sum(factor_values) / len(factor_values) if factor_values else 0
    fairness_gap = get_fairness_gap(total_score, fair_score)

    return ShapleyAnalysisResult(
        dept_name=dept_name,
        factor_names=factor_names,
        shapley_values=shapley_values,
        contributions=contributions,
        total_score=total_score,
        fairness_gap=fairness_gap,
        use_sampling=use_sampling,
    )