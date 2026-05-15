import chalk from 'chalk';

/**
 * 使用 chalk 高亮关键数据
 */
export class ColorFormatter {
  /**
   * 格式化 Shapley 值
   */
  static formatShapleyValue(value: number, maxValue: number): string {
    const ratio = value / maxValue;
    if (ratio > 0.7) return chalk.bold.green(value.toFixed(4));
    if (ratio > 0.4) return chalk.yellow(value.toFixed(4));
    return chalk.white(value.toFixed(4));
  }

  /**
   * 格式化百分比
   */
  static formatPercentage(pct: number): string {
    if (pct > 30) return chalk.bold.green(`${pct.toFixed(1)}%`);
    if (pct > 15) return chalk.yellow(`${pct.toFixed(1)}%`);
    return chalk.gray(`${pct.toFixed(1)}%`);
  }

  /**
   * 格式化科室名称
   */
  static formatDeptName(name: string): string {
    return chalk.bold.cyan(name);
  }

  /**
   * 格式化因子标签
   */
  static formatFactorLabel(label: string): string {
    return chalk.yellow(label);
  }

  /**
   * 格式化标题
   */
  static formatTitle(title: string): string {
    return chalk.bold.white.bgBlue(` ${title} `);
  }

  /**
   * 格式化警告
   */
  static formatWarning(msg: string): string {
    return chalk.bold.yellow(`⚠ ${msg}`);
  }

  /**
   * 格式化错误
   */
  static formatError(msg: string): string {
    return chalk.bold.red(`✗ ${msg}`);
  }

  /**
   * 格式化成功
   */
  static formatSuccess(msg: string): string {
    return chalk.bold.green(`✓ ${msg}`);
  }

  /**
   * 创建进度条
   */
  static progressBar(current: number, total: number, width: number = 30): string {
    const filled = Math.round((current / total) * width);
    const empty = width - filled;
    const bar = '█'.repeat(filled) + '░'.repeat(empty);
    const pct = ((current / total) * 100).toFixed(0);
    return chalk.green(bar) + ` ${pct}%`;
  }
}