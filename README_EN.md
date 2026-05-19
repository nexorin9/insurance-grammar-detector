# Medical Insurance Settlement "Grammar" Detector

Models medical insurance settlement operation sequences using context-free grammar, automatically detects high-frequency rejection patterns in diagnosis+procedure combinations, and outputs department-level "grammar error reports" to help the medical insurance office proactively identify and rectify non-compliant operations.

## Core Features

- **FP-Growth Frequent Itemset Mining**: Extract high-support diagnosis+procedure combinations from insurance settlement records
- **Rejection Rule Generation**: Calculate conditional rejection rates for each combination, filter high-rejection-rate rules
- **Department-Level Reports**: Aggregate violation records and rejection amounts by department, output readable color reports
- **CLI Tools**: Provides commands such as `analyze`, `generate-data`, `list-rules`

## Tech Stack

- **Python**: Data processing, FP-Growth mining, rule generation engine
- **Node.js**: CLI entry point, color report output

## Installation

### Python Dependencies

```bash
pip install -r requirements.txt
```

### Node.js Dependencies

```bash
npm install
```

## Quick Start

### 1. Generate Simulated Data

```bash
npm run generate-data -- --count 5000
```

### 2. Run Rule Mining and Detection

```bash
npm run analyze -- --input data/insurance_records.csv
```

### 3. View Rule List

```bash
npm run list-rules -- --format table
```

## Project Structure

```
insurance-grammar-detector/
├── bin/                  # Node.js CLI entry
├── data/                 # Data files
├── docs/                 # Documentation
├── lib/                  # Core logic
├── scripts/              # Scripts
├── src/                  # Python source code
├── templates/            # Templates
├── config/               # Configuration files
├── tests/                # Tests
├── README.md
├── requirements.txt
└── package.json
```

## Use Cases

- **Medical Insurance Office**: Regularly detect departmental settlement violation patterns for proactive rectification
- **IT Department**: Analyze data differences between HIS and insurance platform
- **Quality Control Office**: Identify high-frequency rejection causes, improve clinical pathways

## Algorithm Description

This tool uses FP-Growth (Frequent Pattern Growth) algorithm to mine diagnosis+procedure combinations, filtering high-risk rules through conditional rejection rates. See [docs/algorithm.md](docs/algorithm.md).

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
