"""AHP权重自动校准模块"""
import numpy as np
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional
from pathlib import Path
import yaml
import logging

from .factor_engine import FactorTypeEnum, AhpPairwiseComparator, AhpWeightCalculator

logger = logging.getLogger(__name__)


@dataclass
class PairwiseMatrix:
    """两两比较矩阵数据类"""
    factor_types: List[FactorTypeEnum]
    matrix: np.ndarray

    def to_dict(self) -> Dict:
        """转换为字典格式（便于JSON/YAML序列化）"""
        factor_names = [ft.value for ft in self.factor_types]
        return {
            "factors": factor_names,
            "matrix": self.matrix.tolist()
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "PairwiseMatrix":
        """从字典格式恢复"""
        factor_names = data["factors"]
        matrix = np.array(data["matrix"])
        factor_types = [FactorTypeEnum(name) for name in factor_names]
        return cls(factor_types, matrix)


class AhpCalibrator:
    """AHP权重校准器"""

    def __init__(self):
        self.factor_types = list(FactorTypeEnum)
        self._comparator: Optional[AhpPairwiseComparator] = None
        self._calculator: Optional[AhpWeightCalculator] = None
        self._weight_dict: Optional[Dict[FactorTypeEnum, float]] = None
        self._last_cr: float = 1.0

    def _create_default_comparator(self) -> AhpPairwiseComparator:
        """创建默认比较器（使用factor_engine中的默认矩阵）"""
        return AhpPairwiseComparator(self.factor_types)

    def get_default_matrix(self) -> PairwiseMatrix:
        """返回默认两两比较矩阵"""
        comparator = self._create_default_comparator()
        matrix = comparator.get_matrix()
        return PairwiseMatrix(self.factor_types, matrix)

    def load_from_yaml(self, yaml_path: str) -> PairwiseMatrix:
        """
        从YAML文件加载两两比较矩阵

        YAML格式示例：
        factors:
          - bed_size
          - talent_structure
          - workload
          - risk_factor
          - turnover_rate
          - night_shift
        matrix:
          - [1, 3, 5, 7, 9, 9]
          - [0.33, 1, 3, 5, 7, 9]
          - [0.2, 0.33, 1, 3, 5, 7]
          - [0.14, 0.2, 0.33, 1, 3, 5]
          - [0.11, 0.14, 0.2, 0.33, 1, 3]
          - [0.11, 0.11, 0.14, 0.2, 0.33, 1]
        """
        path = Path(yaml_path)
        if not path.exists():
            raise FileNotFoundError(f"YAML配置文件不存在: {yaml_path}")

        with open(path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        if "factors" not in data or "matrix" not in data:
            raise ValueError("YAML文件必须包含 'factors' 和 'matrix' 字段")

        # 解析因子类型
        factor_types = [FactorTypeEnum(name) for name in data["factors"]]

        # 解析矩阵
        matrix = np.array(data["matrix"], dtype=float)

        # 验证矩阵维度
        n = len(factor_types)
        if matrix.shape != (n, n):
            raise ValueError(f"矩阵维度 {matrix.shape} 与因子数量 {n} 不匹配")

        # 创建比较器并设置矩阵
        comparator = AhpPairwiseComparator(factor_types)
        for i in range(n):
            for j in range(n):
                if i != j:
                    comparator.set_comparison(i, j, matrix[i, j])

        self._comparator = comparator
        return PairwiseMatrix(factor_types, comparator.get_matrix())

    def save_to_yaml(self, yaml_path: str, pairwise_matrix: PairwiseMatrix = None) -> None:
        """
        将当前（或指定）的两两比较矩阵保存到YAML文件
        """
        if pairwise_matrix is None:
            if self._comparator is None:
                self._comparator = self._create_default_comparator()
            matrix = self._comparator.get_matrix()
            pm = PairwiseMatrix(self.factor_types, matrix)
        else:
            pm = pairwise_matrix

        data = pm.to_dict()

        # 确保目录存在
        path = Path(yaml_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False)

        logger.info(f"AHP矩阵已保存到: {yaml_path}")

    def validate_matrix(self, pairwise_matrix: PairwiseMatrix = None) -> Tuple[bool, float]:
        """
        验证矩阵一致性 CR < 0.1

        返回：(是否通过一致性检验, CR值)
        """
        if pairwise_matrix is None:
            if self._comparator is None:
                self._comparator = self._create_default_comparator()
            matrix = self._comparator.get_matrix()
            factor_types = self.factor_types
        else:
            matrix = pairwise_matrix.matrix
            factor_types = pairwise_matrix.factor_types

        calculator = AhpWeightCalculator(matrix)
        weights, cr = calculator.calculate_weights()

        is_valid = cr < 0.1
        self._last_cr = cr

        logger.info(f"矩阵一致性检验: CR={cr:.4f}, {'通过' if is_valid else '未通过'}")

        return is_valid, cr

    def get_weights(self, pairwise_matrix: PairwiseMatrix = None) -> Dict[FactorTypeEnum, float]:
        """
        计算并返回因子权重字典

        返回: {FactorTypeEnum: weight}
        """
        if pairwise_matrix is None:
            if self._comparator is None:
                self._comparator = self._create_default_comparator()
            matrix = self._comparator.get_matrix()
            factor_types = self.factor_types
        else:
            matrix = pairwise_matrix.matrix
            factor_types = pairwise_matrix.factor_types

        calculator = AhpWeightCalculator(matrix)
        weights, cr = calculator.calculate_weights()

        self._calculator = calculator
        self._last_cr = cr

        # 构建权重字典
        weight_dict = {ft: float(weights[i]) for i, ft in enumerate(factor_types)}
        self._weight_dict = weight_dict

        logger.info(f"AHP权重计算完成: {weight_dict}")
        logger.info(f"一致性比率 CR={cr:.4f}")

        return weight_dict

    def get_last_cr(self) -> float:
        """获取最近一次计算的CR值"""
        return self._last_cr

    def set_pairwise_comparison(self, i: int, j: int, value: float) -> None:
        """
        设置单个两两比较值

        参数:
            i: 因子索引（行）
            j: 因子索引（列）
            value: 比较值（i相对于j的重要性）
        """
        if self._comparator is None:
            self._comparator = self._create_default_comparator()

        self._comparator.set_comparison(i, j, value)
        logger.debug(f"设置比较: [{i},{j}] = {value}")


def create_default_ahp_calibrator() -> AhpCalibrator:
    """创建默认AHP校准器"""
    calibrator = AhpCalibrator()
    return calibrator


def create_calibrator_with_yaml(yaml_path: str) -> Tuple[AhpCalibrator, Dict[FactorTypeEnum, float]]:
    """
    从YAML文件创建AHP校准器并计算权重

    返回: (校准器实例, 权重字典)
    """
    calibrator = AhpCalibrator()
    calibrator.load_from_yaml(yaml_path)
    weights = calibrator.get_weights()
    return calibrator, weights


def save_default_config(config_dir: str = "config") -> str:
    """
    保存默认AHP配置到config/ahp_default.yaml

    返回: 配置文件路径
    """
    calibrator = AhpCalibrator()
    default_matrix = calibrator.get_default_matrix()

    config_path = Path(config_dir) / "ahp_default.yaml"
    config_path.parent.mkdir(parents=True, exist_ok=True)

    calibrator.save_to_yaml(str(config_path), default_matrix)

    return str(config_path)