# 科室绩效公平感多因素 Shapley 值解释系统

## 项目介绍

科室绩效公平感多因素 Shapley 值解释系统 — 用 Shapley 值量化床位规模、人才结构、工作强度、风险系数、离职率、夜班频次对科室绩效评分的影响权重，生成可解释报告帮助科主任理解评分逻辑。

**核心模块**：
- 数据适配层（多源台账）
- 因子计算引擎（AHP权重+标准化）
- Shapley 值引擎
- CLI 雷达图（TypeScript）
- Web 可视化看板（TypeScript/Node.js）

**技术栈**：Python（核心引擎）+ TypeScript/Node.js（CLI + Web）

## 功能特性

- 多源数据整合（HIS/人事/质控系统）
- AHP 层次分析法计算因子权重
- Shapley 值量化各因子贡献度
- CLI 彩色雷达图输出
- Web 可视化仪表盘
- 科室横向对比
- 时间序列趋势分析

## 安装

### Python 环境

```bash
pip install -r requirements.txt
```

### Node.js 环境

```bash
cd node_app
npm install
npm run build
```

## 快速开始

### CLI 使用

```bash
# 使用模拟数据分析急诊科
python src/cli/cli.py --baseline --dept 急诊科

# 显示因子详情
python src/cli/cli.py --baseline --dept 急诊科 --factor-detail

# 科室对比
python src/cli/cli.py --baseline --compare --dept 急诊科 --dept 骨科

# 输出 JSON
python src/cli/cli.py --baseline --dept 急诊科 --output json
```

### Web 服务

```bash
node node_app/dist/api/server.js --port 3001
```

访问 http://localhost:3001 查看可视化仪表盘。

## 项目结构

```
dept-fairness-shapley/
├── src/
│   ├── engine/          # 核心引擎
│   ├── data/            # 数据处理
│   └── cli/             # 命令行工具
├── node_app/            # TypeScript/Node.js 应用
│   ├── src/
│   │   ├── cli/         # CLI 命令
│   │   └── api/         # Web API
│   └── public/          # 前端页面
├── data/                # 示例数据
├── templates/          # 模板文件
└── config/             # 配置文件
```

## 架构

```
┌─────────────────────────────────────────────────────────┐
│                    CLI / Web Interface                   │
├─────────────────────────────────────────────────────────┤
│                  TypeScript/Node.js Layer                │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │  CLI Radar  │  │  Web API    │  │  Web UI     │    │
│  └─────────────┘  └─────────────┘  └─────────────┘    │
├─────────────────────────────────────────────────────────┤
│                   Python Core Engine                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │Data Adapter │  │Factor Engine│  │Shapley Eng. │    │
│  └─────────────┘  └─────────────┘  └─────────────┘    │
├─────────────────────────────────────────────────────────┤
│                    Data Sources                          │
│     HIS      │     HR      │      QC      │   模拟数据   │
└─────────────────────────────────────────────────────────┘
```

## 技术架构

### 数据适配层（Data Adapter）

支持从多个数据源导入科室数据：

- **HisDataAdapter**：从HIS系统读取业务数据（门诊量、住院量、手术量、收入）
- **HrDataAdapter**：从人事系统读取排班数据（夜班次数、离职人数）
- **QcDataAdapter**：从质控系统读取评分数据（质控评分、风险系数）

数据合并后统一转换为 `DeptDataRecord` 数据类，包含：
- 床位规模（bed_count）
- 人才结构（主任/副主任/主治/住院医师人数）
- 工作强度（门诊/住院/手术量）
- 收入、质控评分、夜班、离职、风险系数

### 因子计算引擎（Factor Engine）

- 使用 AHP 层次分析法计算因子间相对权重
- 通过两两比较矩阵构建判断矩阵
- 验证矩阵一致性（CR < 0.1）

### Shapley 值引擎

- 基于合作博弈论计算各因子贡献度
- 支持精确计算（枚举法，适合因子数≤10）
- 支持采样近似（Monte Carlo，适合因子数>10）

## 配置

配置文件位于 `config/` 目录：

- `ahp_default.yaml` - AHP 权重矩阵配置
- `factors.yaml` - 因子定义配置
- `logging.yaml` - 日志配置

## 常见问题

**Q: 如何添加新的数据源？**
A: 在 `src/engine/data_adapter.py` 中实现新的 DataAdapter 类。

**Q: 如何调整因子权重？**
A: 修改 `config/ahp_default.yaml` 中的两两比较矩阵。

## 许可证

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |