import { Command } from 'commander';
import { RadarChartRenderer } from '../renderers/RadarChartRenderer';
import { BarChartRenderer } from '../renderers/BarChartRenderer';
import { ColorFormatter } from '../renderers/ColorFormatter';

export interface ShapleyReportData {
  dept_name: string;
  shapley_values: Record<string, number>;
  contributions: Record<string, { absolute: number; percentage: number }>;
  total_score: number;
  fairness_gap: number;
  use_sampling: boolean;
  timestamp?: string;
}

/**
 * 解析 Python JSON 输出并渲染报告
 */
export class ReportCommand {
  private radarRenderer: RadarChartRenderer;
  private barRenderer: BarChartRenderer;

  constructor() {
    this.radarRenderer = new RadarChartRenderer();
    this.barRenderer = new BarChartRenderer();
  }

  /**
   * 从 stdin 读取并解析 JSON
   */
  async parseInput(): Promise<ShapleyReportData | null> {
    return new Promise((resolve) => {
      let data = '';
      process.stdin.on('data', (chunk) => {
        data += chunk;
      });
      process.stdin.on('end', () => {
        try {
          const parsed = JSON.parse(data);
          resolve(parsed);
        } catch (e) {
          console.error(ColorFormatter.formatError('JSON 解析失败'));
          resolve(null);
        }
      });
    });
  }

  /**
   * 渲染单科室报告
   */
  renderDeptReport(data: ShapleyReportData): string {
    const lines: string[] = [];

    // 标题
    lines.push(ColorFormatter.formatTitle('科室绩效公平感分析报告'));
    lines.push('');
    lines.push(`  科室：${ColorFormatter.formatDeptName(data.dept_name)}`);
    lines.push(`  综合评分：${ColorFormatter.formatShapleyValue(data.total_score, 1)}`);
    lines.push(`  公平差距：${ColorFormatter.formatShapleyValue(data.fairness_gap, 1)}`);
    lines.push(`  计算方法：${data.use_sampling ? 'Monte Carlo 采样' : '精确枚举'}`);
    if (data.timestamp) {
      lines.push(`  时间：${data.timestamp}`);
    }
    lines.push('');

    // Shapley 值详情
    lines.push(ColorFormatter.formatTitle('Shapley 值 - 因子贡献权重'));
    lines.push('');

    const shapleyEntries = Object.entries(data.shapley_values);
    const maxShapley = Math.max(...shapleyEntries.map(([, v]) => v), 0.001);

    // 按贡献度排序
    const sortedEntries = [...shapleyEntries].sort((a, b) => b[1] - a[1]);

    for (let i = 0; i < sortedEntries.length; i++) {
      const [factor, value] = sortedEntries[i];
      const contrib = data.contributions[factor];
      const pct = contrib?.percentage || 0;

      const normalized = Math.round((value / maxShapley) * 40);
      const bar = '█'.repeat(normalized) + '░'.repeat(40 - normalized);

      lines.push(
        `  ${(i + 1).toString().padStart(2)}. ${ColorFormatter.formatFactorLabel(factor.padEnd(12))} ` +
        `${ColorFormatter.formatShapleyValue(value, maxShapley)} ` +
        `(${ColorFormatter.formatPercentage(pct)}) ${bar}`
      );
    }

    lines.push('');

    // 雷达图
    const radarData = {
      deptName: data.dept_name,
      factors: Object.entries(data.shapley_values).map(([name, value]) => ({
        name,
        value,
        label: name
      }))
    };
    lines.push(this.radarRenderer.renderSimpleBar(radarData));

    // 因子贡献详情
    lines.push(ColorFormatter.formatTitle('因子贡献详情'));
    lines.push('');
    for (const [factor, contrib] of Object.entries(data.contributions)) {
      const pct = contrib.percentage;
      const abs = contrib.absolute;
      lines.push(
        `  ${ColorFormatter.formatFactorLabel(factor)}: ` +
        `绝对贡献=${ColorFormatter.formatShapleyValue(abs, maxShapley)}, ` +
        `占比=${ColorFormatter.formatPercentage(pct)}`
      );
    }

    lines.push('');
    return lines.join('\n');
  }

  /**
   * 执行报告命令
   */
  async execute(): Promise<void> {
    const data = await this.parseInput();
    if (!data) {
      console.log('Usage: python src/cli/cli.py --baseline --output json | node dist/index.js report');
      return;
    }

    console.log(this.renderDeptReport(data));
  }
}

/**
 * 注册 report 命令
 */
export function registerReportCommand(program: Command): void {
  const reportCmd = new Command('report');
  reportCmd.description('从 Python CLI 获取 JSON 输出，渲染彩色雷达图和因子贡献报告');
  reportCmd.action(async () => {
    const cmd = new ReportCommand();
    await cmd.execute();
  });
  program.addCommand(reportCmd);
}