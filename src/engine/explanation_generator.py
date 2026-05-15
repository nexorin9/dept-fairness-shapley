"""因子贡献解释生成器 - 生成中文解释文本"""
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class FactorExplanation:
    """单个因子的解释"""
    factor_name: str
    factor_display_name: str
    shapley_value: float
    percentage: float
    contribution_level: str  # "positive", "negative", "neutral"
    explanation_text: str     # 完整解释文本


class ExplanationGenerator:
    """Shapley 值中文解释生成器"""

    # 因子显示名称映射
    FACTOR_DISPLAY_NAMES = {
        "bed_size": "床位规模",
        "talent_structure": "人才结构",
        "workload": "工作强度",
        "risk_factor": "风险系数",
        "turnover_rate": "离职率",
        "night_shift": "夜班频次",
    }

    # 因子单位映射
    FACTOR_UNITS = {
        "bed_size": "张",
        "talent_structure": "%",
        "workload": "单位",
        "risk_factor": "",
        "turnover_rate": "%",
        "night_shift": "次",
    }

    def __init__(self, shapley_values: Dict[str, float]):
        """
        初始化解释生成器
        :param shapley_values: 因子名称 -> Shapley 值 字典
        """
        self.shapley_values = shapley_values
        self.total_shapley = sum(shapley_values.values()) if shapley_values else 0

    def format_percentage(self, value: float, decimals: int = 1) -> str:
        """
        格式化百分比
        :param value: 原始值（0-100）
        :param decimals: 小数位数
        :return: 格式化后的百分比字符串
        """
        return f"{value:.{decimals}f}%"

    def _get_contribution_level(self, shapley_value: float, percentage: float) -> str:
        """
        判断贡献等级
        :param shapley_value: Shapley 值
        :param percentage: 百分比
        :return: "positive", "negative", "neutral"
        """
        if abs(percentage) < 5:
            return "neutral"
        elif shapley_value > 0:
            return "positive"
        else:
            return "negative"

    def _get_factor_display_name(self, factor_key: str) -> str:
        """获取因子的中文显示名称"""
        # 尝试直接匹配
        if factor_key in self.FACTOR_DISPLAY_NAMES:
            return self.FACTOR_DISPLAY_NAMES[factor_key]
        # 尝试匹配枚举名
        key_lower = factor_key.lower()
        for k, v in self.FACTOR_DISPLAY_NAMES.items():
            if k in key_lower or key_lower in k:
                return v
        return factor_key

    def generate(self, include_tips: bool = True) -> Tuple[List[FactorExplanation], str]:
        """
        生成所有因子的解释
        :param include_tips: 是否包含整改建议
        :return: (因子解释列表, 汇总文本)
        """
        explanations = []
        sorted_factors = sorted(
            self.shapley_values.items(),
            key=lambda x: x[1],
            reverse=True
        )

        for factor_key, shapley_value in sorted_factors:
            percentage = (shapley_value / self.total_shapley * 100) if self.total_shapley != 0 else 0
            contribution_level = self._get_contribution_level(shapley_value, percentage)
            display_name = self._get_factor_display_name(factor_key)

            # 生成解释文本
            if contribution_level == "positive":
                if shapley_value > 0:
                    explanation = f"【{display_name}】贡献了 {self.format_percentage(abs(percentage))}，是正向拉分的主要因子"
                else:
                    explanation = f"【{display_name}】贡献了 {self.format_percentage(abs(percentage))}，是负向拉分的主要因子"
            elif contribution_level == "negative":
                explanation = f"【{display_name}】拉低了 {self.format_percentage(abs(percentage))}，对绩效有负面影响"
            else:
                explanation = f"【{display_name}】贡献了 {self.format_percentage(abs(percentage))}，影响较小"

            factor_exp = FactorExplanation(
                factor_name=factor_key,
                factor_display_name=display_name,
                shapley_value=shapley_value,
                percentage=percentage,
                contribution_level=contribution_level,
                explanation_text=explanation
            )
            explanations.append(factor_exp)

        # 生成汇总文本
        total_text = self._generate_summary(explanations)

        if include_tips:
            tips = self.get_actionable_tips(explanations)
            total_text += "\n\n" + tips

        return explanations, total_text

    def _generate_summary(self, explanations: List[FactorExplanation]) -> str:
        """生成汇总文本"""
        lines = ["=== 因子贡献分析 ==="]

        for exp in explanations:
            arrow = "↑" if exp.contribution_level == "positive" else "↓" if exp.contribution_level == "negative" else "→"
            lines.append(f"{arrow} {exp.factor_display_name}: {self.format_percentage(abs(exp.percentage))} ({exp.shapley_value:+.4f})")

        lines.append("=" * 20)
        lines.append(f"总计贡献: {self.total_shapley:+.4f}")

        return "\n".join(lines)

    def get_actionable_tips(self, explanations: Optional[List[FactorExplanation]] = None) -> str:
        """
        生成整改建议
        :param explanations: 因子解释列表（可选，如果不提供则重新生成）
        :return: 建议文本
        """
        if explanations is None:
            explanations, _ = self.generate(include_tips=False)

        tips = ["=== 优化建议 ==="]

        # 找出负向因子（需要优化）
        negative_factors = [e for e in explanations if e.contribution_level == "negative"]
        # 找出低贡献因子（中性）
        neutral_factors = [e for e in explanations if e.contribution_level == "neutral"]

        if negative_factors:
            tips.append("【重点改善】以下因子对绩效有负面影响，建议优先优化：")
            for exp in negative_factors:
                tips.append(f"  • {exp.factor_display_name}：当前贡献 {self.format_percentage(abs(exp.percentage))}，需重点关注")

        if neutral_factors:
            tips.append("【提升空间】以下因子贡献较小，有提升潜力：")
            for exp in neutral_factors:
                tips.append(f"  • {exp.factor_display_name}：可适当加强")

        if not negative_factors and not neutral_factors:
            tips.append("【表现良好】各因子均表现良好，可保持当前状态")

        return "\n".join(tips)

    def get_comparison_text(
        self,
        other_shapley_values: Dict[str, float],
        self_name: str = "本科室",
        other_name: str = "对比科室"
    ) -> str:
        """
        生成科室对比文本
        :param other_shapley_values: 对比科室的 Shapley 值
        :param self_name: 本科室名称
        :param other_name: 对比科室名称
        :return: 对比文本
        """
        lines = [f"=== {self_name} vs {other_name} ==="]

        # 获取所有因子
        all_factors = set(self.shapley_values.keys()) | set(other_shapley_values.keys())

        comparison_data = []
        for factor in all_factors:
            self_value = self.shapley_values.get(factor, 0)
            other_value = other_shapley_values.get(factor, 0)
            diff = self_value - other_value
            display_name = self._get_factor_display_name(factor)

            comparison_data.append({
                "factor": factor,
                "display_name": display_name,
                "self_value": self_value,
                "other_value": other_value,
                "diff": diff
            })

        # 按差异排序
        comparison_data.sort(key=lambda x: x["diff"], reverse=True)

        for data in comparison_data:
            diff_str = f"{data['diff']:+.4f}"
            if data["diff"] > 0:
                indicator = "▲"
            elif data["diff"] < 0:
                indicator = "▼"
            else:
                indicator = "═"

            lines.append(
                f"{indicator} {data['display_name']}: {self_name}={data['self_value']:+.4f}, "
                f"{other_name}={data['other_value']:+.4f}, 差值={diff_str}"
            )

        return "\n".join(lines)

    def to_dict(self) -> Dict:
        """将解释结果转换为字典格式"""
        explanations, _ = self.generate(include_tips=False)
        result = {
            "explanations": [],
            "summary": {},
            "tips": self.get_actionable_tips(explanations)
        }

        for exp in explanations:
            result["explanations"].append({
                "factor_name": exp.factor_name,
                "factor_display_name": exp.factor_display_name,
                "shapley_value": exp.shapley_value,
                "percentage": exp.percentage,
                "contribution_level": exp.contribution_level,
                "explanation_text": exp.explanation_text
            })

            result["summary"][exp.factor_name] = {
                "display_name": exp.factor_display_name,
                "shapley_value": exp.shapley_value,
                "percentage": exp.percentage
            }

        return result