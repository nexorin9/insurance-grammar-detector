# 医保结算「语法」检测器

用上下文无关语法建模医保结算操作序列，自动检测高频拒付的诊断+操作组合模式，输出科室级「语法错误报告」，帮助医保办提前发现并整改不合规操作。

## 核心功能

- **FP-Growth频繁项集挖掘**：从医保结算记录中挖掘高支持度的诊断+操作组合
- **拒付规则生成**：计算每个组合的条件拒付率，筛选高拒付率规则
- **科室级报告**：按科室聚合违规记录数和拒付金额，输出可读的彩色报告
- **CLI工具**：提供 `analyze`、`generate-data`、`list-rules` 等命令

## 技术栈

- **Python**：数据处理、FP-Growth挖掘、规则生成引擎
- **Node.js**：CLI入口、彩色报告输出

## 安装

### Python依赖

```bash
pip install -r requirements.txt
```

### Node.js依赖

```bash
npm install
```

## 快速开始

### 1. 生成模拟数据

```bash
npm run generate-data -- --count 5000
```

### 2. 执行规则挖掘与检测

```bash
npm run analyze -- --input data/insurance_records.csv
```

### 3. 查看规则列表

```bash
npm run list-rules -- --format table
```

## 项目结构

```
insurance-grammar-detector/
├── bin/                  # Node.js CLI入口
├── data/                 # 数据文件
├── docs/                 # 文档
├── lib/                  # 核心逻辑
├── scripts/              # 脚本
├── src/                  # Python源码
├── templates/            # 模板
├── config/               # 配置文件
├── tests/                # 测试
├── README.md
├── requirements.txt
└── package.json
```

## 使用场景

- 医保办：定期检测本科室结算违规模式，提前整改
- 信息科：分析HIS与医保平台数据差异
- 质控办：识别高频拒付原因，改进临床路径

## 算法说明

本工具使用FP-Growth（频繁模式增长）算法挖掘诊断+操作组合，通过条件拒付率筛选高风险规则。详见 [docs/algorithm.md](docs/algorithm.md)。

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