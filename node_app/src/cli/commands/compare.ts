import { Command } from 'commander';
import chalk from 'chalk';
import { BarChartRenderer } from '../renderers/BarChartRenderer';
import { ColorFormatter } from '../renderers/ColorFormatter';

export interface CompareData {
  type: string;
  depts: string[];
  results: Record<string, {
    dept_name: string;
    shapley_values: Record<string, number>;
    contributions: Record<string, { absolute: number; percentage: number }>;
    total_score: number;
    fairness_gap: number;
    use_sampling: boolean;
  }>;
}

/**
 * 生成多科室横向对比报告
 */
export class CompareReportGenerator {
  private barRenderer: BarChartRenderer;

  constructor() {
    this.barRenderer = new BarChartRenderer();
  }

  /**
   * 从 stdin 读取并解析 JSON
   */
  async parseInput(): Promise<CompareData | null> {
    return new Promise((resolve) => {
      let data = '';
      process.stdin.on('data', (chunk) => {
        data += chunk;
      });
      process.stdin.on('end', () => {
        try {
          if (!data.trim()) {
            console.error(ColorFormatter.formatError('无输入数据'));
            resolve(null);
            return;
          }
          const parsed = JSON.parse(data);
          resolve(parsed);
        } catch (e: unknown) {
          const err = e as Error;
          console.error(ColorFormatter.formatError(`JSON 解析失败: ${err.message}`));
          console.error('Raw input:', data.substring(0, 200));
          resolve(null);
        }
      });
      process.stdin.on('error', (e: unknown) => {
        const err = e as Error;
        console.error(ColorFormatter.formatError(`输入错误: ${err.message}`));
        resolve(null);
      });
    });
  }

  /**
   * 渲染多科室对比报告
   */
  renderComparison(data: CompareData): string {
    const lines: string[] = [];
    const { depts, results } = data;

    // 标题
    lines.push(ColorFormatter.formatTitle('多科室横向对比报告'));
    lines.push('');
    lines.push(`  对比科室：${depts.map(d => ColorFormatter.formatDeptName(d)).join(' vs ')}`);
    lines.push(`  科室数量：${depts.length}`);
    lines.push('');

    // 汇总表
    lines.push(ColorFormatter.formatTitle('综合评分对比'));
    lines.push('');
    lines.push('  科室          综合评分   公平差距   计算方法');
    lines.push('  ' + '-'.repeat(50));

    for (const deptName of depts) {
      const deptData = results[deptName];
      if (!deptData) continue;

      const score = deptData.total_score.toFixed(4);
      const gap = deptData.fairness_gap.toFixed(4);
      const method = deptData.use_sampling ? '采样' : '精确';

      lines.push(
        `  ${ColorFormatter.formatDeptName(deptName.padEnd(8))} ` +
        `${ColorFormatter.formatShapleyValue(deptData.total_score, 1).padStart(10)} ` +
        `${ColorFormatter.formatShapleyValue(deptData.fairness_gap, 1).padStart(10)} ` +
        `${method.padStart(8)}`
      );
    }

    lines.push('');

    // 因子对比
    lines.push(ColorFormatter.formatTitle('各因子贡献对比'));
    lines.push('');

    // 收集所有因子
    const allFactors = new Set<string>();
    for (const deptName of depts) {
      const deptData = results[deptName];
      if (deptData) {
        Object.keys(deptData.shapley_values).forEach(f => allFactors.add(f));
      }
    }

    const factorLabels: Record<string, string> = {
      'bed_size': '床位',
      'talent_structure': '人才',
      'workload': '强度',
      'risk_factor': '风险',
      'turnover_rate': '离职',
      'night_shift': '夜班',
      '床位规模': '床位',
      '人才结构': '人才',
      '工作强度': '强度',
      '风险系数': '风险',
      '离职率': '离职',
      '夜班频次': '夜班'
    };

    // 每行一个因子
    const sortedFactors = Array.from(allFactors).sort();
    for (const factor of sortedFactors) {
      const label = factorLabels[factor] || factor;
      lines.push(chalk.bold.white(`\n  ${label} (${factor})`));

      for (const deptName of depts) {
        const deptData = results[deptName];
        if (!deptData) continue;

        const value = deptData.shapley_values[factor] || 0;
        const pct = deptData.contributions[factor]?.percentage || 0;
        const normalized = Math.round((value / 0.5) * 25); // 假设 max 为 0.5
        const bar = '█'.repeat(Math.max(0, normalized)) + '░'.repeat(Math.max(0, 25 - normalized));

        lines.push(
          `    ${deptName.padEnd(8)} ${bar} ${value.toFixed(4)} (${pct.toFixed(1)}%)`
        );
      }
    }

    lines.push('');

    // 科室排名
    lines.push(ColorFormatter.formatTitle('科室综合评分排名'));
    lines.push('');

    const rankings = depts.map(name => ({
      name,
      score: results[name]?.total_score || 0
    })).sort((a, b) => b.score - a.score);

    for (let i = 0; i < rankings.length; i++) {
      const { name, score } = rankings[i];
      const medal = i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : '  ';
      lines.push(
        `  ${medal} ${(i + 1).toString().padStart(2)}. ` +
        `${ColorFormatter.formatDeptName(name.padEnd(8))} ` +
        `${ColorFormatter.formatShapleyValue(score, 1)}`
      );
    }

    lines.push('');
    return lines.join('\n');
  }

  /**
   * 执行对比命令
   */
  async execute(): Promise<void> {
    const data = await this.parseInput();
    if (!data) {
      console.log('Usage: python src/cli/cli.py --baseline --compare --dept 急诊科 --dept 骨科 --output json | node dist/index.js compare');
      return;
    }

    console.log(this.renderComparison(data));
  }
}

/**
 * 注册 compare 命令
 */
export function registerCompareCommand(program: Command): void {
  const compareCmd = new Command('compare');
  compareCmd.description('生成多科室横向对比报告');
  compareCmd.action(async () => {
    const cmd = new CompareReportGenerator();
    await cmd.execute();
  });
  program.addCommand(compareCmd);
}