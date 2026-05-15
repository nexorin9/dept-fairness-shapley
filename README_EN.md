# Department Performance Fairness Multi-Factor Shapley Value Explanation System

## Project Introduction

Department Performance Fairness Multi-Factor Shapley Value Explanation System — uses Shapley values to quantify the impact weights of bed capacity, talent structure, workload intensity, risk factors, turnover rate, and night shift frequency on department performance scores, generating explainable reports to help department heads understand the scoring logic.

**Core Modules**:
- Data Adapter Layer (Multi-source ledgers)
- Factor Calculation Engine (AHP weights + standardization)
- Shapley Value Engine
- CLI Radar Chart (TypeScript)
- Web Visualization Dashboard (TypeScript/Node.js)

**Tech Stack**: Python (Core Engine) + TypeScript/Node.js (CLI + Web)

## Features

- Multi-source data integration (HIS / HR / QC systems)
- AHP Analytic Hierarchy Process for factor weight calculation
- Shapley value quantification of factor contributions
- CLI color radar chart output
- Web visualization dashboard
- Department cross-comparison
- Time series trend analysis

## Installation

### Python Environment

```bash
pip install -r requirements.txt
```

### Node.js Environment

```bash
cd node_app
npm install
npm run build
```

## Quick Start

### CLI Usage

```bash
# Analyze emergency department using simulated data
python src/cli/cli.py --baseline --dept 急诊科

# Show factor details
python src/cli/cli.py --baseline --dept 急诊科 --factor-detail

# Department comparison
python src/cli/cli.py --baseline --compare --dept 急诊科 --dept 骨科

# Output JSON
python src/cli/cli.py --baseline --dept 急诊科 --output json
```

### Web Service

```bash
node node_app/dist/api/server.js --port 3001
```

Visit http://localhost:3001 to view the visualization dashboard.

## Project Structure

```
dept-fairness-shapley/
├── src/
│   ├── engine/          # Core engine
│   ├── data/            # Data processing
│   └── cli/             # Command line tool
├── node_app/            # TypeScript/Node.js application
│   ├── src/
│   │   ├── cli/         # CLI commands
│   │   └── api/         # Web API
│   └── public/          # Frontend pages
├── data/                # Sample data
├── templates/          # Template files
└── config/             # Configuration files
```

## Architecture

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
│     HIS      │     HR      │      QC      │  Simulated  │
└─────────────────────────────────────────────────────────┘
```

## Technical Architecture

### Data Adapter Layer

Supports importing department data from multiple sources:

- **HisDataAdapter**: Reads business data from HIS system (outpatient volume, inpatient volume, surgery volume, revenue)
- **HrDataAdapter**: Reads scheduling data from HR system (night shift count, turnover count)
- **QcDataAdapter**: Reads scoring data from QC system (quality control score, risk factor)

After merging, data is uniformly converted to `DeptDataRecord` data class, containing:
- Bed capacity (bed_count)
- Talent structure (attending/vice-attending/chief/resident counts)
- Workload intensity (outpatient/inpatient/surgery volume)
- Revenue, QC score, night shifts, turnover, risk factor

### Factor Calculation Engine

- Uses AHP Analytic Hierarchy Process to calculate relative weights between factors
- Constructs judgment matrix through pairwise comparison
- Validates matrix consistency (CR < 0.1)

### Shapley Value Engine

- Calculates factor contributions based on cooperative game theory
- Supports exact calculation (enumeration method, suitable for factors ≤ 10)
- Supports sampling approximation (Monte Carlo, suitable for factors > 10)

## Configuration

Configuration files are located in the `config/` directory:

- `ahp_default.yaml` - AHP weight matrix configuration
- `factors.yaml` - Factor definition configuration
- `logging.yaml` - Logging configuration

## FAQ

**Q: How to add a new data source?**
A: Implement a new DataAdapter class in `src/engine/data_adapter.py`.

**Q: How to adjust factor weights?**
A: Modify the pairwise comparison matrix in `config/ahp_default.yaml`.

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
