"""科室绩效公平感多因素 Shapley 值解释系统 - 数据适配层"""
from .data_adapter import (
    DataSourceEnum,
    DeptDataRecord,
    HisDataAdapter,
    HrDataAdapter,
    QcDataAdapter,
    DataMerger,
    simulate_sample_data,
)
from .ranking_engine import (
    RankingEntry,
    RankingEngine,
    format_ranking_table,
    format_comparison_table,
)

from .sensitivity_analysis import (
    SensitivityIndex,
    SensitivityMatrix,
    SensitivityAnalyzer,
    format_sensitivity_report,
    analyze_shapley_sensitivity,
)
from .time_series_engine import (
    TrendDirection,
    TimeSeriesEntry,
    TimeSeriesEngine,
    TrendResult,
    format_time_series_summary,
)

__all__ = [
    "DataSourceEnum",
    "DeptDataRecord",
    "HisDataAdapter",
    "HrDataAdapter",
    "QcDataAdapter",
    "DataMerger",
    "simulate_sample_data",
    "RankingEntry",
    "RankingEngine",
    "format_ranking_table",
    "format_comparison_table",
    "SensitivityIndex",
    "SensitivityMatrix",
    "SensitivityAnalyzer",
    "format_sensitivity_report",
    "analyze_shapley_sensitivity",
    "TrendDirection",
    "TimeSeriesEntry",
    "TimeSeriesEngine",
    "TrendResult",
    "format_time_series_summary",
]