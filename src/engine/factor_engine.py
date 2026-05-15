"""因子计算引擎 - AHP权重+标准化"""
import numpy as np
from enum import Enum
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class FactorTypeEnum(Enum):
    """因子类型枚举"""
    BED_SIZE = "bed_size"           # 床位规模
    TALENT_STRUCTURE = "talent_structure"  # 人才结构
    WORKLOAD = "workload"           # 工作强度
    RISK_FACTOR = "risk_factor"     # 风险系数
    TURNOVER_RATE = "turnover_rate" # 离职率
    NIGHT_SHIFT = "night_shift"     # 夜班频次


@dataclass
class RawFactor:
    """原始因子数据类"""
    dept_name: str
    factor_type: FactorTypeEnum
    raw_value: float


class Standardizer:
    """标准化器 - MinMaxScaler"""

    @staticmethod
    def minmax_scale(values: List[float], min_val: float = None, max_val: float = None) -> List[float]:
        """MinMax标准化到[0,1]"""
        if not values:
            return []
        values = np.array(values, dtype=float)
        actual_min = np.min(values) if min_val is None else min_val
        actual_max = np.max(values) if max_val is None else max_val

        if actual_max == actual_min:
            return [0.5] * len(values)  # 避免除零

        normalized = (values - actual_min) / (actual_max - actual_min)
        return normalized.tolist()

    @staticmethod
    def standardize_factors(raw_factors: List[RawFactor]) -> Dict[FactorTypeEnum, List[float]]:
        """将原始因子按类型分组并标准化"""
        factors_by_type: Dict[FactorTypeEnum, List[Tuple[str, float]]] = {}

        for rf in raw_factors:
            if rf.factor_type not in factors_by_type:
                factors_by_type[rf.factor_type] = []
            factors_by_type[rf.factor_type].append((rf.dept_name, rf.raw_value))

        result = {}
        for factor_type, dept_values in factors_by_type.items():
            raw_values = [v for _, v in dept_values]
            normalized = Standardizer.minmax_scale(raw_values)
            result[factor_type] = normalized

        return result


class AhpPairwiseComparator:
    """AHP两两比较矩阵构建器"""

    def __init__(self, factor_types: List[FactorTypeEnum]):
        self.factor_types = factor_types
        self.n = len(factor_types)
        # 默认矩阵：基于Saaty标度
        self.matrix = self._create_default_matrix()

    def _create_default_matrix(self) -> np.ndarray:
        """创建默认两两比较矩阵（Saaty 1-9标度）"""
        # 默认权重：工作强度最重要，风险其次，人才结构第三...
        importance_order = [
            FactorTypeEnum.WORKLOAD,      # 工作强度最重要
            FactorTypeEnum.RISK_FACTOR,   # 风险系数
            FactorTypeEnum.TALENT_STRUCTURE,  # 人才结构
            FactorTypeEnum.BED_SIZE,      # 床位规模
            FactorTypeEnum.NIGHT_SHIFT,   # 夜班频次
            FactorTypeEnum.TURNOVER_RATE, # 离职率
        ]

        matrix = np.ones((self.n, self.n), dtype=float)

        for i, type_i in enumerate(importance_order):
            for j, type_j in enumerate(importance_order):
                if i == j:
                    continue
                diff = abs(i - j)
                if diff == 1:
                    matrix[i, j] = 3  # 稍微重要
                elif diff == 2:
                    matrix[i, j] = 5  # 明显重要
                elif diff == 3:
                    matrix[i, j] = 7  # 强烈重要
                else:
                    matrix[i, j] = 9  # 极端重要

                # 反向比较
                if matrix[i, j] > 1:
                    matrix[j, i] = 1 / matrix[i, j]

        return matrix

    def set_comparison(self, i: int, j: int, value: float) -> None:
        """设置两两比较值"""
        if 0 <= i < self.n and 0 <= j < self.n:
            self.matrix[i, j] = value
            self.matrix[j, i] = 1 / value if value != 0 else 0

    def get_matrix(self) -> np.ndarray:
        """获取比较矩阵"""
        return self.matrix.copy()


class AhpWeightCalculator:
    """AHP权重计算器"""

    def __init__(self, pairwise_matrix: np.ndarray):
        self.matrix = pairwise_matrix
        self.n = pairwise_matrix.shape[0]

    def _compute_priority_vector(self) -> np.ndarray:
        """计算特征向量（几何平均法）"""
        # 几何平均法：每行元素乘积的n次方根，然后归一化
        row_products = np.prod(self.matrix, axis=1)
        geometric_means = row_products ** (1 / self.n)
        weights = geometric_means / np.sum(geometric_means)
        return weights

    def _compute_lambda_max(self, weights: np.ndarray) -> float:
        """计算最大特征值"""
        weighted_sum = self.matrix @ weights
        ratio = weighted_sum / weights
        return np.mean(ratio)

    def _compute_consistency_index(self, weights: np.ndarray) -> float:
        """计算一致性指标CI"""
        n = self.n
        lambda_max = self._compute_lambda_max(weights)
        ci = (lambda_max - n) / (n - 1)
        return ci

    def _get_random_index(self, n: int) -> float:
        """获取随机一致性指标RI"""
        ri_table = {
            1: 0, 2: 0, 3: 0.58, 4: 0.90, 5: 1.12,
            6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49
        }
        return ri_table.get(n, 1.49)

    def calculate_weights(self) -> Tuple[np.ndarray, float]:
        """
        计算AHP权重向量和一致性比率
        返回：(权重向量, 一致性比率CR)
        """
        weights = self._compute_priority_vector()
        ci = self._compute_consistency_index(weights)
        ri = self._get_random_index(self.n)

        if ri == 0:
            cr = 0  # 对于n<=2，CR定义为0
        else:
            cr = ci / ri

        logger.info(f"AHP计算完成：lambda_max={self._compute_lambda_max(weights):.4f}, CI={ci:.4f}, RI={ri:.4f}, CR={cr:.4f}")

        return weights, cr

    def is_consistent(self, cr_threshold: float = 0.1) -> bool:
        """判断矩阵是否通过一致性检验"""
        _, cr = self.calculate_weights()
        return cr < cr_threshold


class FactorValueCalculator:
    """综合因子值计算器"""

    def __init__(self, weights: Dict[FactorTypeEnum, float]):
        self.weights = weights  # 因子权重字典

    def calculate_composite_score(
        self,
        standardized_values: Dict[FactorTypeEnum, float]
    ) -> float:
        """
        计算综合因子值（加权求和）
        综合得分 = Σ(标准化值 × 权重)
        """
        score = 0.0
        for factor_type, value in standardized_values.items():
            weight = self.weights.get(factor_type, 0.0)
            score += value * weight
        return score

    def calculate_all_scores(
        self,
        dept_names: List[str],
        standardized_factors: Dict[FactorTypeEnum, List[float]]
    ) -> Dict[str, float]:
        """计算所有科室的综合因子值"""
        scores = {}
        n_depts = len(dept_names)

        for i, dept_name in enumerate(dept_names):
            standardized_values = {}
            for factor_type, values in standardized_factors.items():
                if i < len(values):
                    standardized_values[factor_type] = values[i]

            scores[dept_name] = self.calculate_composite_score(standardized_values)

        return scores


def create_default_ahp_engine() -> Tuple[AhpWeightCalculator, Dict[FactorTypeEnum, float]]:
    """创建默认AHP引擎，返回计算器和权重字典"""
    factor_types = list(FactorTypeEnum)
    comparator = AhpPairwiseComparator(factor_types)
    calculator = AhpWeightCalculator(comparator.get_matrix())

    weights, cr = calculator.calculate_weights()

    # 构建权重字典
    weight_dict = {ft: weights[i] for i, ft in enumerate(factor_types)}

    logger.info(f"默认AHP权重：{weight_dict}")
    logger.info(f"一致性比率CR={cr:.4f}，{'通过' if cr < 0.1 else '未通过'}一致性检验")

    return calculator, weight_dict


def standardize_raw_factors(records: List) -> Dict[FactorTypeEnum, List[float]]:
    """
    将数据记录标准化为各因子向量

    假设records是包含以下属性的对象：
    - dept_name: str
    - bed_count: int (床位规模)
    - total_staff: int (人才结构基础)
    - outpatient_count, inpatient_count, surgery_count: int (工作强度)
    - risk_factor: float (风险系数)
    - turnover_count, total_staff: int (离职率)
    - night_shift_count: int (夜班频次)
    """
    # 提取各因子原始值
    dept_names = [r.dept_name for r in records]

    # 床位规模 - 用bed_count
    bed_values = [r.bed_count for r in records]

    # 人才结构 - 用主任+副主任占比
    talent_values = []
    for r in records:
        total = r.total_staff if r.total_staff > 0 else 1
        talent = (r.chief_count + r.associate_count) / total
        talent_values.append(talent)

    # 工作强度 - 门诊+住院+手术综合
    workload_values = []
    for r in records:
        workload = (r.outpatient_count + r.inpatient_count * 3 + r.surgery_count * 5) / 1000
        workload_values.append(workload)

    # 风险系数 - 直接使用
    risk_values = [r.risk_factor for r in records]

    # 离职率 - 离职人数/总人数
    turnover_values = []
    for r in records:
        total = r.total_staff if r.total_staff > 0 else 1
        turnover_values.append(r.turnover_count / total)

    # 夜班频次 - 直接使用
    night_shift_values = [r.night_shift_count for r in records]

    # 标准化
    result = {
        FactorTypeEnum.BED_SIZE: Standardizer.minmax_scale(bed_values),
        FactorTypeEnum.TALENT_STRUCTURE: Standardizer.minmax_scale(talent_values),
        FactorTypeEnum.WORKLOAD: Standardizer.minmax_scale(workload_values),
        FactorTypeEnum.RISK_FACTOR: Standardizer.minmax_scale(risk_values),
        FactorTypeEnum.TURNOVER_RATE: Standardizer.minmax_scale(turnover_values),
        FactorTypeEnum.NIGHT_SHIFT: Standardizer.minmax_scale(night_shift_values),
    }

    logger.info(f"标准化完成，共{len(dept_names)}个科室")
    return result