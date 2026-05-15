"""测试因子贡献解释生成器"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.engine.explanation_generator import ExplanationGenerator, FactorExplanation


def test_factor_explanation_creation():
    """测试 FactorExplanation 数据类创建"""
    exp = FactorExplanation(
        factor_name="workload",
        factor_display_name="工作强度",
        shapley_value=0.15,
        percentage=25.0,
        contribution_level="positive",
        explanation_text="【工作强度】贡献了 25.0%，是正向拉分的主要因子"
    )
    assert exp.factor_name == "workload"
    assert exp.shapley_value == 0.15
    assert exp.percentage == 25.0
    print("✓ FactorExplanation 数据类创建正常")


def test_explanation_generator_basic():
    """测试基本解释生成"""
    shapley_values = {
        "workload": 0.15,
        "bed_size": 0.12,
        "risk_factor": 0.08,
        "talent_structure": 0.05,
        "turnover_rate": -0.02,
        "night_shift": 0.02,
    }

    generator = ExplanationGenerator(shapley_values)
    explanations, summary = generator.generate(include_tips=False)

    assert len(explanations) == 6
    assert is_approx(generator.total_shapley, 0.40)

    # 验证排序（按 Shapley 值降序）
    assert explanations[0].factor_name == "workload"
    assert explanations[0].shapley_value == 0.15

    print("✓ 基本解释生成正常")
    print(f"  总 Shapley 值: {generator.total_shapley}")
    print(f"  因子数: {len(explanations)}")


def test_percentage_formatting():
    """测试百分比格式化"""
    generator = ExplanationGenerator({})

    assert generator.format_percentage(25.5678, 1) == "25.6%"
    assert generator.format_percentage(25.5678, 2) == "25.57%"
    assert generator.format_percentage(100.0, 0) == "100%"

    print("✓ 百分比格式化正常")


def test_contribution_level():
    """测试贡献等级判断"""
    generator = ExplanationGenerator({})

    # 大于 5% 为正向
    assert generator._get_contribution_level(0.1, 10.0) == "positive"
    # 小于 -5% 为负向
    assert generator._get_contribution_level(-0.1, -10.0) == "negative"
    # 绝对值小于 5% 为中性
    assert generator._get_contribution_level(0.02, 3.0) == "neutral"

    print("✓ 贡献等级判断正常")


def test_factor_display_name():
    """测试因子显示名称映射"""
    generator = ExplanationGenerator({})

    assert generator._get_factor_display_name("workload") == "工作强度"
    assert generator._get_factor_display_name("bed_size") == "床位规模"
    assert generator._get_factor_display_name("talent_structure") == "人才结构"
    # 测试大小写不敏感
    assert generator._get_factor_display_name("WORKLOAD") == "工作强度"
    # 未知因子返回原名
    assert generator._get_factor_display_name("unknown_factor") == "unknown_factor"

    print("✓ 因子显示名称映射正常")


def test_generate_with_tips():
    """测试包含整改建议的解释生成"""
    shapley_values = {
        "workload": 0.15,
        "bed_size": 0.12,
        "risk_factor": -0.05,
        "talent_structure": 0.03,
        "turnover_rate": -0.02,
        "night_shift": 0.01,
    }

    generator = ExplanationGenerator(shapley_values)
    explanations, full_text = generator.generate(include_tips=True)

    assert "优化建议" in full_text or "改善" in full_text
    assert "风险系数" in full_text  # 负向因子应该在建议中

    print("✓ 包含整改建议的解释生成正常")


def test_actionable_tips():
    """测试整改建议生成"""
    shapley_values = {
        "workload": 0.15,
        "risk_factor": -0.05,
        "turnover_rate": -0.02,
        "night_shift": 0.005,  # 降低以获得中性贡献
    }

    generator = ExplanationGenerator(shapley_values)
    explanations, _ = generator.generate(include_tips=False)
    tips = generator.get_actionable_tips(explanations)

    assert "重点改善" in tips or "优化建议" in tips
    assert "风险系数" in tips  # 负向因子

    print("✓ 整改建议生成正常")
    print(f"  建议内容:\n{tips}")


def test_comparison_text():
    """测试科室对比文本生成"""
    shapley_a = {
        "workload": 0.15,
        "bed_size": 0.12,
        "risk_factor": 0.08,
    }

    shapley_b = {
        "workload": 0.10,
        "bed_size": 0.14,
        "risk_factor": 0.06,
    }

    generator = ExplanationGenerator(shapley_a)
    comparison = generator.get_comparison_text(shapley_b, "急诊科", "骨科")

    assert "急诊科 vs 骨科" in comparison
    assert "工作强度" in comparison
    assert "床位规模" in comparison

    print("✓ 科室对比文本生成正常")
    print(f"  对比内容:\n{comparison}")


def test_to_dict():
    """测试字典格式输出"""
    shapley_values = {
        "workload": 0.15,
        "bed_size": 0.12,
    }

    generator = ExplanationGenerator(shapley_values)
    result = generator.to_dict()

    assert "explanations" in result
    assert "summary" in result
    assert "tips" in result
    assert len(result["explanations"]) == 2
    assert result["explanations"][0]["factor_name"] == "workload"

    print("✓ 字典格式输出正常")


def test_empty_shapley_values():
    """测试空 Shapley 值处理"""
    generator = ExplanationGenerator({})
    explanations, summary = generator.generate(include_tips=False)

    assert len(explanations) == 0
    assert generator.total_shapley == 0

    print("✓ 空 Shapley 值处理正常")


def test_single_factor():
    """测试单因子情况"""
    generator = ExplanationGenerator({"only_factor": 0.5})
    explanations, summary = generator.generate(include_tips=False)

    assert len(explanations) == 1
    assert is_approx(explanations[0].percentage, 100.0)
    assert is_approx(explanations[0].shapley_value, 0.5)

    print("✓ 单因子情况处理正常")


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])

from math import isclose

def is_approx(a, b, rel_tol=1e-9):
    return isclose(a, b, rel_tol=rel_tol)