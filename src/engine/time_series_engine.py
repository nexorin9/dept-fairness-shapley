"""时间序列对比分析模块 - 支持对比不同时间段的 Shapley 值变化"""
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional, Any
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class TrendDirection(Enum):
    """趋势方向"""
    UP = "上升"
    DOWN = "下降"
    STABLE = "稳定"


@dataclass
class TimeSeriesEntry:
    """单个时间段条目"""
    period: str  # 时间段标识，如 "2024Q1"
    shapley_values: Dict[str, float]  # 该时间段的 Shapley 值
    total_score: float  # 该时间段的总评分


@dataclass
class TrendResult:
    """单个因子的趋势结果"""
    factor_name: str
    direction: TrendDirection
    change: float  # 变化量
    change_pct: float  # 变化百分比
    period1_value: float
    period2_value: float


class TimeSeriesEngine:
    """
    时间序列对比引擎
    支持对比不同时间段的 Shapley 值变化，分析因子贡献的历史趋势
    """

    def __init__(self):
        """初始化时间序列引擎"""
        self.periods: Dict[str, TimeSeriesEntry] = {}
        self._trend_cache: Optional[List[TrendResult]] = None

    def load_period(self, period: str, shapley_values: Dict[str, float], total_score: float) -> None:
        """
        加载某时间段的数据
        :param period: 时间段标识（如 "2024Q1"）
        :param shapley_values: Shapley 值字典
        :param total_score: 该时间段的总评分
        """
        entry = TimeSeriesEntry(
            period=period,
            shapley_values=shapley_values.copy(),
            total_score=total_score
        )
        self.periods[period] = entry
        logger.info(f"加载时间段 {period}，Shapley 值: {shapley_values}")
        # 清除缓存
        self._trend_cache = None

    def load_from_results(self, results: Dict[str, Dict[str, Any]]) -> None:
        """
        从科室结果字典批量加载时间段数据
        :param results: 科室名 -> 分析结果字典
        """
        for period, result in results.items():
            shapley_values = result.get("shapley_values", {})
            total_score = result.get("total_score", 0.0)
            self.load_period(period, shapley_values, total_score)

    def get_period(self, period: str) -> Optional[TimeSeriesEntry]:
        """
        获取指定时间段的数据
        :param period: 时间段标识
        :return: 时间段条目或 None
        """
        return self.periods.get(period)

    def get_available_periods(self) -> List[str]:
        """
        获取所有可用时间段
        :return: 时间段标识列表
        """
        return list(self.periods.keys())

    def compare(self, period1: str, period2: str) -> List[TrendResult]:
        """
        对比两个时间段的 Shapley 向量
        :param period1: 时间段1
        :param period2: 时间段2
        :return: 各因子的趋势结果列表
        """
        entry1 = self.periods.get(period1)
        entry2 = self.periods.get(period2)

        if entry1 is None:
            raise ValueError(f"时间段 {period1} 不存在")
        if entry2 is None:
            raise ValueError(f"时间段 {period2} 不存在")

        trends: List[TrendResult] = []
        all_factors = set(entry1.shapley_values.keys()) | set(entry2.shapley_values.keys())

        for factor in all_factors:
            val1 = entry1.shapley_values.get(factor, 0.0)
            val2 = entry2.shapley_values.get(factor, 0.0)
            change = val2 - val1

            # 计算变化百分比
            if abs(val1) > 1e-9:
                change_pct = (change / abs(val1)) * 100
            else:
                change_pct = 0.0 if abs(change) < 1e-9 else 100.0

            # 判断趋势方向
            if change > 0.01:
                direction = TrendDirection.UP
            elif change < -0.01:
                direction = TrendDirection.DOWN
            else:
                direction = TrendDirection.STABLE

            trends.append(TrendResult(
                factor_name=factor,
                direction=direction,
                change=change,
                change_pct=change_pct,
                period1_value=val1,
                period2_value=val2
            ))

        # 按变化量绝对值降序排列
        trends.sort(key=lambda x: abs(x.change), reverse=True)
        return trends

    def get_trend(self, factor_name: str) -> Optional[TrendResult]:
        """
        获取指定因子的趋势（在所有时间段中）
        :param factor_name: 因子名称
        :return: 趋势结果或 None（如果因子不存在）
        """
        if len(self.periods) < 2:
            return None

        periods = sorted(self.periods.keys())
        first_period = periods[0]
        last_period = periods[-1]

        try:
            trends = self.compare(first_period, last_period)
            for trend in trends:
                if trend.factor_name == factor_name:
                    return trend
        except Exception:
            pass

        return None

    def get_all_trends(self) -> List[TrendResult]:
        """
        获取所有因子的趋势（从第一个时间段到最后一个时间段）
        :return: 趋势结果列表
        """
        if len(self.periods) < 2:
            return []

        periods = sorted(self.periods.keys())
        return self.compare(periods[0], periods[-1])

    def format_trend_chart_ascii(self, trends: List[TrendResult], width: int = 60) -> str:
        """
        生成 ASCII 趋势图
        :param trends: 趋势结果列表
        :param width: 图表宽度
        :return: ASCII 艺术图表
        """
        if not trends:
            return "无可用趋势数据"

        lines = []
        lines.append("=" * width)
        lines.append("Shapley 值趋势分析（ASCII 图）")
        lines.append("=" * width)
        lines.append("")

        # 找出最长的因子名
        max_factor_len = max(len(t.factor_name) for t in trends)
        bar_area = width - max_factor_len - 15  # 因子名 + 数值区域

        for trend in trends:
            factor = trend.factor_name
            change = trend.change
            direction = trend.direction

            # 绘制因子名
            factor_str = f"{factor:>{max_factor_len}}"

            # 绘制趋势条形图
            if direction == TrendDirection.UP:
                bar_len = int(min(abs(change) * 10, bar_area // 2))
                bar = " " * (bar_area // 2) + "│" + "█" * bar_len + "▲"
            elif direction == TrendDirection.DOWN:
                bar_len = int(min(abs(change) * 10, bar_area // 2))
                bar = " " * (bar_area // 2 - bar_len) + "▼" + "█" * bar_len + "│"
            else:
                bar = " " * (bar_area // 2) + "─" + "═" * 5 + "─"

            # 数值
            value_str = f"{change:+.4f} ({trend.change_pct:+.1f}%)"

            lines.append(f"{factor_str} {bar} {value_str}")

        lines.append("")
        # 图例
        lines.append("图例：▲=上升 ▼=下降 ─=稳定")
        lines.append("=" * width)

        return "\n".join(lines)


def format_time_series_summary(
    engine: TimeSeriesEngine,
    period1: str,
    period2: str
) -> str:
    """
    格式化时间段对比摘要
    :param engine: 时间序列引擎
    :param period1: 时间段1
    :param period2: 时间段2
    :return: 格式化的摘要文本
    """
    periods = engine.get_available_periods()

    if len(periods) < 2:
        return "数据不足，无法进行趋势分析（需要至少2个时间段）"

    if period1 not in periods or period2 not in periods:
        return f"指定的时间段不存在，可用时间段：{', '.join(periods)}"

    trends = engine.compare(period1, period2)

    lines = []
    lines.append("=" * 60)
    lines.append(f"时间段对比：{period1} vs {period2}")
    lines.append("=" * 60)
    lines.append("")

    # 上升的因子
    up_trends = [t for t in trends if t.direction == TrendDirection.UP]
    if up_trends:
        lines.append("【上升因子】")
        for t in up_trends:
            lines.append(f"  ▲ {t.factor_name}: +{t.change:.4f} ({t.change_pct:+.1f}%)")
        lines.append("")

    # 下降的因子
    down_trends = [t for t in trends if t.direction == TrendDirection.DOWN]
    if down_trends:
        lines.append("【下降因子】")
        for t in down_trends:
            lines.append(f"  ▼ {t.factor_name}: {t.change:.4f} ({t.change_pct:+.1f}%)")
        lines.append("")

    # 稳定的因子
    stable_trends = [t for t in trends if t.direction == TrendDirection.STABLE]
    if stable_trends:
        lines.append("【稳定因子】")
        for t in stable_trends:
            lines.append(f"  ─ {t.factor_name}: {t.change:+.4f}")
        lines.append("")

    # ASCII 图
    lines.append("")
    lines.append(engine.format_trend_chart_ascii(trends))

    return "\n".join(lines)