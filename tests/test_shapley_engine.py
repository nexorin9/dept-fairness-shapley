"""测试 Shapley 值引擎"""
import pytest
import numpy as np
from src.engine.shapley_engine import (
    PerformanceGame,
    ShapleyValueCalculator,
    ShapleyValueSamplingCalculator,
    calculate_shapley_values,
    get_contribution_report,
    get_fairness_gap,
    get_shapley_vector,
    analyze_dept_shapley,
)


class TestPerformanceGame:
    """测试绩效博弈模型"""

    def test_game_initialization(self):
        """测试博弈模型初始化"""
        factor_names = ["床位规模", "人才结构", "工作强度"]
        factor_values = [0.8, 0.6, 0.4]

        game = PerformanceGame(factor_names, factor_values)

        assert game.n == 3
        assert game.factor_names == factor_names
        assert game.factor_values == factor_values

    def test_empty_coalition_value(self):
        """测试空联盟值"""
        game = PerformanceGame(["A", "B", "C"], [0.5, 0.6, 0.7])
        assert game.value(()) == 0.0

    def test_single_factor_coalition(self):
        """测试单因子联盟"""
        game = PerformanceGame(["A", "B", "C"], [0.5, 0.6, 0.7])
        value = game.value((0,))
        assert 0 <= value <= 1

    def test_full_coalition_value(self):
        """测试完整联盟值"""
        game = PerformanceGame(["A", "B", "C"], [0.5, 0.6, 0.7])
        value = game.value((0, 1, 2))
        assert value >= 0  # 值应该非负
        # 完整联盟值可能是大于1的，因为有折扣因子

    def test_value_cache(self):
        """测试值缓存"""
        game = PerformanceGame(["A", "B", "C"], [0.5, 0.6, 0.7])
        v1 = game.value((0, 1))
        v2 = game.value((0, 1))
        assert v1 == v2
        assert (0, 1) in game._value_cache


class TestShapleyValueCalculator:
    """测试精确 Shapley 值计算器"""

    def test_shapley_sum_property(self):
        """测试 Shapley 值的效率公理：所有 Shapley 值之和等于联盟值"""
        factor_names = ["A", "B", "C"]
        factor_values = [0.5, 0.6, 0.7]

        game = PerformanceGame(factor_names, factor_values)
        calculator = ShapleyValueCalculator(game)
        shapley_values = calculator.calculate()

        # 所有 Shapley 值之和应该等于完整联盟的值
        total_shapley = sum(shapley_values.values())
        full_coalition_value = game.value(tuple(range(len(factor_names))))

        assert abs(total_shapley - full_coalition_value) < 0.01

    def test_shapley_symmetry(self):
        """测试对称性：相同值的因子应该有相同的 Shapley 值"""
        factor_names = ["A", "B"]
        factor_values = [0.5, 0.5]  # 相同值

        game = PerformanceGame(factor_names, factor_values)
        calculator = ShapleyValueCalculator(game)
        shapley_values = calculator.calculate()

        assert abs(shapley_values["A"] - shapley_values["B"]) < 0.01

    def test_shapley_zeros(self):
        """测试零值因子：值为 0 的因子 Shapley 值应较小"""
        factor_names = ["A", "B", "C"]
        factor_values = [0.0, 0.5, 0.7]

        game = PerformanceGame(factor_names, factor_values)
        calculator = ShapleyValueCalculator(game)
        shapley_values = calculator.calculate()

        # 零值因子的 Shapley 值应明显小于非零因子
        assert shapley_values["A"] < shapley_values["B"]
        assert shapley_values["A"] < shapley_values["C"]


class TestShapleyValueSamplingCalculator:
    """测试 Monte Carlo 采样 Shapley 值计算器"""

    def test_sampling_convergence(self):
        """测试采样收敛性"""
        factor_names = ["A", "B", "C", "D"]
        factor_values = [0.3, 0.5, 0.7, 0.9]

        game = PerformanceGame(factor_names, factor_values)
        calculator = ShapleyValueSamplingCalculator(game, n_samples=5000)
        shapley_values = calculator.calculate()

        # 检查所有值都在合理范围内
        for name, value in shapley_values.items():
            assert 0 <= value <= 1

    def test_sampling_sum_property(self):
        """测试采样 Shapley 值的效率公理"""
        factor_names = ["A", "B", "C"]
        factor_values = [0.4, 0.6, 0.8]

        game = PerformanceGame(factor_names, factor_values)
        calculator = ShapleyValueSamplingCalculator(game, n_samples=5000)
        shapley_values = calculator.calculate()

        total_shapley = sum(shapley_values.values())
        full_coalition_value = game.value(tuple(range(len(factor_names))))

        # 由于是近似，允许多少误差
        assert abs(total_shapley - full_coalition_value) < 0.1


class TestCalculateShapleyValues:
    """测试主函数"""

    def test_calculate_auto_enum(self):
        """测试小于10因子时自动使用枚举法"""
        factor_names = ["A", "B", "C"]
        factor_values = [0.3, 0.5, 0.7]

        result = calculate_shapley_values(factor_names, factor_values, use_sampling=False)
        assert len(result) == 3

    def test_calculate_sampling(self):
        """测试强制使用采样法"""
        factor_names = ["A", "B", "C"]
        factor_values = [0.3, 0.5, 0.7]

        result = calculate_shapley_values(factor_names, factor_values, use_sampling=True, n_samples=5000)
        assert len(result) == 3


class TestContributionReport:
    """测试贡献报告生成"""

    def test_contribution_report(self):
        """测试贡献报告"""
        shapley_values = {"A": 0.3, "B": 0.5, "C": 0.2}
        total_score = 1.0

        contributions = get_contribution_report(shapley_values, total_score)

        assert "A" in contributions
        assert "B" in contributions
        assert "C" in contributions

        # 检查百分比总和为 100
        total_percentage = sum(v[1] for v in contributions.values())
        assert abs(total_percentage - 100) < 0.01


class TestFairnessGap:
    """测试公平差距计算"""

    def test_fairness_gap_positive(self):
        """测试正向差距（被低估）"""
        gap = get_fairness_gap(0.8, 0.5)
        assert gap == pytest.approx(0.3)

    def test_fairness_gap_negative(self):
        """测试负向差距（被高估）"""
        gap = get_fairness_gap(0.4, 0.7)
        assert gap == pytest.approx(-0.3)


class TestAnalyzeDeptShapley:
    """测试科室 Shapley 分析"""

    def test_analyze_dept_shapley(self):
        """测试完整分析流程"""
        factor_names = ["床位规模", "人才结构", "工作强度", "风险系数", "离职率", "夜班频次"]
        factor_values = [0.8, 0.6, 0.7, 0.5, 0.3, 0.4]

        result = analyze_dept_shapley("急诊科", factor_names, factor_values)

        assert result.dept_name == "急诊科"
        assert len(result.factor_names) == 6
        assert len(result.shapley_values) == 6
        assert abs(result.total_score - 0.55) < 0.01

    def test_analyze_dept_shapley_with_sampling(self):
        """测试使用采样模式的分析"""
        factor_names = ["A", "B", "C", "D", "E", "F", "G", "H"]
        factor_values = [0.3, 0.5, 0.7, 0.9, 0.2, 0.4, 0.6, 0.8]

        result = analyze_dept_shapley("测试科室", factor_names, factor_values, use_sampling=True, n_samples=3000)

        assert result.dept_name == "测试科室"
        assert result.use_sampling == True
        assert len(result.shapley_values) == 8


class TestShapleyVector:
    """测试 Shapley 向量"""

    def test_shapley_vector_sorted(self):
        """测试 Shapley 向量按名称排序"""
        shapley_values = {"C": 0.3, "A": 0.5, "B": 0.2}
        vector = get_shapley_vector(shapley_values)

        assert len(vector) == 3
        # 应该是排序后的值 [A, B, C] = [0.5, 0.2, 0.3]
        expected = np.array([0.5, 0.2, 0.3])
        np.testing.assert_array_almost_equal(vector, expected)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])