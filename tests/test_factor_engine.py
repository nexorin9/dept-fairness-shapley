"""测试因子计算引擎"""
import pytest
import numpy as np
from src.engine.factor_engine import (
    FactorTypeEnum,
    Standardizer,
    AhpPairwiseComparator,
    AhpWeightCalculator,
    FactorValueCalculator,
    create_default_ahp_engine,
    standardize_raw_factors,
)


class TestStandardizer:
    """测试标准化器"""

    def test_minmax_scale_basic(self):
        values = [10, 20, 30, 40, 50]
        scaled = Standardizer.minmax_scale(values)
        assert len(scaled) == 5
        assert min(scaled) == 0.0
        assert max(scaled) == 1.0
        assert scaled[2] == 0.5  # 30 is midpoint

    def test_minmax_scale_single_value(self):
        values = [5]
        scaled = Standardizer.minmax_scale(values)
        assert scaled == [0.5]  # avoid division by zero

    def test_minmax_scale_empty(self):
        values = []
        scaled = Standardizer.minmax_scale(values)
        assert scaled == []


class TestAhpPairwiseComparator:
    """测试AHP两两比较矩阵"""

    def test_matrix_creation(self):
        factor_types = list(FactorTypeEnum)
        comparator = AhpPairwiseComparator(factor_types)
        matrix = comparator.get_matrix()

        assert matrix.shape == (6, 6)
        assert np.all(np.diag(matrix) == 1)  # 对角线为1

        # 检查互异性：a[i,j] * a[j,i] ≈ 1
        for i in range(6):
            for j in range(6):
                assert abs(matrix[i, j] * matrix[j, i] - 1) < 0.001

    def test_set_comparison(self):
        factor_types = list(FactorTypeEnum)
        comparator = AhpPairwiseComparator(factor_types)

        comparator.set_comparison(0, 1, 3)
        matrix = comparator.get_matrix()

        assert abs(matrix[0, 1] - 3) < 0.001
        assert abs(matrix[1, 0] - 1/3) < 0.001


class TestAhpWeightCalculator:
    """测试AHP权重计算器"""

    def test_weights_sum_to_one(self):
        factor_types = list(FactorTypeEnum)
        comparator = AhpPairwiseComparator(factor_types)
        matrix = comparator.get_matrix()

        calculator = AhpWeightCalculator(matrix)
        weights, cr = calculator.calculate_weights()

        assert abs(np.sum(weights) - 1) < 0.001
        assert cr < 0.1  # 默认矩阵应通过一致性检验

    def test_consistency_check(self):
        factor_types = list(FactorTypeEnum)
        comparator = AhpPairwiseComparator(factor_types)
        matrix = comparator.get_matrix()

        calculator = AhpWeightCalculator(matrix)
        is_consistent = calculator.is_consistent()

        assert is_consistent == True


class TestFactorValueCalculator:
    """测试综合因子值计算器"""

    def test_calculate_composite_score(self):
        weights = {
            FactorTypeEnum.BED_SIZE: 0.2,
            FactorTypeEnum.TALENT_STRUCTURE: 0.2,
            FactorTypeEnum.WORKLOAD: 0.2,
            FactorTypeEnum.RISK_FACTOR: 0.2,
            FactorTypeEnum.TURNOVER_RATE: 0.1,
            FactorTypeEnum.NIGHT_SHIFT: 0.1,
        }

        calc = FactorValueCalculator(weights)

        standardized_values = {
            FactorTypeEnum.BED_SIZE: 0.8,
            FactorTypeEnum.TALENT_STRUCTURE: 0.6,
            FactorTypeEnum.WORKLOAD: 0.4,
            FactorTypeEnum.RISK_FACTOR: 0.5,
            FactorTypeEnum.TURNOVER_RATE: 0.2,
            FactorTypeEnum.NIGHT_SHIFT: 0.3,
        }

        score = calc.calculate_composite_score(standardized_values)

        # 验证加权求和
        expected = (
            0.8 * 0.2 + 0.6 * 0.2 + 0.4 * 0.2 +
            0.5 * 0.2 + 0.2 * 0.1 + 0.3 * 0.1
        )
        assert abs(score - expected) < 0.001

    def test_calculate_all_scores(self):
        weights = {
            FactorTypeEnum.BED_SIZE: 0.2,
            FactorTypeEnum.TALENT_STRUCTURE: 0.2,
            FactorTypeEnum.WORKLOAD: 0.2,
            FactorTypeEnum.RISK_FACTOR: 0.2,
            FactorTypeEnum.TURNOVER_RATE: 0.1,
            FactorTypeEnum.NIGHT_SHIFT: 0.1,
        }

        calc = FactorValueCalculator(weights)

        dept_names = ["科室A", "科室B", "科室C"]
        standardized_factors = {
            FactorTypeEnum.BED_SIZE: [0.8, 0.5, 0.3],
            FactorTypeEnum.TALENT_STRUCTURE: [0.6, 0.7, 0.4],
            FactorTypeEnum.WORKLOAD: [0.4, 0.8, 0.5],
            FactorTypeEnum.RISK_FACTOR: [0.5, 0.3, 0.7],
            FactorTypeEnum.TURNOVER_RATE: [0.2, 0.4, 0.3],
            FactorTypeEnum.NIGHT_SHIFT: [0.3, 0.6, 0.9],
        }

        scores = calc.calculate_all_scores(dept_names, standardized_factors)

        assert len(scores) == 3
        assert "科室A" in scores
        assert "科室B" in scores
        assert "科室C" in scores


class TestCreateDefaultAhpEngine:
    """测试默认AHP引擎创建"""

    def test_default_engine(self):
        calculator, weight_dict = create_default_ahp_engine()

        assert calculator is not None
        assert len(weight_dict) == 6

        # 验证权重和为1
        total = sum(weight_dict.values())
        assert abs(total - 1) < 0.001

        # 验证每个因子都有权重
        for ft in FactorTypeEnum:
            assert ft in weight_dict


class MockRecord:
    """模拟数据记录"""
    def __init__(self, dept_name, bed_count, total_staff, chief_count,
                 associate_count, attending_count, resident_count,
                 outpatient_count, inpatient_count, surgery_count,
                 risk_factor, turnover_count, night_shift_count):
        self.dept_name = dept_name
        self.bed_count = bed_count
        self.total_staff = total_staff
        self.chief_count = chief_count
        self.associate_count = associate_count
        self.attending_count = attending_count
        self.resident_count = resident_count
        self.outpatient_count = outpatient_count
        self.inpatient_count = inpatient_count
        self.surgery_count = surgery_count
        self.risk_factor = risk_factor
        self.turnover_count = turnover_count
        self.night_shift_count = night_shift_count


def test_standardize_raw_factors():
    """测试原始因子标准化"""
    records = [
        MockRecord(
            dept_name="急诊科",
            bed_count=100,
            total_staff=50,
            chief_count=2,
            associate_count=5,
            attending_count=10,
            resident_count=15,
            outpatient_count=3000,
            inpatient_count=500,
            surgery_count=200,
            risk_factor=0.8,
            turnover_count=2,
            night_shift_count=15,
        ),
        MockRecord(
            dept_name="心内科",
            bed_count=80,
            total_staff=40,
            chief_count=1,
            associate_count=4,
            attending_count=8,
            resident_count=12,
            outpatient_count=2000,
            inpatient_count=400,
            surgery_count=150,
            risk_factor=0.6,
            turnover_count=1,
            night_shift_count=10,
        ),
    ]

    result = standardize_raw_factors(records)

    assert FactorTypeEnum.BED_SIZE in result
    assert FactorTypeEnum.TALENT_STRUCTURE in result
    assert FactorTypeEnum.WORKLOAD in result
    assert FactorTypeEnum.RISK_FACTOR in result
    assert FactorTypeEnum.TURNOVER_RATE in result
    assert FactorTypeEnum.NIGHT_SHIFT in result

    # 验证标准化后值在[0,1]范围内
    for factor_type, values in result.items():
        assert all(0 <= v <= 1 for v in values), f"{factor_type} values out of range"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])