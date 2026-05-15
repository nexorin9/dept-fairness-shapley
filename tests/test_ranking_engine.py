"""测试排名引擎"""
import pytest
from src.engine.ranking_engine import (
    RankingEngine,
    RankingEntry,
    format_ranking_table,
    format_comparison_table
)


def create_mock_dept_results():
    """创建模拟科室结果数据"""
    return {
        "急诊科": {
            "dept_name": "急诊科",
            "shapley_values": {
                "bed_size": 0.25,
                "talent_structure": 0.15,
                "workload": 0.30,
                "risk_factor": 0.12,
                "turnover_rate": 0.08,
                "night_shift": 0.10
            },
            "contributions": {
                "bed_size": {"absolute": 0.25, "percentage": 25.0},
                "talent_structure": {"absolute": 0.15, "percentage": 15.0},
                "workload": {"absolute": 0.30, "percentage": 30.0},
                "risk_factor": {"absolute": 0.12, "percentage": 12.0},
                "turnover_rate": {"absolute": 0.08, "percentage": 8.0},
                "night_shift": {"absolute": 0.10, "percentage": 10.0}
            },
            "total_score": 0.50,
            "fairness_gap": 0.05
        },
        "心内科": {
            "dept_name": "心内科",
            "shapley_values": {
                "bed_size": 0.20,
                "talent_structure": 0.22,
                "workload": 0.18,
                "risk_factor": 0.20,
                "turnover_rate": 0.10,
                "night_shift": 0.10
            },
            "contributions": {
                "bed_size": {"absolute": 0.20, "percentage": 20.0},
                "talent_structure": {"absolute": 0.22, "percentage": 22.0},
                "workload": {"absolute": 0.18, "percentage": 18.0},
                "risk_factor": {"absolute": 0.20, "percentage": 20.0},
                "turnover_rate": {"absolute": 0.10, "percentage": 10.0},
                "night_shift": {"absolute": 0.10, "percentage": 10.0}
            },
            "total_score": 0.45,
            "fairness_gap": 0.0
        },
        "骨科": {
            "dept_name": "骨科",
            "shapley_values": {
                "bed_size": 0.30,
                "talent_structure": 0.18,
                "workload": 0.22,
                "risk_factor": 0.15,
                "turnover_rate": 0.07,
                "night_shift": 0.08
            },
            "contributions": {
                "bed_size": {"absolute": 0.30, "percentage": 30.0},
                "talent_structure": {"absolute": 0.18, "percentage": 18.0},
                "workload": {"absolute": 0.22, "percentage": 22.0},
                "risk_factor": {"absolute": 0.15, "percentage": 15.0},
                "turnover_rate": {"absolute": 0.07, "percentage": 7.0},
                "night_shift": {"absolute": 0.08, "percentage": 8.0}
            },
            "total_score": 0.55,
            "fairness_gap": 0.10
        },
        "神经内科": {
            "dept_name": "神经内科",
            "shapley_values": {
                "bed_size": 0.15,
                "talent_structure": 0.25,
                "workload": 0.20,
                "risk_factor": 0.18,
                "turnover_rate": 0.12,
                "night_shift": 0.10
            },
            "contributions": {
                "bed_size": {"absolute": 0.15, "percentage": 15.0},
                "talent_structure": {"absolute": 0.25, "percentage": 25.0},
                "workload": {"absolute": 0.20, "percentage": 20.0},
                "risk_factor": {"absolute": 0.18, "percentage": 18.0},
                "turnover_rate": {"absolute": 0.12, "percentage": 12.0},
                "night_shift": {"absolute": 0.10, "percentage": 10.0}
            },
            "total_score": 0.42,
            "fairness_gap": -0.03
        }
    }


class TestRankingEngine:
    """测试 RankingEngine 类"""

    def test_init(self):
        """测试初始化"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)
        assert engine.dept_names == ["急诊科", "心内科", "骨科", "神经内科"]

    def test_compute(self):
        """测试排名计算"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)
        rankings = engine.compute()

        # 应该有 4个科室 × 6个因子 = 24 条记录
        assert len(rankings) == 24

        # 验证 RankingEntry 属性
        for entry in rankings:
            assert isinstance(entry, RankingEntry)
            assert entry.dept_name in results.keys()
            assert entry.rank >= 1
            assert 0 <= entry.percentage <= 100

    def test_compute_single_factor(self):
        """测试单因子排名计算"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)

        # 获取 bed_size 因子的排名
        bed_rankings = engine.get_factor_rankings("bed_size")
        assert len(bed_rankings) == 4

        # 骨科床位 Shapley 值最高(0.30)，应该排名第一
        bed_ranking_sorted = sorted(bed_rankings, key=lambda x: x.rank)
        assert bed_ranking_sorted[0].dept_name == "骨科"
        assert bed_ranking_sorted[0].shapley_value == 0.30

    def test_get_rankings_for_dept(self):
        """测试获取指定科室的排名"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)

        rankings = engine.get_rankings_for_dept("急诊科")
        assert len(rankings) == 6  # 6个因子

        # 验证所有条目的科室名都是急诊科
        for entry in rankings:
            assert entry.dept_name == "急诊科"

    def test_get_benchmark_single_factor(self):
        """测试获取单因子标杆科室"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)

        # bed_size 标杆应该是骨科
        benchmark = engine.get_benchmark("bed_size")
        assert benchmark == "骨科"

        # workload 标杆应该是急诊科
        benchmark = engine.get_benchmark("workload")
        assert benchmark == "急诊科"

    def test_get_benchmark_overall(self):
        """测试综合标杆科室"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)

        benchmark = engine.get_benchmark()
        # 综合排名最好的科室
        assert benchmark in results.keys()

    def test_get_gap(self):
        """测试差距计算"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)

        # 急诊科 vs 标杆的差距
        gap_info = engine.get_gap("急诊科")

        assert "dept_name" in gap_info
        assert "benchmark" in gap_info
        assert "gaps" in gap_info

        # 验证 gaps 结构
        gaps = gap_info["gaps"]
        for factor, data in gaps.items():
            assert "dept_value" in data
            assert "benchmark_value" in data
            assert "gap" in data

    def test_get_gap_same_dept(self):
        """测试同科室差距为0"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)

        # 获取标杆科室
        benchmark = engine.get_benchmark()
        gap_info = engine.get_gap(benchmark)

        assert gap_info["is_benchmark"] == True
        assert gap_info["gap"] == 0.0

    def test_get_potential(self):
        """测试潜力评估"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)

        # 评估神经内科的潜力
        potential = engine.get_potential("神经内科")

        assert "dept_name" in potential
        assert "is_benchmark" in potential
        assert "potential_score" in potential
        assert "improvement_areas" in potential

        # 如果不是标杆，应该有改进领域
        if not potential["is_benchmark"]:
            assert len(potential["improvement_areas"]) > 0

    def test_get_overall_ranking(self):
        """测试综合排名"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)

        rankings = engine.get_overall_ranking()

        assert len(rankings) == 4

        # 验证格式：[(科室名, 综合分, 平均排名), ...]
        for dept_name, score, avg_rank in rankings:
            assert dept_name in results.keys()
            assert isinstance(score, float)
            assert isinstance(avg_rank, float)
            assert avg_rank >= 1

        # 排名应该按平均排名升序（最好的在前）
        avg_ranks = [r[2] for r in rankings]
        assert avg_ranks == sorted(avg_ranks)


class TestFormatRankingTable:
    """测试排名表格式化"""

    def test_format_ranking_table(self):
        """测试格式化排名表"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)
        rankings = engine.get_factor_rankings("bed_size")

        table = format_ranking_table(rankings, "bed_size")

        assert "bed_size" in table
        assert "排名" in table
        assert "科室名称" in table
        assert "Shapley值" in table

    def test_format_ranking_table_top_n(self):
        """测试限制显示前N名"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)
        rankings = engine.get_factor_rankings("bed_size")

        table = format_ranking_table(rankings, top_n=2)
        lines = table.split("\n")

        # 应该只有表头 + 2条数据 + 分隔线
        data_lines = [l for l in lines if l and not l.startswith("-") and "排名" not in l]
        assert len(data_lines) == 2


class TestFormatComparisonTable:
    """测试对比表格式化"""

    def test_format_comparison_table(self):
        """测试格式化对比表"""
        results = create_mock_dept_results()
        engine = RankingEngine(results)

        gap_info = engine.get_gap("急诊科")
        table = format_comparison_table("急诊科", "骨科", gap_info)

        assert "急诊科 vs 骨科" in table
        assert "bed_size" in table or "talent_structure" in table


class TestRankingEdgeCases:
    """边界情况测试"""

    def test_empty_results(self):
        """测试空数据"""
        engine = RankingEngine({})
        rankings = engine.compute()
        assert rankings == []

        benchmark = engine.get_benchmark()
        assert benchmark == ""

    def test_single_dept(self):
        """测试单科室"""
        single_result = {
            "急诊科": create_mock_dept_results()["急诊科"]
        }
        engine = RankingEngine(single_result)

        rankings = engine.get_factor_rankings("bed_size")
        assert len(rankings) == 1
        assert rankings[0].rank == 1

        # 单科室应该是标杆
        gap_info = engine.get_gap("急诊科")
        assert gap_info["is_benchmark"] == True