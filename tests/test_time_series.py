"""时间序列引擎测试"""
import pytest
from src.engine.time_series_engine import (
    TimeSeriesEngine,
    TimeSeriesEntry,
    TrendResult,
    TrendDirection,
    format_time_series_summary,
)


class TestTimeSeriesEngine:
    """时间序列引擎测试"""

    def test_init(self):
        """测试初始化"""
        engine = TimeSeriesEngine()
        assert len(engine.periods) == 0
        assert engine._trend_cache is None

    def test_load_period(self):
        """测试加载单个时间段"""
        engine = TimeSeriesEngine()
        shapley_values = {
            "床位规模": 0.3,
            "人才结构": 0.25,
            "工作强度": 0.2,
            "风险系数": 0.15,
            "离职率": 0.05,
            "夜班频次": 0.05
        }
        engine.load_period("2024Q1", shapley_values, 0.8)

        assert "2024Q1" in engine.periods
        entry = engine.get_period("2024Q1")
        assert entry is not None
        assert entry.period == "2024Q1"
        assert entry.shapley_values["床位规模"] == 0.3
        assert entry.total_score == 0.8

    def test_load_multiple_periods(self):
        """测试加载多个时间段"""
        engine = TimeSeriesEngine()

        # Q1数据
        engine.load_period("2024Q1", {"床位规模": 0.3, "人才结构": 0.25}, 0.8)
        # Q2数据
        engine.load_period("2024Q2", {"床位规模": 0.35, "人才结构": 0.22}, 0.85)

        assert len(engine.periods) == 2
        assert "2024Q1" in engine.periods
        assert "2024Q2" in engine.periods

    def test_get_available_periods(self):
        """测试获取可用时间段列表"""
        engine = TimeSeriesEngine()
        engine.load_period("2024Q1", {"因子A": 0.5}, 0.8)
        engine.load_period("2024Q2", {"因子A": 0.6}, 0.9)

        periods = engine.get_available_periods()
        assert len(periods) == 2
        assert "2024Q1" in periods
        assert "2024Q2" in periods

    def test_compare_two_periods(self):
        """测试对比两个时间段"""
        engine = TimeSeriesEngine()

        shapley_q1 = {
            "床位规模": 0.30,
            "人才结构": 0.25,
            "工作强度": 0.20,
            "风险系数": 0.15,
            "离职率": 0.05,
            "夜班频次": 0.05
        }
        shapley_q2 = {
            "床位规模": 0.35,  # 上升
            "人才结构": 0.22,  # 下降
            "工作强度": 0.20,  # 稳定
            "风险系数": 0.13,  # 下降
            "离职率": 0.05,    # 稳定
            "夜班频次": 0.05   # 稳定
        }

        engine.load_period("2024Q1", shapley_q1, 0.8)
        engine.load_period("2024Q2", shapley_q2, 0.85)

        trends = engine.compare("2024Q1", "2024Q2")

        assert len(trends) == 6

        # 验证床位规模上升
        bed_trend = next(t for t in trends if t.factor_name == "床位规模")
        assert bed_trend.direction == TrendDirection.UP
        assert bed_trend.change == pytest.approx(0.05, abs=0.001)
        assert bed_trend.change_pct > 0

        # 验证人才结构下降
        talent_trend = next(t for t in trends if t.factor_name == "人才结构")
        assert talent_trend.direction == TrendDirection.DOWN
        assert talent_trend.change == pytest.approx(-0.03, abs=0.001)

        # 验证工作强度稳定
        workload_trend = next(t for t in trends if t.factor_name == "工作强度")
        assert workload_trend.direction == TrendDirection.STABLE
        assert abs(workload_trend.change) < 0.01

    def test_compare_nonexistent_period(self):
        """测试对比不存在的时间段"""
        engine = TimeSeriesEngine()
        engine.load_period("2024Q1", {"因子A": 0.5}, 0.8)

        with pytest.raises(ValueError) as excinfo:
            engine.compare("2024Q1", "2024Q3")
        assert "2024Q3" in str(excinfo.value)

    def test_get_trend_single_factor(self):
        """测试获取单个因子的趋势"""
        engine = TimeSeriesEngine()
        engine.load_period("2024Q1", {"床位规模": 0.3, "人才结构": 0.25}, 0.8)
        engine.load_period("2024Q2", {"床位规模": 0.35, "人才结构": 0.22}, 0.85)

        trend = engine.get_trend("床位规模")
        assert trend is not None
        assert trend.direction == TrendDirection.UP
        assert trend.change > 0

    def test_get_all_trends(self):
        """测试获取所有因子趋势"""
        engine = TimeSeriesEngine()
        engine.load_period("2024Q1", {"床位规模": 0.3, "人才结构": 0.25}, 0.8)
        engine.load_period("2024Q2", {"床位规模": 0.35, "人才结构": 0.22}, 0.85)

        trends = engine.get_all_trends()
        assert len(trends) == 2

        # 验证按变化量降序排列
        changes = [abs(t.change) for t in trends]
        assert changes == sorted(changes, reverse=True)

    def test_format_trend_chart_ascii(self):
        """测试生成 ASCII 趋势图"""
        engine = TimeSeriesEngine()
        trends = [
            TrendResult(
                factor_name="床位规模",
                direction=TrendDirection.UP,
                change=0.05,
                change_pct=16.7,
                period1_value=0.3,
                period2_value=0.35
            ),
            TrendResult(
                factor_name="人才结构",
                direction=TrendDirection.DOWN,
                change=-0.03,
                change_pct=-12.0,
                period1_value=0.25,
                period2_value=0.22
            ),
            TrendResult(
                factor_name="工作强度",
                direction=TrendDirection.STABLE,
                change=0.0,
                change_pct=0.0,
                period1_value=0.2,
                period2_value=0.2
            ),
        ]

        chart = engine.format_trend_chart_ascii(trends)

        assert "Shapley 值趋势分析" in chart
        assert "床位规模" in chart
        assert "人才结构" in chart
        assert "工作强度" in chart
        assert "▲" in chart or "▼" in chart
        assert "图例" in chart

    def test_format_time_series_summary(self):
        """测试格式化时间段对比摘要"""
        engine = TimeSeriesEngine()
        engine.load_period("2024Q1", {"床位规模": 0.3, "人才结构": 0.25}, 0.8)
        engine.load_period("2024Q2", {"床位规模": 0.35, "人才结构": 0.22}, 0.85)

        summary = format_time_series_summary(engine, "2024Q1", "2024Q2")

        assert "2024Q1" in summary
        assert "2024Q2" in summary
        assert "上升因子" in summary or "下降因子" in summary

    def test_load_from_results(self):
        """测试从结果字典批量加载"""
        engine = TimeSeriesEngine()
        results = {
            "2024Q1": {"shapley_values": {"床位规模": 0.3}, "total_score": 0.8},
            "2024Q2": {"shapley_values": {"床位规模": 0.35}, "total_score": 0.85},
        }

        engine.load_from_results(results)

        assert len(engine.periods) == 2
        assert "2024Q1" in engine.periods
        assert "2024Q2" in engine.periods

    def test_insufficient_data_for_trend(self):
        """测试数据不足时无法计算趋势"""
        engine = TimeSeriesEngine()
        engine.load_period("2024Q1", {"床位规模": 0.3}, 0.8)

        # 只有一个时间段，无法计算趋势
        trends = engine.get_all_trends()
        assert len(trends) == 0

        trend = engine.get_trend("床位规模")
        assert trend is None

    def test_empty_engine(self):
        """测试空引擎"""
        engine = TimeSeriesEngine()

        periods = engine.get_available_periods()
        assert len(periods) == 0

        with pytest.raises(ValueError):
            engine.compare("2024Q1", "2024Q2")

    def test_compare_with_missing_factor(self):
        """测试对比时某个因子只在一个时间段存在"""
        engine = TimeSeriesEngine()
        engine.load_period("2024Q1", {"因子A": 0.5, "因子B": 0.3}, 0.8)
        engine.load_period("2024Q2", {"因子A": 0.6}, 0.85)  # 因子B缺失

        trends = engine.compare("2024Q1", "2024Q2")

        # 因子A应该有趋势
        factor_a_trend = next(t for t in trends if t.factor_name == "因子A")
        assert factor_a_trend.change == pytest.approx(0.1, abs=0.001)

        # 因子B应该出现（从0变到0）
        factor_b_trend = next(t for t in trends if t.factor_name == "因子B")
        assert factor_b_trend.change == pytest.approx(-0.3, abs=0.001)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])