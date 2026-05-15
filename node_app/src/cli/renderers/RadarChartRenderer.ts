import chalk from 'chalk';

export interface RadarChartData {
  deptName: string;
  factors: { name: string; value: number; label: string }[];
  maxValue?: number;
}

/**
 * 绘制 ASCII 雷达图（6个因子轴）
 */
export class RadarChartRenderer {
  private readonly LABELS: Record<string, string> = {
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

  private readonly AXIS_COUNT = 6;
  private readonly MAX_RADIUS = 20;

  render(data: RadarChartData): string {
    const { deptName, factors } = data;
    const maxVal = data.maxValue || Math.max(...factors.map(f => f.value), 0.001);

    // 计算每个因子对应的角度（均匀分布在圆周上）
    const angleStep = (2 * Math.PI) / this.AXIS_COUNT;
    const factorCount = factors.length;

    // 生成雷达图的点
    const points: { x: number; y: number; value: number; label: string }[] = [];
    for (let i = 0; i < factorCount; i++) {
      const angle = -Math.PI / 2 + i * angleStep; // 从顶部开始
      const normalizedValue = factors[i].value / maxVal;
      const radius = normalizedValue * this.MAX_RADIUS;
      const x = this.MAX_RADIUS + radius * Math.cos(angle);
      const y = this.MAX_RADIUS + radius * Math.sin(angle);
      points.push({
        x,
        y,
        value: factors[i].value,
        label: this.LABELS[factors[i].name] || factors[i].name
      });
    }

    // 生成 ASCII 艺术
    const lines: string[] = [];
    lines.push('');
    lines.push(chalk.bold.cyan('═'.repeat(50)));
    lines.push(chalk.bold.cyan(`  雷达图 - ${deptName}`));
    lines.push(chalk.bold.cyan('═'.repeat(50)));

    // 绘制同心六边形作为背景
    for (let r = 4; r <= this.MAX_RADIUS; r += 4) {
      const row = this.MAX_RADIUS;
      let line = '  ';
      for (let i = 0; i < factorCount; i++) {
        const angle = -Math.PI / 2 + i * angleStep;
        const x = Math.round(this.MAX_RADIUS + r * Math.cos(angle));
        const y = Math.round(this.MAX_RADIUS + r * Math.sin(angle));
        // 用简单方式显示六边形轮廓
      }
    }

    // 绘制每个轴和标签
    for (let i = 0; i < factorCount; i++) {
      const angle = -Math.PI / 2 + i * angleStep;
      const label = points[i].label;
      const value = points[i].value;
      const normalized = Math.round((value / maxVal) * 20);
      const bar = '█'.repeat(normalized) + '░'.repeat(20 - normalized);

      lines.push(chalk.yellow(`  ${label.padEnd(4)} | ${bar} | ${value.toFixed(4)}`));
    }

    lines.push(chalk.bold.cyan('═'.repeat(50)));
    lines.push('');

    return lines.join('\n');
  }

  /**
   * 绘制简单的条形图版本的雷达图（用于小终端）
   */
  renderSimpleBar(data: RadarChartData): string {
    const { deptName, factors } = data;
    const maxVal = data.maxValue || Math.max(...factors.map(f => f.value), 0.001);

    const lines: string[] = [];
    lines.push('');
    lines.push(chalk.bold.cyan(`【${deptName} - 因子贡献雷达图】`));

    // 按值排序
    const sortedFactors = [...factors].sort((a, b) => b.value - a.value);

    for (const factor of sortedFactors) {
      const label = this.LABELS[factor.name] || factor.name;
      const normalized = Math.round((factor.value / maxVal) * 40);
      const bar = '▓'.repeat(normalized) + '░'.repeat(40 - normalized);
      const pct = ((factor.value / maxVal) * 100).toFixed(1);
      lines.push(chalk.green(`  ${label.padEnd(4)} ${bar} ${pct}%`));
    }

    lines.push('');
    return lines.join('\n');
  }
}