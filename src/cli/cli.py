"""CLI 接口 - 命令行工具"""
import argparse
import json
import sys
import logging
from typing import Dict, List, Optional, Any

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 添加项目根目录到路径
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.engine.data_adapter import simulate_sample_data, load_dept_data, DeptDataRecord
from src.engine.factor_engine import (
    FactorTypeEnum, standardize_raw_factors, create_default_ahp_engine,
    AhpWeightCalculator, AhpPairwiseComparator
)
from src.engine.shapley_engine import analyze_dept_shapley, calculate_shapley_values


def load_data(use_baseline: bool = True) -> List[DeptDataRecord]:
    """加载数据（模拟或真实）"""
    if use_baseline:
        logger.info("加载模拟数据")
        return simulate_sample_data()
    else:
        logger.info("加载真实数据")
        # 实际场景：从HIS/人事/质控系统加载
        return simulate_sample_data()  # 暂时用模拟数据替代


def compute_shapley(
    dept_name: str,
    records: List[DeptDataRecord],
    use_sampling: bool = False
) -> Dict[str, Any]:
    """
    调用因子引擎和 Shapley 引擎计算科室 Shapley 值
    """
    # 找到指定科室的记录
    dept_record = None
    for record in records:
        if record.dept_name == dept_name:
            dept_record = record
            break

    if dept_record is None:
        return {"error": f"科室 {dept_name} 不存在"}

    # 标准化因子
    standardized = standardize_raw_factors(records)

    # 获取 AHP 权重
    _, weight_dict = create_default_ahp_engine()

    # 获取该科室的标准化因子值
    dept_idx = [r.dept_name for r in records].index(dept_name)

    factor_names = []
    factor_values = []

    for factor_type in FactorTypeEnum:
        factor_names.append(factor_type.value)
        factor_values.append(standardized[factor_type][dept_idx])

    # 计算 Shapley 值
    use_sampling_flag = use_sampling or len(factor_names) > 10
    result = analyze_dept_shapley(
        dept_name=dept_name,
        factor_names=factor_names,
        factor_values=factor_values,
        use_sampling=use_sampling_flag,
        n_samples=10000
    )

    return result.to_dict()


def format_text_report(data: Dict[str, Any]) -> str:
    """格式化纯文本报告"""
    lines = []
    lines.append("=" * 60)
    lines.append(f"科室绩效公平感分析报告 - {data['dept_name']}")
    lines.append("=" * 60)
    lines.append("")

    lines.append("【Shapley 值 - 因子贡献权重】")
    sorted_shapley = sorted(
        data['shapley_values'].items(),
        key=lambda x: x[1],
        reverse=True
    )
    for i, (factor, value) in enumerate(sorted_shapley, 1):
        pct = data['contributions'][factor]['percentage']
        bar = "█" * int(pct / 5)
        lines.append(f"  {i}. {factor:20s} {value:.4f} ({pct:5.1f}%) {bar}")

    lines.append("")
    lines.append(f"【综合评分】 {data['total_score']:.4f}")
    lines.append(f"【公平差距】 {data['fairness_gap']:.4f}")
    lines.append(f"【计算方法】 {'Monte Carlo 采样' if data['use_sampling'] else '精确枚举'}")
    lines.append("")
    lines.append("=" * 60)

    return "\n".join(lines)


def format_json_report(data: Dict[str, Any]) -> str:
    """输出 JSON 格式"""
    return json.dumps(data, ensure_ascii=False, indent=2)


def format_csv_report(data: Dict[str, Any]) -> str:
    """输出 CSV 格式"""
    lines = []
    lines.append("因子,Shapley值,绝对贡献,百分比")
    for factor, value in data['shapley_values'].items():
        contrib = data['contributions'][factor]
        lines.append(f"{factor},{value:.6f},{contrib['absolute']:.6f},{contrib['percentage']:.2f}")
    return "\n".join(lines)


def print_radar_chart(data: Dict[str, Any]) -> None:
    """用 ASCII 艺术打印雷达图（6个因子轴）"""
    factor_names = {
        'bed_size': '床位',
        'talent_structure': '人才',
        'workload': '强度',
        'risk_factor': '风险',
        'turnover_rate': '离职',
        'night_shift': '夜班'
    }

    shapley = data['shapley_values']
    max_val = max(shapley.values()) if shapley else 1

    print("\n" + "=" * 50)
    print(f"雷达图 - {data['dept_name']}")
    print("=" * 50)

    for factor, value in sorted(shapley.items(), key=lambda x: x[1], reverse=True):
        short_name = factor_names.get(factor, factor)
        normalized = int((value / max_val) * 20) if max_val > 0 else 0
        bar = "▓" * normalized + "░" * (20 - normalized)
        print(f"  {short_name:4s} | {bar} | {value:.4f}")

    print("=" * 50 + "\n")


def compare_depts(dept_names: List[str], records: List[DeptDataRecord]) -> Dict[str, Any]:
    """
    对比多个科室的 Shapley 值
    """
    results = {}
    for dept_name in dept_names:
        results[dept_name] = compute_shapley(dept_name, records)

    return {
        "type": "compare",
        "depts": dept_names,
        "results": results
    }


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description="科室绩效公平感多因素 Shapley 值解释系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s --dept 急诊科 --baseline
  %(prog)s --dept 急诊科 --factor-detail --output json
  %(prog)s --dept 急诊科 --dept 骨科 --compare --baseline
  %(prog)s --dept 急诊科 --output json | 管道输出
        """
    )

    parser.add_argument(
        '--dept',
        action='append',
        default=[],
        help='科室名称（可多次指定）'
    )
    parser.add_argument(
        '--factor-detail',
        action='store_true',
        help='显示因子贡献详情'
    )
    parser.add_argument(
        '--compare',
        action='store_true',
        help='多科室横向对比'
    )
    parser.add_argument(
        '--output',
        choices=['text', 'json', 'csv'],
        default='text',
        help='输出格式（默认 text）'
    )
    parser.add_argument(
        '--baseline',
        action='store_true',
        help='使用模拟数据'
    )
    parser.add_argument(
        '--use-sampling',
        action='store_true',
        help='使用 Monte Carlo 采样计算（因子数>10时自动启用）'
    )
    parser.add_argument(
        '--radar',
        action='store_true',
        help='显示 ASCII 雷达图'
    )

    args = parser.parse_args()

    # 加载数据
    records = load_data(use_baseline=args.baseline)

    if not args.dept:
        # 无指定科室时，显示所有科室
        all_depts = [r.dept_name for r in records]
        print(f"可用科室：{', '.join(all_depts)}")
        print("请使用 --dept 指定科室")
        return

    # 处理科室对比
    if args.compare and len(args.dept) >= 2:
        result = compare_depts(args.dept, records)
        if args.output == 'json':
            print(format_json_report(result))
        elif args.output == 'csv':
            print("科室,因子,Shapley值,百分比")
            for dept_name, dept_data in result['results'].items():
                for factor, value in dept_data['shapley_values'].items():
                    pct = dept_data['contributions'][factor]['percentage']
                    print(f"{dept_name},{factor},{value:.6f},{pct:.2f}")
        else:
            print("【多科室横向对比】")
            for dept_name in args.dept:
                print(f"\n--- {dept_name} ---")
                dept_result = result['results'][dept_name]
                if args.radar:
                    print_radar_chart(dept_result)
                print(format_text_report(dept_result))
        return

    # 处理单个科室
    dept_name = args.dept[0]
    data = compute_shapley(dept_name, records, use_sampling=args.use_sampling)

    if 'error' in data:
        print(f"错误：{data['error']}")
        sys.exit(1)

    # 输出
    if args.radar:
        print_radar_chart(data)

    if args.output == 'json':
        print(format_json_report(data))
    elif args.output == 'csv':
        print(format_csv_report(data))
    else:
        print(format_text_report(data))
        if args.factor_detail:
            print("\n【因子贡献详情】")
            for factor, contrib in data['contributions'].items():
                print(f"  {factor}: 绝对贡献={contrib['absolute']:.4f}, 占比={contrib['percentage']:.1f}%")


if __name__ == '__main__':
    main()