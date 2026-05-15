import chalk from 'chalk';

export interface BarChartData {
  deptName: string;
  items: { label: string; value: number; percentage: number }[];
  maxValue?: number;
}

/**
 * 绘制科室对比条形图
 */
export class BarChartRenderer {
  render(data: BarChartData): string {
    const { deptName, items } = data;
    const maxVal = data.maxValue || Math.max(...items.map(i => i.value), 0.001);

    const lines: string[] = [];
    lines.push('');
    lines.push(chalk.bold.magenta(`【${deptName} - 因子贡献条形图】`));

    // 按值排序
    const sortedItems = [...items].sort((a, b) => b.value - a.value);

    for (const item of sortedItems) {
      const normalized = Math.round((item.value / maxVal) * 40);
      const bar = '█'.repeat(normalized) + '░'.repeat(40 - normalized);
      const pctStr = item.percentage.toFixed(1);
      lines.push(chalk.cyan(`  ${item.label.padEnd(8)} ${bar} ${pctStr}%`));
    }

    lines.push('');
    return lines.join('\n');
  }

  /**
   * 渲染多科室对比条形图
   */
  renderComparison(
    depts: { name: string; items: { label: string; value: number }[] }[]
  ): string {
    const lines: string[] = [];
    lines.push('');
    lines.push(chalk.bold.yellow('═'.repeat(60)));
    lines.push(chalk.bold.yellow('  多科室横向对比'));
    lines.push(chalk.bold.yellow('═'.repeat(60)));

    const allLabels = [...new Set(depts.flatMap(d => d.items.map(i => i.label)))];
    const maxVal = Math.max(
      ...depts.flatMap(d => d.items.map(i => i.value)),
      0.001
    );

    for (const label of allLabels) {
      lines.push(chalk.bold.white(`\n  ${label}`));
      for (const dept of depts) {
        const item = dept.items.find(i => i.label === label);
        const value = item ? item.value : 0;
        const normalized = Math.round((value / maxVal) * 30);
        const bar = '█'.repeat(normalized) + '░'.repeat(30 - normalized);
        lines.push(
          chalk.green(`    ${dept.name.padEnd(6)} ${bar} ${value.toFixed(4)}`)
        );
      }
    }

    lines.push(chalk.bold.yellow('═'.repeat(60)));
    lines.push('');
    return lines.join('\n');
  }
}