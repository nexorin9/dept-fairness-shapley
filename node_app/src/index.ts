import { Command } from 'commander';
import { registerReportCommand } from './cli/commands/report';
import { registerCompareCommand } from './cli/commands/compare';

const program = new Command();

program
  .name('dept-fairness-shapley')
  .description('科室绩效公平感多因素 Shapley 值解释系统 - CLI 彩色输出')
  .version('1.0.0');

// 注册子命令
registerReportCommand(program);
registerCompareCommand(program);

program.parse(process.argv);