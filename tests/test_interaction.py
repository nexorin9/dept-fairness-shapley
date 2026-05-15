"""交互效应引擎测试"""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from engine.interaction_engine import (
    InteractionEngine,
    InteractionIndex,
    KOrderInteraction,
    compute_interaction_report,
    format_interaction_matrix,
)


class TestInteractionEngine:
    """交互引擎测试"""

    def test_pairwise_interaction(self):
        """测试两两交互指数计算"""
        factor_names = ["床位", "人才", "强度", "风险", "离职", "夜班"]
        factor_values = [0.8, 0.6, 0.7, 0.5, 0.3, 0.4]

        engine = InteractionEngine(factor_names, factor_values)
        results = engine.compute_pairwise()

        assert len(results) == 15  # C(6,2) = 15
        assert all(isinstance(r, InteractionIndex) for r in results)

        # 检查数据结构
        for idx in results:
            assert idx.factor1 in factor_names
            assert idx.factor2 in factor_names
            assert idx.significance in ("high", "medium", "low")
            assert isinstance(idx.raw_interaction, float)

    def test_pairwise_interaction_values(self):
        """测试两两交互指数的数值"""
        # 使用固定值便于验证
        factor_names = ["A", "B"]
        factor_values = [1.0, 1.0]

        engine = InteractionEngine(factor_names, factor_values)
        results = engine.compute_pairwise()

        assert len(results) == 1
        result = results[0]
        assert result.factor1 == "A"
        assert result.factor2 == "B"

    def test_k_order_interaction(self):
        """测试k阶交互效应计算"""
        factor_names = ["床位", "人才", "强度"]
        factor_values = [0.8, 0.6, 0.7]

        engine = InteractionEngine(factor_names, factor_values)
        results = engine.compute_all()

        # 应该有 C(3,2)=3 个2阶 + C(3,3)=1 个3阶 = 4个
        assert len(results) >= 4

        orders = [r.order for r in results]
        assert 2 in orders
        assert 3 in orders

    def test_significant_pairs(self):
        """测试显著性因子对筛选"""
        factor_names = ["床位", "人才", "强度", "风险", "离职", "夜班"]
        factor_values = [0.8, 0.6, 0.7, 0.5, 0.3, 0.4]

        engine = InteractionEngine(factor_names, factor_values)

        # 阈值 0.05
        significant = engine.get_significant_pairs(threshold=0.05)
        assert isinstance(significant, list)

        # 阈值 0.5（很高，应该很少）
        high_threshold = engine.get_significant_pairs(threshold=0.5)
        assert len(high_threshold) <= len(significant)

    def test_most_interactive_factors(self):
        """测试交互性最强的因子"""
        factor_names = ["床位", "人才", "强度", "风险", "离职", "夜班"]
        factor_values = [0.8, 0.6, 0.7, 0.5, 0.3, 0.4]

        engine = InteractionEngine(factor_names, factor_values)
        most = engine.get_most_interactive_factors(top_n=3)

        assert len(most) <= 3
        assert all(isinstance(f, str) for f, _ in most)
        assert all(isinstance(s, float) for _, s in most)

    def test_format_interaction_matrix(self):
        """测试交互矩阵格式化"""
        factor_names = ["床位", "人才", "强度"]
        factor_values = [0.8, 0.6, 0.7]

        engine = InteractionEngine(factor_names, factor_values)
        pairwise = engine.compute_pairwise()

        matrix_str = format_interaction_matrix(pairwise, factor_names)

        assert isinstance(matrix_str, str)
        assert len(matrix_str) > 0
        # 检查包含因子名
        assert "床位" in matrix_str
        assert "人才" in matrix_str

    def test_compute_interaction_report(self):
        """测试交互效应报告生成"""
        factor_names = ["床位", "人才", "强度", "风险", "离职", "夜班"]
        factor_values = [0.8, 0.6, 0.7, 0.5, 0.3, 0.4]

        report = compute_interaction_report(factor_names, factor_values, top_pairs=3)

        assert "factor_names" in report
        assert "pairwise_interactions" in report
        assert "significant_pairs" in report
        assert "most_interactive_factors" in report
        assert "matrix" in report

        assert report["factor_names"] == factor_names
        assert len(report["pairwise_interactions"]) == 15
        assert len(report["significant_pairs"]) <= 3

    def test_empty_coalition(self):
        """测试空联盟"""
        factor_names = ["床位", "人才"]
        factor_values = [0.5, 0.5]

        engine = InteractionEngine(factor_names, factor_values)
        value = engine._value(())

        assert value == 0.0

    def test_single_factor_coalition(self):
        """测试单因子联盟"""
        factor_names = ["床位", "人才"]
        factor_values = [0.8, 0.4]

        engine = InteractionEngine(factor_names, factor_values)

        # v({0}) = 0.8 * 0.5 = 0.4 (discount = 1/2)
        v_0 = engine._value((0,))
        assert 0.3 < v_0 < 0.5

        # v({1}) = 0.4 * 0.5 = 0.2
        v_1 = engine._value((1,))
        assert 0.1 < v_1 < 0.3

    def test_high_significance_threshold(self):
        """测试高阈值筛选"""
        factor_names = ["A", "B", "C", "D", "E", "F"]
        factor_values = [0.9, 0.9, 0.9, 0.9, 0.9, 0.9]

        engine = InteractionEngine(factor_names, factor_values)

        # 极高阈值筛选，只保留 abs >= 0.99 的
        significant = engine.get_significant_pairs(threshold=0.99)
        # 所有 abs(interaction_value) 都应该是 >= 0.99
        assert all(abs(idx.interaction_value) >= 0.99 for idx in significant)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])