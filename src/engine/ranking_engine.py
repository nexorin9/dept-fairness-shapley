"""科室排名与标杆对比模块"""
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional, Any
import logging

logger = logging.getLogger(__name__)


@dataclass
class RankingEntry:
    """单个科室排名条目"""
    dept_name: str
    factor_name: str
    shapley_value: float
    rank: int  # 排名（1为最好）
    percentage: float  # 贡献百分比


class RankingEngine:
    """
    科室排名引擎
    计算各科室在 Shapley 贡献维度上的排名
    支持标杆科室对比和潜力评估
    """

    def __init__(self, dept_results: Dict[str, Dict[str, Any]]):
        """
        初始化排名引擎
        :param dept_results: 科室名称 -> Shapley 分析结果字典
        """
        self.dept_results = dept_results
        self.dept_names = list(dept_results.keys())
        self._ranking_cache: Dict[str, List[RankingEntry]] = {}
        self._benchmark_cache: Optional[Dict[str, str]] = None

    def compute(self, sort_by: str = "total") -> List[RankingEntry]:
        """
        计算所有科室各因子的排名
        :param sort_by: 排序依据，"total"=按总分，"bed_size"=床位...等因子名
        :return: 排名条目列表
        """
        if not self.dept_results:
            return []

        # 获取所有因子名称
        first_result = next(iter(self.dept_results.values()))
        factor_names = list(first_result.get("shapley_values", {}).keys())

        all_entries: List[RankingEntry] = []

        for factor_name in factor_names:
            # 收集该因子所有科室的值
            factor_values: List[Tuple[str, float, float]] = []
            for dept_name, result in self.dept_results.items():
                shapley_values = result.get("shapley_values", {})
                contributions = result.get("contributions", {})
                value = shapley_values.get(factor_name, 0.0)
                pct = contributions.get(factor_name, {}).get("percentage", 0.0)
                factor_values.append((dept_name, value, pct))

            # 按 Shapley 值降序排列
            factor_values.sort(key=lambda x: x[1], reverse=True)

            # 生成排名
            for rank, (dept_name, value, pct) in enumerate(factor_values, 1):
                entry = RankingEntry(
                    dept_name=dept_name,
                    factor_name=factor_name,
                    shapley_value=value,
                    rank=rank,
                    percentage=pct
                )
                all_entries.append(entry)

        return all_entries

    def get_rankings_for_dept(self, dept_name: str) -> List[RankingEntry]:
        """
        获取指定科室在所有因子维度上的排名
        :param dept_name: 科室名称
        :return: 该科室的排名条目列表
        """
        all_entries = self.compute()
        return [e for e in all_entries if e.dept_name == dept_name]

    def get_factor_rankings(self, factor_name: str) -> List[RankingEntry]:
        """
        获取指定因子的所有科室排名
        :param factor_name: 因子名称
        :return: 该因子的排名列表
        """
        all_entries = self.compute()
        return [e for e in all_entries if e.factor_name == factor_name]

    def get_benchmark(self, factor_name: Optional[str] = None) -> str:
        """
        识别标杆科室（综合表现最好的科室）
        :param factor_name: 如果指定，则只考虑该因子；否则按总分
        :return: 标杆科室名称
        """
        if factor_name:
            rankings = self.get_factor_rankings(factor_name)
            if rankings:
                # 返回排名第一的科室
                for entry in rankings:
                    if entry.rank == 1:
                        return entry.dept_name
            return ""

        # 综合排名：计算每个科室的平均排名
        dept_avg_ranks: Dict[str, float] = {}
        for dept_name in self.dept_names:
            dept_entries = self.get_rankings_for_dept(dept_name)
            if dept_entries:
                avg_rank = sum(e.rank for e in dept_entries) / len(dept_entries)
                dept_avg_ranks[dept_name] = avg_rank

        if not dept_avg_ranks:
            return ""

        # 平均排名最低（最好）的科室
        benchmark_dept = min(dept_avg_ranks.items(), key=lambda x: x[1])[0]
        logger.info(f"标杆科室: {benchmark_dept} (平均排名 {dept_avg_ranks[benchmark_dept]:.2f})")

        self._benchmark_cache = dept_avg_ranks
        return benchmark_dept

    def get_gap(self, dept_name: str, factor_name: Optional[str] = None) -> Dict[str, Any]:
        """
        计算某科室与标杆的差距
        :param dept_name: 目标科室
        :param factor_name: 如果指定，只计算该因子
        :return: 差距信息字典
        """
        benchmark = self.get_benchmark(factor_name)
        if not benchmark or benchmark == dept_name:
            return {
                "dept_name": dept_name,
                "benchmark": benchmark,
                "factor_name": factor_name,
                "gap": 0.0,
                "gap_percentage": 0.0,
                "is_benchmark": True
            }

        # 获取目标科室和标杆科室的 Shapley 值
        dept_result = self.dept_results.get(dept_name, {})
        benchmark_result = self.dept_results.get(benchmark, {})

        shapley_values = dept_result.get("shapley_values", {})
        benchmark_values = benchmark_result.get("shapley_values", {})

        gaps = {}
        factors = [factor_name] if factor_name else list(shapley_values.keys())

        for factor in factors:
            dept_val = shapley_values.get(factor, 0.0)
            bench_val = benchmark_values.get(factor, 0.0)
            gap = dept_val - bench_val  # 负数表示落后
            gaps[factor] = {
                "dept_value": dept_val,
                "benchmark_value": bench_val,
                "gap": gap
            }

        return {
            "dept_name": dept_name,
            "benchmark": benchmark,
            "factor_name": factor_name,
            "gaps": gaps,
            "is_benchmark": False
        }

    def get_potential(self, dept_name: str) -> Dict[str, Any]:
        """
        评估某科室的优化潜力
        :param dept_name: 科室名称
        :return: 潜力评估结果
        """
        benchmark = self.get_benchmark()
        gap_info = self.get_gap(dept_name)

        if gap_info.get("is_benchmark"):
            return {
                "dept_name": dept_name,
                "is_benchmark": True,
                "potential_score": 0.0,
                "improvement_areas": []
            }

        gaps = gap_info.get("gaps", {})
        improvement_areas = []

        for factor, gap_data in gaps.items():
            gap = gap_data.get("gap", 0.0)
            if gap < 0:  # 落后于标杆
                # 潜力分数 = 落后幅度的绝对值
                potential = abs(gap)
                improvement_areas.append({
                    "factor": factor,
                    "current_value": gap_data.get("dept_value", 0.0),
                    "benchmark_value": gap_data.get("benchmark_value", 0.0),
                    "gap": gap,
                    "potential_score": potential
                })

        # 按潜力分数降序排列
        improvement_areas.sort(key=lambda x: x["potential_score"], reverse=True)

        # 计算总潜力分数
        total_potential = sum(a["potential_score"] for a in improvement_areas)

        return {
            "dept_name": dept_name,
            "is_benchmark": False,
            "benchmark": benchmark,
            "potential_score": total_potential,
            "improvement_areas": improvement_areas
        }

    def get_overall_ranking(self) -> List[Tuple[str, float, int]]:
        """
        获取科室综合排名
        :return: [(科室名, 综合分, 平均排名), ...]
        """
        rankings = []
        for dept_name in self.dept_names:
            dept_entries = self.get_rankings_for_dept(dept_name)
            if dept_entries:
                avg_rank = sum(e.rank for e in dept_entries) / len(dept_entries)
                total_shapley = sum(e.shapley_value for e in dept_entries)
                rankings.append((dept_name, total_shapley, avg_rank))

        # 按平均排名排序
        rankings.sort(key=lambda x: x[2])
        return rankings


def format_ranking_table(
    rankings: List[RankingEntry],
    factor_name: Optional[str] = None,
    top_n: int = 10
) -> str:
    """
    格式化排名表输出
    :param rankings: 排名条目列表
    :param factor_name: 因子名称（可选）
    :param top_n: 显示前N名
    :return: 格式化后的表格字符串
    """
    lines = []

    if factor_name:
        lines.append(f"=== {factor_name} 因子排名 ===")
    else:
        lines.append("=== 科室综合排名 ===")

    lines.append("-" * 50)
    lines.append(f"{'排名':^6} {'科室名称':^15} {'Shapley值':^12} {'贡献%':^10}")
    lines.append("-" * 50)

    display_rankings = rankings[:top_n] if len(rankings) > top_n else rankings

    for entry in display_rankings:
        lines.append(
            f"{entry.rank:^6} {entry.dept_name:^15} {entry.shapley_value:^12.4f} {entry.percentage:^10.1f}%"
        )

    lines.append("-" * 50)

    return "\n".join(lines)


def format_comparison_table(
    dept1: str,
    dept2: str,
    gap_info: Dict[str, Any]
) -> str:
    """
    格式化科室对比表
    :param dept1: 科室1名称
    :param dept2: 科室2名称
    :param gap_info: 差距信息
    :return: 格式化对比字符串
    """
    lines = []
    lines.append(f"=== {dept1} vs {dept2} ===")
    lines.append("-" * 60)

    gaps = gap_info.get("gaps", {})

    for factor, data in gaps.items():
        dept_val = data.get("dept_value", 0.0)
        bench_val = data.get("benchmark_value", 0.0)
        gap = data.get("gap", 0.0)

        if gap > 0:
            indicator = "▲"
        elif gap < 0:
            indicator = "▼"
        else:
            indicator = "═"

        lines.append(
            f"{indicator} {factor:20s}: {dept1}={dept_val:.4f}, "
            f"{dept2}={bench_val:.4f}, 差值={gap:+.4f}"
        )

    lines.append("-" * 60)

    return "\n".join(lines)